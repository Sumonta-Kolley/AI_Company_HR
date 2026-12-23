"""Additive portal tables; the original employees table remains unchanged."""
from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, String, Table, Numeric, UniqueConstraint
from database import metadata

rate_limits = Table(
    "portal_rate_limits", metadata,
    Column("key_hash", String(64), primary_key=True),
    Column("window_start", DateTime, nullable=False),
    Column("attempts", Integer, nullable=False),
    mysql_engine="InnoDB", mysql_charset="utf8mb4",
)

profiles = Table(
    "employee_profiles", metadata,
    Column("employee_id", Integer, ForeignKey("employees.id"), primary_key=True),
    Column("department", String(100), nullable=False, default=""),
    Column("job_title", String(120), nullable=False, default=""),
    Column("joining_date", Date),
    Column("status", String(20), nullable=False, default="active"),
    mysql_engine="InnoDB", mysql_charset="utf8mb4",
)
users = Table(
    "portal_users", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("email", String(254), nullable=False, unique=True),
    Column("name", String(120), nullable=False),
    Column("password_hash", String(255), nullable=False),
    mysql_engine="InnoDB", mysql_charset="utf8mb4",
)
sessions = Table(
    "portal_sessions", metadata,
    Column("token_hash", String(64), primary_key=True),
    Column("user_id", Integer, ForeignKey("portal_users.id"), nullable=False),
    Column("csrf_token", String(64), nullable=False),
    Column("expires_at", DateTime, nullable=False, index=True),
    mysql_engine="InnoDB", mysql_charset="utf8mb4",
)

payroll = Table(
    "portal_payroll", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("employee_id", Integer, ForeignKey("employees.id"), nullable=False),
    Column("period", String(7), nullable=False),
    Column("name", String(120), nullable=False),
    Column("email", String(254), nullable=False),
    Column("salary", Numeric(12, 2), nullable=False),
    Column("effective_lines", Integer, nullable=False),
    Column("leaves", Integer, nullable=False),
    Column("rule_reason", String(300), nullable=False),
    Column("approval_note", String(500), nullable=False),
    Column("approved_by", Integer, ForeignKey("portal_users.id"), nullable=False),
    Column("approved_at", DateTime, nullable=False),
    Column("email_status", String(20), nullable=False, default="pending"),
    Column("email_detail", String(300), nullable=False, default=""),
    Column("email_attempts", Integer, nullable=False, default=0),
    Column("email_started_at", DateTime),
    Column("email_sent_at", DateTime),
    Column("email_resolution", String(700), nullable=False, default=""),
    UniqueConstraint("employee_id", "period", name="uq_payroll_employee_period"),
    mysql_engine="InnoDB", mysql_charset="utf8mb4",
)
