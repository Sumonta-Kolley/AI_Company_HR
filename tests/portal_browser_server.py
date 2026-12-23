"""Browser-test server: synthetic SQLite data and a fake planner only."""
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import create_engine, URL
import uvicorn
from database import metadata
from portal_auth import create_user
from portal_api import create_app
from portal_data import save_employee
from portal_schemas import EmployeeInput, SearchPlan, EmployeeFilter


def fixture_planner(payload):
    # Test fixture, never imported by the production application.
    return SearchPlan(filters=[EmployeeFilter(field="department", operator="eq", value="Engineering")])


if __name__ == "__main__":
    os.environ["GEMINI_API_KEY"] = "test-fixture-not-a-real-key"
    os.environ["GMAIL_USER"] = "test.sender@gmail.com"
    os.environ["GMAIL_APP_PASSWORD"] = "test-fixture-not-a-real-password"
    with tempfile.TemporaryDirectory(prefix="workmind-e2e-") as folder:
        engine = create_engine(URL.create("sqlite", database=str(Path(folder) / "fixture.db")))
        metadata.create_all(engine)
        create_user(engine, "Jordan", "hr@example.com", "Test-only-password-2026!")
        for i, (name, department, title, salary, status) in enumerate([
            ("Alex Rivera", "Engineering", "Software developer", 65000, "active"),
            ("Sam Lee", "Design", "Product designer", 55000, "active"),
            ("Taylor Brooks", "People", "HR associate", 42000, "on_leave"),
            ("Morgan Ellis", "Engineering", "QA engineer", 48000, "active"),
            ("Casey Chen", "Operations", "Operations coordinator", 40000, "inactive"),
        ]):
            save_employee(engine, EmployeeInput(name=name, email=f"person{i}@example.com", salary=salary,
                effective_lines=170 + i, leaves=i, department=department, job_title=title,
                joining_date="2025-02-01", status=status))
        try:
            uvicorn.run(create_app(engine, planner=fixture_planner, mailer=lambda record: None), host="127.0.0.1", port=8765, access_log=False)
        finally:
            engine.dispose()
