"""Same-origin FastAPI application serving the built React portal."""
from contextlib import asynccontextmanager
import csv
import io
import os
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from sqlalchemy import delete, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from database import get_engine, metadata
from portal_models import sessions, payroll, users
from portal_auth import COOKIE, RateLimiter, DatabaseRateLimiter, current_user, digest, new_session, verify_login, passwords, utcnow
from portal_schemas import ChatInput, EmployeeFilter, EmployeeInput, LoginInput, SearchPlan, SalaryApprovalInput, EmailResolutionInput, PasswordChangeInput
import portal_data
import portal_payroll
from portal_mail import mail_settings, salary_message
from portal_ai import AssistantError, ai_status, answer_question
from portal_config import browser_settings

ROOT = Path(__file__).parent


def make_plan(department="", status="", min_salary=None, max_salary=None, max_leaves=None,
              sort_by="name", sort_order="asc"):
    filters = []
    for field, op, value in (("department", "eq", department), ("status", "eq", status),
                             ("salary", "gte", min_salary), ("salary", "lte", max_salary),
                             ("leaves", "lte", max_leaves)):
        if value is not None and value != "":
            filters.append(EmployeeFilter(field=field, operator=op, value=str(value)))
    if sort_by not in portal_data.FIELDS or sort_order not in ("asc", "desc"):
        raise HTTPException(400, "Unsupported sort option.")
    return SearchPlan(filters=filters, sort_by=sort_by, sort_order=sort_order)


