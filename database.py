"""MySQL configuration and employee schema. Imports do not connect to MySQL."""

import os
import ssl
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import (
    CheckConstraint, Column, Integer, MetaData, Numeric, String, Table,
    URL, create_engine,
)

metadata = MetaData()
employees_table = Table(
    "employees", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("name", String(120), nullable=False),
    Column("email", String(254), nullable=False, unique=True),
    Column("salary", Numeric(12, 2), nullable=False),
    Column("effective_lines", Integer, nullable=False),
    Column("leaves", Integer, nullable=False),
    CheckConstraint("salary >= 0", name="ck_employee_salary"),
    CheckConstraint("effective_lines >= 0", name="ck_employee_lines"),
    CheckConstraint("leaves >= 0", name="ck_employee_leaves"),
    mysql_engine="InnoDB", mysql_charset="utf8mb4",
)


def get_engine():
    load_dotenv(Path(__file__).with_name(".env"), interpolate=False)
    if not os.getenv("DB_NAME") or not os.getenv("DB_USER"):
        raise ValueError("Set DB_NAME and DB_USER in the project's .env file.")
    try:
        port = int(os.getenv("DB_PORT", "3306"))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise ValueError("DB_PORT must be an integer between 1 and 65535.") from None
    # Programmatic URLs handle special characters in passwords without escaping.
    url = URL.create(
        "mysql+pymysql", username=os.environ["DB_USER"],
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "localhost"), port=port,
        database=os.environ["DB_NAME"], query={"charset": "utf8mb4"},
    )
    connect_args = {"connect_timeout": 10, "read_timeout": 30, "write_timeout": 30}
    if os.getenv("DB_SSL_CA_PEM"):
        connect_args["ssl"] = ssl.create_default_context(cadata=os.environ["DB_SSL_CA_PEM"].replace("\\n", "\n"))
    elif os.getenv("DB_SSL_CA"):
        connect_args.update(ssl_ca=os.environ["DB_SSL_CA"],
                            ssl_verify_cert=True, ssl_verify_identity=True)
    elif os.getenv("DB_SSL_VERIFY") == "true":
        connect_args["ssl"] = ssl.create_default_context()
    elif os.getenv("VERCEL"):
        raise ValueError("Vercel requires verified database TLS: configure DB_SSL_CA_PEM or DB_SSL_VERIFY=true.")
    if os.getenv("VERCEL"):
        from sqlalchemy.pool import NullPool
        return create_engine(url, poolclass=NullPool, hide_parameters=True, connect_args=connect_args)
    return create_engine(url, pool_pre_ping=True, pool_recycle=1800,
                         hide_parameters=True, connect_args=connect_args)


def init_database(engine):
    """Create missing tables in an existing database; never drop existing data."""
    metadata.create_all(engine)
