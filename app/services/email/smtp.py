import smtplib
from email.message import EmailMessage

from app.core.config import settings
from app.services.email.service import EmailService


class SMTPEmailService(EmailService):
    def send(self, *, recipient: str, subject: str, body: str) -> None:
        if not settings.smtp_host or not settings.smtp_from:
            raise RuntimeError("SMTP email is not configured")
        message = EmailMessage()
        message["From"] = settings.smtp_from
        message["To"] = recipient
        message["Subject"] = subject
        message.set_content(body)
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            if settings.smtp_use_tls:
                smtp.starttls()
            if settings.smtp_username:
                smtp.login(settings.smtp_username, settings.smtp_password)
            smtp.send_message(message)