def create_app(engine=None, planner=None, mailer=None):
    supplied_engine = engine
    browser = browser_settings()

    @asynccontextmanager
    async def lifespan(app):
        app.state.engine = supplied_engine if supplied_engine is not None else get_engine()
        if not os.getenv("VERCEL"):
            metadata.create_all(app.state.engine)
        app.state.limiter = DatabaseRateLimiter(app.state.engine) if os.getenv("VERCEL") else RateLimiter()
        yield
        if supplied_engine is None:
            app.state.engine.dispose()

    app = FastAPI(title="WorkMind", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=browser["hosts"])

    @app.middleware("http")
    async def security_headers(request, call_next):
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origin = request.headers.get("origin")
            if origin and origin not in browser["origins"]:
                return JSONResponse({"detail": "This request origin is not allowed."}, status_code=403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        if browser["hosted"]:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        if request.url.path.startswith("/api"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(IntegrityError)
    async def integrity_error(request, error):
        return JSONResponse({"detail": "That email already exists, or a database constraint was not met."}, status_code=409)

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request, error):
        return JSONResponse({"detail": "The database is unavailable. Check the database connection and hosting environment settings."}, status_code=503)

    @app.exception_handler(ValueError)
    async def value_error(request, error):
        return JSONResponse({"detail": str(error)}, status_code=400)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, error):
        fields = ", ".join(dict.fromkeys(str(e["loc"][-1]) for e in error.errors()))
        return JSONResponse({"detail": f"Check these fields: {fields}. Enter valid values."}, status_code=422)

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.post("/api/auth/login")
    def login(payload: LoginInput, request: Request, response: Response):
        app.state.limiter.check("login:" + (request.client.host if request.client else "local"), 8)
        user = verify_login(app.state.engine, str(payload.email), payload.password)
        token, csrf = new_session(app.state.engine, user["id"], request.cookies.get(COOKIE))
        response.set_cookie(COOKIE, token, httponly=True, samesite="strict", max_age=28800,
                            secure=browser["secure_cookie"], path="/api")
        return {"id": user["id"], "name": user["name"], "email": user["email"], "csrf_token": csrf}

    @app.get("/api/auth/me")
    def me(user=Depends(current_user)):
        return user

    @app.post("/api/auth/password")
    def change_password(payload: PasswordChangeInput, response: Response, user=Depends(current_user)):
        app.state.limiter.check(f"password:{user['id']}", 5)
        try:
            verify_login(app.state.engine, user["email"], payload.current_password)
        except HTTPException:
            raise HTTPException(400, "The current password is incorrect.") from None
        with app.state.engine.begin() as connection:
            connection.execute(update(users).where(users.c.id == user["id"]).values(password_hash=passwords.hash(payload.new_password)))
            connection.execute(delete(sessions).where(sessions.c.user_id == user["id"]))
        token, csrf = new_session(app.state.engine, user["id"])
        response.set_cookie(COOKIE, token, httponly=True, samesite="strict", max_age=28800,
                            secure=browser["secure_cookie"], path="/api")
        return {**user, "csrf_token": csrf}

    @app.post("/api/auth/logout")
    def logout(request: Request, response: Response, user=Depends(current_user)):
        with app.state.engine.begin() as connection:
            connection.execute(delete(sessions).where(sessions.c.token_hash == digest(request.cookies[COOKIE])))
        response.delete_cookie(COOKIE, path="/api")
        return {"ok": True}

    @app.get("/api/dashboard")
    def dashboard(user=Depends(current_user)):
        return portal_data.dashboard(app.state.engine)

    @app.get("/api/settings")
    def settings(user=Depends(current_user)):
        return {"ai": ai_status(), "email": mail_settings(), "database": "MySQL", "departments": portal_data.departments(app.state.engine)}

    @app.post("/api/payroll/setup")
    def setup_payroll(user=Depends(current_user)):
        payroll.create(app.state.engine, checkfirst=True)
        return {"ok": True}

    @app.get("/api/payroll")
    def salary_preview(period: str = Query(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$"),
                       q: str = Query("", max_length=120), page: int = Query(1, ge=1), user=Depends(current_user)):
        return portal_payroll.preview(app.state.engine, period, q, page)

    @app.post("/api/payroll/approve", status_code=201)
    def approve_salary(payload: SalaryApprovalInput, user=Depends(current_user)):
        return portal_payroll.approve(app.state.engine, payload, user)

    @app.get("/api/payroll/{record_id}/email")
    def preview_salary_email(record_id: int, user=Depends(current_user)):
        record = portal_payroll.get_record(app.state.engine, record_id)
        return {**salary_message(record), "from": mail_settings()["sender"], "record": record}

    @app.post("/api/payroll/{record_id}/send")
    def send_salary_email(record_id: int, user=Depends(current_user)):
        app.state.limiter.check(f"salary-mail:{user['id']}", 10)
        return portal_payroll.send(app.state.engine, record_id, mailer=mailer)

    @app.post("/api/payroll/{record_id}/resolve-email")
    def resolve_email(record_id: int, payload: EmailResolutionInput, user=Depends(current_user)):
        portal_payroll.require_ready(app.state.engine)
        detail = f"HR #{user['id']} verified Gmail Sent at {utcnow().isoformat()} UTC: {payload.result}. {payload.note}"
        with app.state.engine.begin() as connection:
            result = connection.execute(update(payroll).where(payroll.c.id == record_id,
                payroll.c.email_status == "unknown").values(email_status="sent" if payload.result == "sent" else "failed",
                    email_detail="Manually confirmed sent by HR." if payload.result == "sent" else "HR confirmed not sent. Retry is available after review.",
                    email_resolution=detail))
            if result.rowcount != 1:
                raise HTTPException(409, "Only an email with an unknown result can be verified. Refresh the record.")
        return portal_payroll.get_record(app.state.engine, record_id)

    @app.get("/api/employees")
    def list_employees(q: str = Query("", max_length=120), department: str = "", status: str = "",
                       min_salary: str | None = None, max_salary: str | None = None, max_leaves: str | None = None,
                       sort_by: str = "name", sort_order: str = "asc", page: int = Query(1, ge=1),
                       page_size: int = Query(10, ge=1, le=100), user=Depends(current_user)):
        plan = make_plan(department, status, min_salary, max_salary, max_leaves, sort_by, sort_order)
        return {**portal_data.search_employees(app.state.engine, plan, query=q,
                    offset=(page - 1) * page_size, limit=page_size), "page": page, "page_size": page_size}

    @app.get("/api/employees/export")
    def export(q: str = Query("", max_length=120), department: str = "", status: str = "",
               min_salary: str | None = None, max_salary: str | None = None, max_leaves: str | None = None,
               sort_by: str = "name", sort_order: str = "asc", user=Depends(current_user)):
        plan = make_plan(department, status, min_salary, max_salary, max_leaves, sort_by, sort_order)
        data = portal_data.search_employees(app.state.engine, plan, query=q, limit=10001)
        if data["total"] > 10000:
            raise HTTPException(400, "Export supports up to 10,000 employees. Refine your filters first.")
        buffer = io.StringIO(newline="")
        writer = csv.DictWriter(buffer, fieldnames=list(portal_data.FIELDS))
        writer.writeheader()
        for row in data["items"]:
            # Neutralize spreadsheet formulas in user-provided text fields.
            safe = {key: ("'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")) else value)
                    for key, value in row.items()}
            writer.writerow(safe)
        content = "\ufeff" + buffer.getvalue()
        if os.getenv("VERCEL") and len(content.encode("utf-8")) > 4_000_000:
            raise HTTPException(400, "This export is too large. Refine your filters and export smaller groups.")
        return Response(content, media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": 'attachment; filename="employees.csv"'})

    @app.get("/api/employees/{employee_id}")
    def employee(employee_id: int, user=Depends(current_user)):
        row = portal_data.get_employee(app.state.engine, employee_id)
        if row is None:
            raise HTTPException(404, "Employee not found.")
        return row

    @app.post("/api/employees", status_code=201)
    def add(payload: EmployeeInput, user=Depends(current_user)):
        return portal_data.save_employee(app.state.engine, payload)

    @app.put("/api/employees/{employee_id}")
    def edit(employee_id: int, payload: EmployeeInput, user=Depends(current_user)):
        try:
            return portal_data.save_employee(app.state.engine, payload, employee_id)
        except LookupError:
            raise HTTPException(404, "Employee not found.") from None

    @app.post("/api/chat")
    def chat(payload: ChatInput, user=Depends(current_user)):
        app.state.limiter.check(f"chat:{user['id']}", 20)
        try:
            return answer_question(app.state.engine, payload, **({"planner": planner} if planner else {}))
        except AssistantError as error:
            raise HTTPException(503, str(error)) from None

    dist = ROOT / "frontend" / "dist"
    if (dist / "assets").exists():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/")
    def index():
        if not (dist / "index.html").exists():
            raise HTTPException(503, "Build the website first: run npm install and npm run build in frontend.")
        return FileResponse(dist / "index.html", headers={"Cache-Control": "no-cache"})

    return app


app = create_app()
