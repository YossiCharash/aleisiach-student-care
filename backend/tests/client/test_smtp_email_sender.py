from email.message import EmailMessage

from backend.app.client.email.console_email_sender import ConsoleEmailSender
from backend.app.client.email.smtp_email_sender import SmtpEmailSender
from backend.app.configuration.bootstrap import Bootstrap
from backend.app.configuration.email.email_settings import EmailSettings
from backend.app.schema.service.invitation_message import InvitationMessage
from backend.app.schema.service.password_reset_message import PasswordResetMessage


class _CapturingSmtpSender(SmtpEmailSender):
    def __init__(self, settings: EmailSettings) -> None:
        super().__init__(settings)
        self.sent: list[EmailMessage] = []

    def _deliver(self, message: EmailMessage) -> None:
        self.sent.append(message)


def _text_part(message: EmailMessage) -> str:
    part = message.get_body(preferencelist=("plain",))
    assert part is not None
    return str(part.get_content())


def _html_part(message: EmailMessage) -> str:
    part = message.get_body(preferencelist=("html",))
    assert part is not None
    return str(part.get_content())


def test_invitation_message_composition() -> None:
    sender = _CapturingSmtpSender(EmailSettings(from_address="no-reply@example.com"))

    sender.send_invitation(
        InvitationMessage(
            email="user@example.com", link="https://app/invite?token=abc123", valid_hours=336
        )
    )

    message = sender.sent[0]
    assert message["To"] == "user@example.com"
    assert message["From"] == "no-reply@example.com"
    assert message["Auto-Submitted"] == "auto-generated"
    assert "עלי שיח" in message["Subject"]
    assert "abc123" in _text_part(message)
    assert "abc123" in _html_part(message)
    assert "נא לא להשיב" in _html_part(message)
    assert message["Date"]
    assert message["Message-ID"].strip().endswith("@example.com>")


def test_reset_message_composition() -> None:
    sender = _CapturingSmtpSender(EmailSettings())

    sender.send_password_reset(
        PasswordResetMessage(
            email="user@example.com",
            link="https://app/reset?token=xyz789",
            institution_name="מוסד בדיקה",
            username="tester",
            valid_hours=24,
        )
    )

    message = sender.sent[0]
    assert "איפוס" in message["Subject"]
    assert "xyz789" in _text_part(message)
    assert "xyz789" in _html_part(message)


def test_bootstrap_selects_smtp_when_configured() -> None:
    sender = Bootstrap._build_email_sender(EmailSettings(provider="smtp"))

    assert isinstance(sender, SmtpEmailSender)


def test_bootstrap_defaults_to_console() -> None:
    sender = Bootstrap._build_email_sender(EmailSettings(provider="console"))

    assert isinstance(sender, ConsoleEmailSender)
