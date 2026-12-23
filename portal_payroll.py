"""Reviewed monthly salary approvals with immutable snapshots and guarded email sends."""
from datetime import timedelta
from hashlib import sha256
import json

from fastapi import HTTPException
from sqlalchemy import select, insert, update, func, inspect
from sqlalchemy.exc import IntegrityError

from database import employees_table
from portal_models import payroll
from portal_auth import utcnow
from portal_data import SELECT, FIELDS
from portal_mail import MailFailure, mail_settings, send_salary_notice


def recommendation(employee):
    if employee["status"] != "active":
        return False, "Employee is not active. HR must review before approval."
    if employee["name"] == "Gayatri":
        return employee["effective_lines"] >= 175, "Original rule: Gayatri needs at least 175 effective lines."
    if employee["name"] == "Sumanto":
        return employee["leaves"] < 3, "Original rule: Sumanto needs fewer than 3 leaves."
    return False, "No automatic salary rule for this employee. HR approval and a reason are required."


def fingerprint(employee, period):
    # This is a stale-review check, not an authorization token.
    return sha256(json.dumps({**dict(employee), "period": period}, sort_keys=True, default=str).encode()).hexdigest()


def ready(engine):
    return inspect(engine).has_table(payroll.name)


def require_ready(engine):
    if not ready(engine):
        raise HTTPException(409, "Enable salary records from the Salary & email page first.")


def recover_interrupted(engine):
    with engine.begin() as connection:
        connection.execute(update(payroll).where(payroll.c.email_status == "sending",
            payroll.c.email_started_at < utcnow() - timedelta(minutes=2)).values(
                email_status="unknown", email_detail="Sending was interrupted. Check Gmail Sent; automatic retry is disabled to prevent duplicates."))


def preview(engine, period, query, page):
    if not ready(engine):
        return {"setup_required": True, "items": [], "total": 0, "approved_count": 0, "approved_total": 0}
    recover_interrupted(engine)
    conditions = []
    if query:
        conditions.append(FIELDS["name"].contains(query, autoescape=True) | FIELDS["email"].contains(query, autoescape=True))
    with engine.connect() as connection:
        total = connection.execute(select(func.count()).select_from(SELECT.where(*conditions).subquery())).scalar_one()
        rows = connection.execute(SELECT.where(*conditions).order_by(FIELDS["name"], FIELDS["id"]).offset((page - 1) * 20).limit(20)).mappings().all()
        approved = {r["employee_id"]: dict(r) for r in connection.execute(select(payroll).where(
            payroll.c.period == period, payroll.c.employee_id.in_([r["id"] for r in rows]))).mappings()}
        totals = connection.execute(select(func.count(), func.coalesce(func.sum(payroll.c.salary), 0)).where(payroll.c.period == period)).one()
    items = []
    for row in rows:
        eligible, reason = recommendation(row)
        items.append({**dict(row), "eligible": eligible, "reason": reason,
                      "fingerprint": fingerprint(row, period), "approval": approved.get(row["id"])})
    return {"setup_required": False, "items": items, "total": total,
            "approved_count": totals[0], "approved_total": totals[1]}


def approve(engine, payload, user):
    require_ready(engine)
    try:
        with engine.begin() as connection:
            # Employee and profile writers lock the employee row first, serializing edits with approval.
            exists = connection.execute(select(employees_table.c.id).where(employees_table.c.id == payload.employee_id).with_for_update()).first()
            if not exists:
                raise HTTPException(404, "Employee not found.")
            employee = connection.execute(SELECT.where(FIELDS["id"] == payload.employee_id)).mappings().one()
            if fingerprint(employee, payload.period) != payload.fingerprint:
                raise HTTPException(409, "Employee details changed. Refresh and review the salary again.")
            eligible, reason = recommendation(employee)
            if not eligible and len(payload.approval_note.strip()) < 10:
                raise HTTPException(400, "Enter an HR approval reason of at least 10 characters for this employee.")
            values = {key: employee[key] for key in ("name", "email", "salary", "effective_lines", "leaves")}
            record_id = connection.execute(insert(payroll).values(**values, employee_id=payload.employee_id,
                period=payload.period, rule_reason=reason, approval_note=payload.approval_note.strip(),
                approved_by=user["id"], approved_at=utcnow(), email_status="pending", email_detail="", email_attempts=0)).inserted_primary_key[0]
    except IntegrityError:
        raise HTTPException(409, "This employee already has an approved salary for this month. Refresh to view it.") from None
    return get_record(engine, record_id)


def get_record(engine, record_id):
    require_ready(engine)
    with engine.connect() as connection:
        record = connection.execute(select(payroll).where(payroll.c.id == record_id)).mappings().first()
    if record is None:
        raise HTTPException(404, "Salary record not found.")
    return dict(record)


def send(engine, record_id, mailer=None):
    require_ready(engine)
    if not mail_settings()["configured"]:
        raise HTTPException(400, "Email setup is incomplete. Open Settings to see the required Gmail configuration.")
    recover_interrupted(engine)
    with engine.begin() as connection:
        result = connection.execute(update(payroll).where(payroll.c.id == record_id,
            payroll.c.email_status.in_(["pending", "failed"])).values(email_status="sending",
                email_started_at=utcnow(), email_attempts=payroll.c.email_attempts + 1, email_detail=""))
        if result.rowcount != 1:
            raise HTTPException(409, "Email already sent, sending, or awaiting verification. Refresh the salary record.")
        record = dict(connection.execute(select(payroll).where(payroll.c.id == record_id)).mappings().one())
    try:
        (mailer or send_salary_notice)(record)
        values = dict(email_status="sent", email_sent_at=utcnow(), email_detail="Accepted by Gmail. Delivery to the inbox is not guaranteed.")
    except MailFailure as error:
        values = dict(email_status="unknown" if error.uncertain else "failed", email_detail=str(error))
    except Exception:
        values = dict(email_status="unknown", email_detail="Sending could not be confirmed. Check Gmail Sent before further action.")
    with engine.begin() as connection:
        connection.execute(update(payroll).where(payroll.c.id == record_id, payroll.c.email_status == "sending").values(**values))
    return get_record(engine, record_id)
