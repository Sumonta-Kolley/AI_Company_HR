import os
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch
from fastapi import HTTPException
from sqlalchemy import create_engine, URL, update
from database import metadata, get_engine
from portal_auth import DatabaseRateLimiter, utcnow
from portal_models import rate_limits
from portal_config import browser_settings


class VercelTests(unittest.TestCase):
    def test_exact_deployment_and_production_hosts(self):
        with patch.dict(os.environ, {"VERCEL": "1", "VERCEL_URL": "people-abc.vercel.app",
                                    "VERCEL_PROJECT_PRODUCTION_URL": "people.vercel.app"}, clear=True):
            result = browser_settings()
        self.assertTrue(result["secure_cookie"])
        self.assertIn("people.vercel.app", result["hosts"])
        self.assertIn("https://people-abc.vercel.app", result["origins"])
        self.assertNotIn("http://localhost:8000", result["origins"])
        self.assertNotIn("*.vercel.app", result["hosts"])

    def test_serverless_database_requires_verified_tls(self):
        with patch.dict(os.environ, {"VERCEL": "1", "DB_NAME": "test", "DB_USER": "test"}, clear=True), patch("database.load_dotenv"):
            with self.assertRaisesRegex(ValueError, "verified database TLS"):
                get_engine()

    def test_serverless_database_closes_connections(self):
        with patch.dict(os.environ, {"VERCEL": "1", "DB_NAME": "test", "DB_USER": "test", "DB_SSL_VERIFY": "true", "DB_SSL_CA": "", "DB_SSL_CA_PEM": ""}), patch("database.load_dotenv"):
            engine = get_engine()
        self.assertEqual(type(engine.pool).__name__, "NullPool")
        engine.dispose()

    def test_shared_rate_limit_survives_new_instances_and_expires(self):
        with tempfile.TemporaryDirectory() as folder:
            engine = create_engine(URL.create("sqlite", database=str(Path(folder) / "limits.db")))
            metadata.create_all(engine)
            DatabaseRateLimiter(engine).check("login:test", 2)
            DatabaseRateLimiter(engine).check("login:test", 2)
            with self.assertRaises(HTTPException) as caught:
                DatabaseRateLimiter(engine).check("login:test", 2)
            self.assertEqual(caught.exception.status_code, 429)
            with engine.begin() as connection:
                connection.execute(update(rate_limits).values(window_start=utcnow() - timedelta(seconds=61)))
            DatabaseRateLimiter(engine).check("login:test", 2)
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
