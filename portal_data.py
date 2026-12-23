"""Parameterized employee reads and transactional base/profile writes."""
from datetime import date
from decimal import Decimal, InvalidOperation
from sqlalchemy import select, insert, update, func, or_, and_

from database import employees_table as employees
from employee import validate_employee
from portal_models import profiles

FIELDS = {
    **{c.name: c for c in employees.c},
    "department": func.coalesce(profiles.c.department, ""),
    "job_title": func.coalesce(profiles.c.job_title, ""),
    "joining_date": profiles.c.joining_date,
    "status": func.coalesce(profiles.c.status, "active"),
}
JOIN = employees.outerjoin(profiles, employees.c.id == profiles.c.employee_id)
SELECT = select(*(value.label(key) for key, value in FIELDS.items())).select_from(JOIN)
NUMERIC = {"id", "salary", "leaves", "effective_lines"}


def clauses(filters):
    result = []
    for item in filters:
        column = FIELDS[item.field]
        value = item.value
        if item.field in NUMERIC:
            if item.operator == "contains":
                raise ValueError("Numeric fields cannot use a text search.")
            try:
                value = Decimal(value)
                if not value.is_finite() or abs(value) > Decimal("999999999999"):
                    raise ValueError
                if item.field != "salary":
                    if value != int(value):
                        raise ValueError
                    value = int(value)
            except (InvalidOperation, ValueError):
                raise ValueError("The search contains an invalid number.") from None
        elif item.field == "joining_date":
            if item.operator == "contains":
                raise ValueError("Dates cannot use a text search.")
            try:
                value = date.fromisoformat(value)
            except ValueError:
                raise ValueError("Search dates must use YYYY-MM-DD.") from None
        else:
            if item.operator not in ("eq", "contains"):
                raise ValueError("Text fields support equals or contains searches.")
            column, value = func.lower(column), value.lower()
        if item.operator == "contains":
            result.append(column.contains(value, autoescape=True))
        else:
            result.append({"eq": column.__eq__, "gt": column.__gt__,
                           "gte": column.__ge__, "lt": column.__lt__,
                           "lte": column.__le__}[item.operator](value))
    return result


def search_employees(engine, plan, *, offset=0, limit=None, query=""):
    conditions = clauses(plan.filters)
    if query:
        conditions.append(or_(*(func.lower(FIELDS[key]).contains(query.lower(), autoescape=True)
                                for key in ("name", "email", "department", "job_title"))))
    where = and_(*conditions) if conditions else True
    order = FIELDS[plan.sort_by].desc() if plan.sort_order == "desc" else FIELDS[plan.sort_by].asc()
    with engine.connect() as connection:
        total = connection.execute(select(func.count()).select_from(JOIN).where(where)).scalar_one()
        rows = connection.execute(SELECT.where(where).order_by(order, employees.c.id)
                                  .offset(offset).limit(limit or plan.limit)).mappings().all()
        aggregate = None
        if plan.action == "aggregate":
            if plan.aggregate == "count":
                aggregate = total
            else:
                fn = {"sum": func.sum, "average": func.avg, "min": func.min, "max": func.max}[plan.aggregate]
                aggregate = connection.execute(select(fn(FIELDS[plan.metric])).select_from(JOIN).where(where)).scalar_one()
    return {"items": [dict(row) for row in rows], "total": total,
            "aggregate": None if aggregate is None else str(aggregate)}


def get_employee(engine, employee_id):
    with engine.connect() as connection:
        row = connection.execute(SELECT.where(employees.c.id == employee_id)).mappings().first()
        return dict(row) if row else None


def save_employee(engine, data, employee_id=None):
    values = data.model_dump()
    base = validate_employee(values)
    extra = {key: values[key] for key in ("department", "job_title", "joining_date", "status")}
    with engine.begin() as connection:
        if employee_id is None:
            employee_id = connection.execute(insert(employees).values(**base)).inserted_primary_key[0]
            connection.execute(insert(profiles).values(employee_id=employee_id, **extra))
        else:
            exists = connection.execute(select(employees.c.id).where(employees.c.id == employee_id)
                                        .with_for_update()).first()
            if not exists:
                raise LookupError("Employee not found.")
            connection.execute(update(employees).where(employees.c.id == employee_id).values(**base))
            profile = connection.execute(select(profiles.c.employee_id).where(profiles.c.employee_id == employee_id)).first()
            if profile:
                connection.execute(update(profiles).where(profiles.c.employee_id == employee_id).values(**extra))
            else:
                connection.execute(insert(profiles).values(employee_id=employee_id, **extra))
    return get_employee(engine, employee_id)


def dashboard(engine):
    with engine.connect() as connection:
        totals = connection.execute(select(
            func.count().label("employees"), func.coalesce(func.sum(employees.c.salary), 0).label("salary_total"),
            func.coalesce(func.avg(employees.c.salary), 0).label("salary_average"),
            func.coalesce(func.sum(employees.c.leaves), 0).label("leaves_total"),
        )).mappings().one()
        departments = connection.execute(select(FIELDS["department"].label("name"), func.count().label("count"))
                                         .select_from(JOIN).group_by(FIELDS["department"])
                                         .order_by(func.count().desc())).mappings().all()
        active = connection.execute(select(func.count()).select_from(JOIN).where(FIELDS["status"] == "active")).scalar_one()
        recent = connection.execute(SELECT.order_by(employees.c.id.desc()).limit(5)).mappings().all()
    return {**dict(totals), "salary_total": str(totals["salary_total"]),
            "salary_average": str(totals["salary_average"]), "active": active,
            "departments": [dict(row) for row in departments], "recent": [dict(row) for row in recent]}


def departments(engine):
    with engine.connect() as connection:
        return list(connection.execute(select(profiles.c.department).where(profiles.c.department != "")
                                       .distinct().order_by(profiles.c.department)).scalars())
