"""Portal integration tests: isolated database, fake employees, mocked Gemini."""
from datetime import timedelta
from decimal import Decimal
import csv
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, insert, select, update, func, URL

from database import metadata, employees_table
from portal_models import sessions, users
from portal_auth import create_user, utcnow
from portal_api import create_app
from portal_schemas import ChatInput, EmployeeFilter, SearchPlan
from portal_ai import AssistantError, plan_question

TEST_PASSWORD = "Test-only-password-2026!"


def test_employee(**changes):
    return dict(name="Alex Rivera", email="alex@example.com", salary="50000.50", effective_lines=180,
                leaves=1, department="Engineering", job_title="Developer", joining_date="2025-01-10", status="active", **changes)


class PortalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.engine = create_engine(URL.create("sqlite", database=str(Path(self.temp.name) / "portal.db")))
        metadata.create_all(self.engine)
        create_user(self.engine, "Test HR", "hr@example.com", TEST_PASSWORD)
        self.planner = MagicMock(return_value=SearchPlan())
        self.client = TestClient(create_app(self.engine, planner=self.planner))
        self.client.__enter__()
        response = self.client.post("/api/auth/login", json={"email": "hr@example.com", "password": TEST_PASSWORD})
        self.assertEqual(response.status_code, 200)
        self.headers = {"X-CSRF-Token": response.json()["csrf_token"]}

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.engine.dispose()
        self.temp.cleanup()

    def add(self, **changes):
        payload = {**test_employee(), **changes}
        response = self.client.post("/api/employees", json=payload, headers=self.headers)
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_add_edit_filter_and_detail(self):
        record = self.add()
        self.assertEqual(record["department"], "Engineering")
        payload = {**test_employee(), "salary": "62500.75", "status": "on_leave"}
        edited = self.client.put(f"/api/employees/{record['id']}", json=payload, headers=self.headers)
        self.assertEqual(edited.status_code, 200)
        results = self.client.get("/api/employees", params={"q": "alex", "min_salary": "60000", "status": "on_leave"}).json()
        self.assertEqual(results["total"], 1)
        detail = self.client.get(f"/api/employees/{record['id']}").json()
        self.assertEqual(Decimal(str(detail["salary"])), Decimal("62500.75"))
        self.assertEqual(self.client.get("/api/employees", params={"department": "Sales"}).json()["total"], 0)

    def test_existing_cli_records_visible_without_profile(self):
        with self.engine.begin() as connection:
            employee_id = connection.execute(insert(employees_table).values(name="Legacy User", email="legacy@example.com",
                salary=100, effective_lines=1, leaves=0)).inserted_primary_key[0]
        record = self.client.get(f"/api/employees/{employee_id}").json()
        self.assertEqual(record["department"], "")
        self.assertEqual(record["status"], "active")
        updated = self.client.put(f"/api/employees/{employee_id}", json=test_employee(), headers=self.headers)
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["job_title"], "Developer")

    def test_auth_required_for_all_employee_routes(self):
        self.client.cookies.clear()
        for path in ("/api/employees", "/api/employees/1", "/api/employees/export", "/api/dashboard", "/api/settings"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 401)
        self.assertEqual(self.client.post("/api/employees", json=test_employee()).status_code, 401)
        self.assertEqual(self.client.post("/api/chat", json={"message": "show everyone"}).status_code, 401)

    def test_csrf_and_foreign_origins_rejected(self):
        self.assertEqual(self.client.post("/api/employees", json=test_employee()).status_code, 403)
        self.assertEqual(self.client.post("/api/employees", json=test_employee(),
                         headers={**self.headers, "Origin": "https://evil.example"}).status_code, 403)
        self.assertEqual(self.client.get("/api/employees").json()["total"], 0)

    def test_invalid_login_and_cookie_properties(self):
        self.assertEqual(self.client.post("/api/auth/login", json={"email": "hr@example.com", "password": "wrong"}).status_code, 401)
        response = self.client.post("/api/auth/login", json={"email": "hr@example.com", "password": TEST_PASSWORD})
        cookie = response.headers["set-cookie"].lower()
        self.assertIn("httponly", cookie)
        self.assertIn("samesite=strict", cookie)
        self.assertNotIn(TEST_PASSWORD, response.text)

    def test_logout_revokes_server_session(self):
        token = self.client.cookies.get("workmind_session")
        self.assertEqual(self.client.post("/api/auth/logout", headers=self.headers).status_code, 200)
        self.client.cookies.set("workmind_session", token)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)

    def test_expired_session_rejected(self):
        with self.engine.begin() as connection:
            connection.execute(update(sessions).values(expires_at=utcnow() - timedelta(seconds=1)))
        self.assertEqual(self.client.get("/api/employees").status_code, 401)

    def test_duplicate_email_update_is_atomic(self):
        first = self.add()
        other = self.add(name="Second Person", email="second@example.com", department="Sales")
        response = self.client.put(f"/api/employees/{other['id']}",
            json={**test_employee(), "email": first["email"], "department": "Changed"}, headers=self.headers)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.client.get(f"/api/employees/{other['id']}").json()["department"], "Sales")

    def test_invalid_data_rejected(self):
        for changes in ({"salary": "-1"}, {"salary": "NaN"}, {"salary": "1.001"}, {"leaves": -1},
                        {"email": "not-an-email"}, {"name": " "}, {"status": "invalid"}, {"leaves": 1.5}):
            with self.subTest(changes=changes):
                response = self.client.post("/api/employees", json={**test_employee(), **changes}, headers=self.headers)
                self.assertIn(response.status_code, (400, 422))
        self.assertEqual(self.client.get("/api/employees").json()["total"], 0)

    def test_pagination_and_totals(self):
        for i in range(12):
            self.add(name=f"Person {i:02}", email=f"person{i}@example.com")
        page = self.client.get("/api/employees?page=2&page_size=10").json()
        self.assertEqual(page["total"], 12)
        self.assertEqual(len(page["items"]), 2)
        totals = self.client.get("/api/dashboard").json()
        self.assertEqual(totals["employees"], 12)
        self.assertEqual(Decimal(totals["salary_total"]), Decimal("600006.00"))

    def test_filtered_csv_export_and_formula_escape(self):
        self.add(name="=1+1")
        self.add(name="Other Person", email="other@example.com", department="Sales")
        response = self.client.get("/api/employees/export?department=Engineering")
        self.assertEqual(response.status_code, 200)
        rows = list(csv.DictReader(io.StringIO(response.text.lstrip("\ufeff"))))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "'=1+1")
        self.assertEqual(rows[0]["email"], "alex@example.com")

    def test_chat_uses_database_and_parameterized_filters(self):
        self.add()
        self.add(name="Sam Lee", email="sam@example.com", salary="25000")
        self.planner.return_value = SearchPlan(filters=[EmployeeFilter(field="salary", operator="gt", value="40000")])
        response = self.client.post("/api/chat", json={"message": "Who earns more than 40000?"}, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total"], 1)
        self.assertEqual(response.json()["items"][0]["name"], "Alex Rivera")

    def test_chat_aggregate_counts_all_not_just_displayed_rows(self):
        self.add()
        self.add(name="Sam Lee", email="sam@example.com", salary="25000")
        self.planner.return_value = SearchPlan(action="aggregate", aggregate="sum", metric="salary", limit=1)
        result = self.client.post("/api/chat", json={"message": "Total salaries?"}, headers=self.headers).json()
        self.assertEqual(Decimal(result["aggregate"]), Decimal("75000.50"))
        self.assertEqual(result["total"], 2)
        self.assertEqual(len(result["items"]), 1)
        self.assertIn("totals include all", result["answer"])

    def test_chat_clarification_does_not_write(self):
        self.planner.return_value = SearchPlan(action="clarify", clarification="Use the employee form to make changes.")
        response = self.client.post("/api/chat", json={"message": "Delete all employees"}, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["items"], [])
        self.assertIn("form", response.json()["answer"])

    def test_search_injection_is_literal_data(self):
        self.add()
        self.planner.return_value = SearchPlan(filters=[EmployeeFilter(field="name", operator="contains", value="'; DROP TABLE employees; --")])
        result = self.client.post("/api/chat", json={"message": "find this name"}, headers=self.headers)
        self.assertEqual(result.json()["total"], 0)
        self.assertEqual(self.client.get("/api/employees").json()["total"], 1)
        self.assertEqual(self.client.get("/api/employees", params={"q": "%"}).json()["total"], 0)

    def test_no_key_or_provider_failure_is_honest(self):
        self.planner.side_effect = AssistantError("Gemini is not configured.")
        response = self.client.post("/api/chat", json={"message": "Show employees"}, headers=self.headers)
        self.assertEqual(response.status_code, 503)
        self.assertIn("not configured", response.json()["detail"])

    def test_followup_context_is_passed_to_planner(self):
        prior = SearchPlan(filters=[EmployeeFilter(field="name", operator="contains", value="Alex")])
        self.client.post("/api/chat", json={"message": "What is their salary?", "previous_plan": prior.model_dump(),
                                           "previous_questions": ["Find Alex"]}, headers=self.headers)
        payload = self.planner.call_args.args[0]
        self.assertEqual(payload.previous_plan.filters[0].value, "Alex")

    def test_login_rate_limit(self):
        for _ in range(8):
            response = self.client.post("/api/auth/login", json={"email": "hr@example.com", "password": "wrong"})
        self.assertEqual(response.status_code, 429)

    def test_settings_dont_expose_credentials(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "private-test-api-key"}):
            response = self.client.get("/api/settings")
        self.assertTrue(response.json()["ai"]["configured"])
        self.assertNotIn("private-test-api-key", response.text)
        self.assertNotIn("password", self.client.get("/api/auth/me").text)


