"""Salary workflow tests use temporary SQLite and mocked mail only."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
import os
from pathlib import Path
import smtplib
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, URL, select, update, func

from database import metadata
from portal_api import create_app
from portal_auth import create_user, utcnow
from portal_models import payroll
from portal_mail import MailFailure, send_salary_notice
from portal_payroll import send, recommendation

PASSWORD = "Test-only-password-2026!"


class PayrollTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.engine = create_engine(URL.create("sqlite", database=str(Path(self.temp.name) / "payroll.db")))
        metadata.create_all(self.engine)
        create_user(self.engine, "HR", "hr@example.com", PASSWORD)
        self.mailer = MagicMock()
        self.env = patch.dict(os.environ, {"GMAIL_USER": "test.sender@gmail.com", "GMAIL_APP_PASSWORD": "private-test-only-password"})
        self.env.start()
        self.client = TestClient(create_app(self.engine, mailer=self.mailer))
        self.client.__enter__()
        user = self.client.post('/api/auth/login', json={"email": "hr@example.com", "password": PASSWORD}).json()
        self.headers = {"X-CSRF-Token": user['csrf_token']}
        self.employee = dict(name="Gayatri", email="salary-recipient@gmail.com", salary="50000.50", effective_lines=180, leaves=1, status="active")
        self.employee_id = self.client.post('/api/employees', json=self.employee, headers=self.headers).json()['id']

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.env.stop()
        self.engine.dispose()
        self.temp.cleanup()

    def preview(self):
        response = self.client.get('/api/payroll?period=2026-12')
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()['items'][0]

    def approve(self, **changes):
        payload = dict(employee_id=self.employee_id, period='2026-12', fingerprint=self.preview()['fingerprint'], approval_note='')
        return self.client.post('/api/payroll/approve', json={**payload, **changes}, headers=self.headers)

    def test_review_approval_preview_send_and_history(self):
        self.assertTrue(self.preview()['eligible'])
        self.mailer.assert_not_called()
        result = self.approve()
        self.assertEqual(result.status_code, 201, result.text)
        record_id = result.json()['id']
        self.mailer.assert_not_called()
        notice = self.client.get(f'/api/payroll/{record_id}/email').json()
        self.assertEqual(notice['to'], self.employee['email'])
        self.assertIn('50,000.50', notice['body'])
        self.assertIn('not confirmation of a bank transfer', notice['body'])
        response = self.client.post(f'/api/payroll/{record_id}/send', headers=self.headers)
        self.assertEqual(response.json()['email_status'], 'sent')
        self.mailer.assert_called_once()
        self.assertEqual(self.client.post(f'/api/payroll/{record_id}/send', headers=self.headers).status_code, 409)
        self.assertEqual(self.approve().status_code, 409)
        self.assertEqual(self.preview()['approval']['email_status'], 'sent')
        self.assertEqual(self.client.get('/api/payroll?period=2027-01').json()['approved_count'], 0)

    def test_snapshot_does_not_change_after_employee_edit(self):
        record = self.approve().json()
        self.client.put(f'/api/employees/{self.employee_id}', json={**self.employee, 'salary': '1', 'email': 'changed@gmail.com'}, headers=self.headers)
        notice = self.client.get(f"/api/payroll/{record['id']}/email").json()
        self.assertEqual(notice['to'], self.employee['email'])
        self.assertEqual(Decimal(str(notice['record']['salary'])), Decimal('50000.50'))

    def test_stale_review_rejected(self):
        old = self.preview()['fingerprint']
        self.client.put(f'/api/employees/{self.employee_id}', json={**self.employee, 'leaves': 3}, headers=self.headers)
        self.assertEqual(self.approve(fingerprint=old).status_code, 409)

    def test_manual_reason_required_for_other_names_and_failed_rule(self):
        for changes in ({'name': 'Sumonta Kolley'}, {'effective_lines': 174}, {'status': 'inactive'}):
            self.client.put(f'/api/employees/{self.employee_id}', json={**self.employee, **changes}, headers=self.headers)
            self.assertFalse(self.preview()['eligible'])
            self.assertEqual(self.approve().status_code, 400)
        response = self.approve(approval_note='Reviewed the monthly work record and approved by HR.')
        self.assertEqual(response.status_code, 201)

    def test_original_rule_boundaries(self):
        for name, lines, leaves, expected in [('Gayatri', 175, 5, True), ('Gayatri', 174, 0, False),
                                               ('Sumanto', 0, 2, True), ('Sumanto', 200, 3, False)]:
            self.assertEqual(recommendation(dict(name=name, effective_lines=lines, leaves=leaves, status='active'))[0], expected)

    def test_definite_failure_can_retry_but_unknown_cannot(self):
        record_id = self.approve().json()['id']
        self.mailer.side_effect = MailFailure('Gmail rejected authentication.')
        response = self.client.post(f'/api/payroll/{record_id}/send', headers=self.headers)
        self.assertEqual(response.json()['email_status'], 'failed')
        self.mailer.side_effect = MailFailure('Connection lost during sending.', uncertain=True)
        response = self.client.post(f'/api/payroll/{record_id}/send', headers=self.headers)
        self.assertEqual(response.json()['email_status'], 'unknown')
        self.assertEqual(self.client.post(f'/api/payroll/{record_id}/send', headers=self.headers).status_code, 409)
        self.assertEqual(self.mailer.call_count, 2)

    def test_interrupted_send_requires_verification(self):
        record_id = self.approve().json()['id']
        with self.engine.begin() as connection:
            connection.execute(update(payroll).values(email_status='sending', email_started_at=utcnow() - timedelta(minutes=3)))
        self.assertEqual(self.preview()['approval']['email_status'], 'unknown')
        self.assertEqual(self.client.post(f'/api/payroll/{record_id}/send', headers=self.headers).status_code, 409)
        self.mailer.assert_not_called()

    def test_concurrent_send_claims_only_once(self):
        record_id = self.approve().json()['id']
        def attempt():
            try:
                return send(self.engine, record_id, self.mailer)['email_status']
            except Exception as error:
                return getattr(error, 'status_code', str(error))
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: attempt(), range(2)))
        self.assertCountEqual(results, ['sent', 409])
        self.mailer.assert_called_once()

    def test_setup_only_adds_salary_table(self):
        payroll.drop(self.engine)
        self.assertTrue(self.client.get('/api/payroll?period=2026-12').json()['setup_required'])
        self.assertEqual(self.client.post('/api/payroll/setup', headers=self.headers).status_code, 200)
        self.assertEqual(self.client.post('/api/payroll/setup', headers=self.headers).status_code, 200)
        self.assertEqual(self.preview()['id'], self.employee_id)

    def test_auth_csrf_validation_and_secret_redaction(self):
        self.assertEqual(self.client.get('/api/payroll?period=2026-13').status_code, 422)
        self.assertEqual(self.client.post('/api/payroll/setup').status_code, 403)
        self.assertEqual(self.client.post('/api/payroll/1/send').status_code, 403)
        self.assertNotIn('private-test-only-password', self.client.get('/api/settings').text)
        self.client.cookies.clear()
        for path in ('/api/payroll?period=2026-12', '/api/payroll/1/email'):
            self.assertEqual(self.client.get(path).status_code, 401)
        self.assertEqual(self.client.post('/api/payroll/setup').status_code, 401)

    def test_missing_email_config_does_not_claim_record(self):
        record_id = self.approve().json()['id']
        with patch.dict(os.environ, {'GMAIL_APP_PASSWORD': ''}):
            self.assertEqual(self.client.post(f'/api/payroll/{record_id}/send', headers=self.headers).status_code, 400)
        self.assertEqual(self.preview()['approval']['email_attempts'], 0)

    def test_unknown_email_resolution_is_explicit_and_audited(self):
        record_id = self.approve().json()['id']
        url = f'/api/payroll/{record_id}/resolve-email'
        payload = dict(result='not_sent', note='Checked Gmail Sent for this recipient and subject; no email found.')
        self.assertEqual(self.client.post(url, json=payload, headers=self.headers).status_code, 409)
        with self.engine.begin() as connection:
            connection.execute(update(payroll).values(email_status='unknown'))
        self.assertEqual(self.client.post(url, json=payload).status_code, 403)
        response = self.client.post(url, json=payload, headers=self.headers)
        self.assertEqual(response.json()['email_status'], 'failed')
        self.assertIn('HR #', response.json()['email_resolution'])
        self.assertEqual(self.client.post(f'/api/payroll/{record_id}/send', headers=self.headers).json()['email_status'], 'sent')

    def test_web_password_change_revokes_old_sessions(self):
        from portal_auth import new_session, digest, verify_login
        from portal_models import sessions
        # The fixture creates the first HR account with ID 1.
        old_token, _ = new_session(self.engine, 1)
        response = self.client.post('/api/auth/password', json={'current_password': 'wrong', 'new_password': 'New-test-password-2026!'}, headers=self.headers)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get('/api/auth/me').status_code, 200)
        response = self.client.post('/api/auth/password', json={'current_password': PASSWORD, 'new_password': 'New-test-password-2026!'}, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(response.json()['csrf_token'], self.headers['X-CSRF-Token'])
        self.assertEqual(self.client.get('/api/auth/me').status_code, 200)
        with self.engine.connect() as connection:
            self.assertIsNone(connection.execute(select(sessions).where(sessions.c.token_hash == digest(old_token))).first())
        self.assertEqual(verify_login(self.engine, 'hr@example.com', 'New-test-password-2026!')['id'], 1)

    def test_gmail_adapter_tls_content_and_error_classification(self):
        record = dict(id=1, period='2026-12', name='Recipient', email='recipient@gmail.com', salary=Decimal('100.25'))
        with patch('portal_mail.smtplib.SMTP_SSL') as smtp:
            send_salary_notice(record)
            self.assertEqual(smtp.call_args.args, ('smtp.gmail.com', 465))
            self.assertTrue(smtp.call_args.kwargs['context'].check_hostname)
            message = smtp.return_value.send_message.call_args.args[0]
            self.assertEqual(message['To'], 'recipient@gmail.com')
            self.assertIn('100.25', message.get_content())
        for failure, uncertain in [(smtplib.SMTPRecipientsRefused({}), False), (TimeoutError(), True)]:
            with patch('portal_mail.smtplib.SMTP_SSL') as smtp:
                smtp.return_value.send_message.side_effect = failure
                with self.assertRaises(MailFailure) as caught:
                    send_salary_notice(record)
                self.assertEqual(caught.exception.uncertain, uncertain)


if __name__ == '__main__':
    unittest.main()
