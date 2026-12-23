import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from sqlalchemy import create_engine, URL
from fastapi.testclient import TestClient
from database import metadata
from portal_auth import create_user
from portal_api import create_app
from portal_config import browser_settings


class DeploymentTests(unittest.TestCase):
    def test_local_settings_remain_local(self):
        with patch.dict(os.environ, {}, clear=True):
            settings = browser_settings()
        self.assertFalse(settings["secure_cookie"])
        self.assertIn("http://127.0.0.1:8000", settings["origins"])
        self.assertNotIn("*", settings["hosts"])

    def test_https_required_for_public_origin(self):
        for invalid in ("http://public.example.com", "https://public.example.com/path", "https://*.example.com"):
            with self.subTest(invalid=invalid), patch.dict(os.environ, {"PORTAL_PUBLIC_ORIGIN": invalid}, clear=True):
                with self.assertRaises(ValueError):
                    browser_settings()

    def test_hosted_login_cookies_origins_and_healthcheck(self):
        with tempfile.TemporaryDirectory() as folder:
            engine = create_engine(URL.create("sqlite", database=str(Path(folder) / "test.db")))
            metadata.create_all(engine)
            create_user(engine, "Deployment Test", "deploy@example.com", "Test-only-password-2026!")
            with patch.dict(os.environ, {"PORTAL_PUBLIC_ORIGIN": "https://people.example.com", "PORTAL_COOKIE_SECURE": "false"}, clear=True):
                app = create_app(engine)
            with TestClient(app, base_url="https://people.example.com") as client:
                response = client.post("/api/auth/login", json={"email": "deploy@example.com", "password": "Test-only-password-2026!"},
                                       headers={"Origin": "https://people.example.com"})
                self.assertEqual(response.status_code, 200)
                self.assertIn("secure", response.headers["set-cookie"].lower())
                self.assertEqual(client.get("/api/auth/me").status_code, 200)
                self.assertEqual(client.get("/api/health").status_code, 200)
                self.assertEqual(client.get("/api/health", headers={"Host": "unknown.example.com"}).status_code, 400)
                self.assertEqual(client.post("/api/auth/logout", headers={"Origin": "http://127.0.0.1:8000"}).status_code, 403)
                self.assertEqual(client.post("/api/auth/logout", headers={"Origin": "https://people.example.com", "X-CSRF-Token": response.json()["csrf_token"]}).status_code, 200)
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