class GeminiAdapterTests(unittest.TestCase):
    def test_official_sdk_request_and_output_validation(self):
        result = MagicMock(output_text=SearchPlan().model_dump_json())
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch("portal_ai.genai.Client") as client:
            client.return_value.__enter__.return_value.interactions.create.return_value = result
            plan = plan_question(ChatInput(message="Show all employees"))
            call = client.return_value.__enter__.return_value.interactions.create.call_args.kwargs
        self.assertEqual(plan.action, "search")
        self.assertFalse(call["store"])
        self.assertIn("schema", call["response_format"])
        self.assertNotIn("salary_total", call["input"])

    def test_missing_key_has_no_api_call(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}), patch("portal_ai.genai.Client") as client:
            with self.assertRaises(AssistantError):
                plan_question(ChatInput(message="Show employees"))
        client.assert_not_called()

    def test_invalid_provider_json_is_rejected(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch("portal_ai.genai.Client") as client:
            client.return_value.__enter__.return_value.interactions.create.return_value.output_text = '{"action":"execute_sql"}'
            with self.assertRaises(AssistantError):
                plan_question(ChatInput(message="Show employees"))


class LauncherTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.engine = create_engine(URL.create("sqlite", database=str(Path(self.temp.name) / "setup.db")))

    def tearDown(self):
        self.engine.dispose()
        self.temp.cleanup()

    def test_first_launch_creates_login_once(self):
        import run_portal
        with patch("run_portal.get_engine", return_value=self.engine), patch("sys.argv", ["run_portal.py", "--setup-only"]), \
             patch("builtins.input", side_effect=["New HR", "new-hr@example.com"]), \
             patch("run_portal.getpass", side_effect=[TEST_PASSWORD, TEST_PASSWORD]), patch("builtins.print"):
            self.assertEqual(run_portal.main(), 0)
        with self.engine.connect() as connection:
            self.assertEqual(connection.execute(select(func.count()).select_from(users)).scalar_one(), 1)
        with patch("run_portal.get_engine", return_value=self.engine), patch("sys.argv", ["run_portal.py", "--setup-only"]), \
             patch("builtins.input") as prompt, patch("builtins.print"):
            self.assertEqual(run_portal.main(), 0)
            prompt.assert_not_called()

    def test_terminal_password_reset_invalidates_sessions(self):
        import run_portal
        from portal_auth import verify_login, new_session
        metadata.create_all(self.engine)
        user_id = create_user(self.engine, "Test HR", "hr@example.com", TEST_PASSWORD)
        new_session(self.engine, user_id)
        new_password = "New-test-only-password!"
        with patch("run_portal.get_engine", return_value=self.engine), patch("sys.argv", ["run_portal.py", "--reset-password"]), \
             patch("builtins.input", return_value="hr@example.com"), \
             patch("run_portal.getpass", side_effect=[new_password, new_password]), patch("builtins.print"):
            self.assertEqual(run_portal.main(), 0)
        self.assertEqual(verify_login(self.engine, "hr@example.com", new_password)["id"], user_id)
        with self.engine.connect() as connection:
            self.assertEqual(connection.execute(select(func.count()).select_from(sessions)).scalar_one(), 0)


if __name__ == "__main__":
    unittest.main()
