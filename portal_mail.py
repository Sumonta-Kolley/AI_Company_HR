"""Gmail salary notices. Credentials stay on the server; no automatic sends."""
from email.message import EmailMessage
import os
import smtplib
import ssl

from pydantic import TypeAdapter, EmailStr, ValidationError


class MailFailure(Exception):
    def __init__(self, message, uncertain=False):
        super().__init__(message)
        self.uncertain = uncertain


def mail_settings():
    sender = os.getenv("GMAIL_USER", "").strip()
    try:
        sender = str(TypeAdapter(EmailStr).validate_python(sender))
    except ValidationError:
        sender = ""
    return {"configured": bool(sender and os.getenv("GMAIL_APP_PASSWORD", "").strip()),
            "sender": sender, "provider": "Gmail"}


def salary_message(record):
    return {
        "to": record["email"],
        "subject": f"Salary approval for {record['period']} | WorkMind",
        "body": (f"Hello {record['name']},\n\n"
                 f"Your salary of INR {record['salary']:,.2f} for {record['period']} "
                 "has been approved by HR.\n\n"
                 "This message confirms salary approval only. It is not confirmation of a bank transfer.\n\n"
                 "Please contact HR with any questions.\n\nWorkMind HR"),
    }


def send_salary_notice(record):
    settings = mail_settings()
    if not settings["configured"]:
        raise MailFailure("Configure GMAIL_USER and GMAIL_APP_PASSWORD in your hosting settings, then redeploy.")
    content = salary_message(record)
    if content["to"].rsplit("@", 1)[-1].lower() in {"example.com", "example.org", "example.net"}:
        raise MailFailure("Replace this example email address with the employee's real address before approval.")
    message = EmailMessage()
    message["From"] = settings["sender"]
    message["To"] = content["to"]
    message["Subject"] = content["subject"]
    message["Message-ID"] = f"<workmind-salary-{record['id']}-{record['period']}@{settings['sender'].split('@')[1]}>"
    message.set_content(content["body"])
    server = None
    transferring = False
    try:
        server = smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=8, context=ssl.create_default_context())
        server.login(settings["sender"], os.environ["GMAIL_APP_PASSWORD"].replace(" ", ""))
        transferring = True
        server.send_message(message)
    except smtplib.SMTPAuthenticationError:
        raise MailFailure("Gmail rejected the login. Check the sender and Google app password.") from None
    except (smtplib.SMTPRecipientsRefused, smtplib.SMTPSenderRefused, smtplib.SMTPDataError):
        raise MailFailure("Gmail rejected this message. Check the recipient and Gmail sending limits before retrying.") from None
    except (OSError, smtplib.SMTPException):
        raise MailFailure("The mail connection was interrupted. Check Gmail Sent before taking further action."
                          if transferring else "Could not connect to Gmail. No message was sent; try again later.",
                          uncertain=transferring) from None
    finally:
        # A disconnect after SMTP accepted the message must not turn success into a retry.
        if server is not None:
            try:
                server.close()
            except OSError:
                pass
