from __future__ import annotations

import asyncio
from email.message import EmailMessage
from typing import Self

from app.core.config import settings
from app.services.email import EmailService


class FakeSMTP:
    def __init__(self) -> None:
        self.started_tls = False
        self.login_credentials: tuple[str, str] | None = None
        self.message: EmailMessage | None = None

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def starttls(self) -> None:
        self.started_tls = True

    def login(self, username: str, password: str) -> None:
        self.login_credentials = (username, password)

    def send_message(self, message: EmailMessage) -> None:
        self.message = message


def test_verification_otp_uses_configured_smtp(monkeypatch) -> None:
    smtp = FakeSMTP()
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.test.local")
    monkeypatch.setattr(settings, "SMTP_PORT", 587)
    monkeypatch.setattr(settings, "SMTP_TLS", True)
    monkeypatch.setattr(settings, "SMTP_USERNAME", "mailer@test.local")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "test-only-password")
    monkeypatch.setattr(
        "app.services.email.smtplib.SMTP",
        lambda host, port, timeout: smtp,
    )

    asyncio.run(
        EmailService.send_verification_otp(
            "learner@test.local",
            "123456",
            "Test",
        )
    )

    assert smtp.started_tls is True
    assert smtp.login_credentials == ("mailer@test.local", "test-only-password")
    assert smtp.message is not None
    assert smtp.message["To"] == "learner@test.local"
    assert smtp.message["Subject"] == "CapabilityOS Email Verification"
    assert "123456" in smtp.message.get_content()
