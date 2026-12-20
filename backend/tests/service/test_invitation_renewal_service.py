from datetime import UTC, datetime

import pytest
from sqlalchemy.orm import Session

from backend.app.client.auth.auth_token_repository import AuthTokenRepository
from backend.app.client.users.user_repository import UserRepository
from backend.app.configuration.auth.auth_settings import AuthSettings
from backend.app.configuration.email.email_settings import EmailSettings
from backend.app.models.client.token_kind import TokenKind
from backend.app.models.client.user_status import UserStatus
from backend.app.service.auth.email_request_throttle import EmailRequestThrottle
from backend.app.service.auth.invitation_dispatcher import InvitationDispatcher
from backend.app.service.auth.invitation_renewal_service import InvitationRenewalService
from backend.app.service.auth.token_consumer import TokenConsumer
from backend.app.service.auth.token_issuer import TokenIssuer
from backend.app.utils.service.token_factory import TokenFactory
from backend.tests.service.capturing_email_sender import CapturingEmailSender
from backend.tests.support.fake_clock import FakeClock
from backend.tests.support.link_tokens import seed_account, seed_link


def _service(session: Session, sender: CapturingEmailSender) -> InvitationRenewalService:
    tokens = AuthTokenRepository(session)
    factory = TokenFactory()
    settings = AuthSettings()
    return InvitationRenewalService(
        UserRepository(session),
        tokens,
        TokenConsumer(tokens, factory),
        InvitationDispatcher(
            tokens, TokenIssuer(tokens, factory), sender, settings, EmailSettings()
        ),
        EmailRequestThrottle(settings, FakeClock(datetime(2026, 12, 20, tzinfo=UTC))),
    )


def test_expired_link_sends_a_working_one_to_the_invited_address(db_session: Session) -> None:
    raw = seed_link(db_session, seed_account(db_session, UserStatus.INVITED), expired=True)
    sender = CapturingEmailSender()

    _service(db_session, sender).renew_by_token(raw)

    assert sender.invitation_email == "m@example.com"
    assert sender.invitation_link is not None
    consumer = TokenConsumer(AuthTokenRepository(db_session), TokenFactory())
    from_mail = CapturingEmailSender.token_from(sender.invitation_link)
    assert consumer.consume(from_mail, TokenKind.INVITE) is not None


@pytest.mark.parametrize("status", [UserStatus.ACTIVE, UserStatus.DISABLED])
def test_only_invited_users_are_renewed(db_session: Session, status: UserStatus) -> None:
    raw = seed_link(db_session, seed_account(db_session, status), used=True)
    sender = CapturingEmailSender()
    service = _service(db_session, sender)

    service.renew_by_token(raw)
    service.renew_by_token("unknown")
    service.renew_by_email("m@example.com")

    assert sender.invitation_link is None


def test_repeated_renewal_is_throttled(db_session: Session) -> None:
    raw = seed_link(db_session, seed_account(db_session, UserStatus.INVITED), expired=True)
    sender = CapturingEmailSender()
    service = _service(db_session, sender)
    service.renew_by_token(raw)
    sender.invitation_link = None

    service.renew_by_token(raw)

    assert sender.invitation_link is None


def test_by_email_skips_an_invitation_the_manager_has_not_sent_yet(db_session: Session) -> None:
    user = seed_account(db_session, UserStatus.INVITED)
    sender = CapturingEmailSender()
    service = _service(db_session, sender)

    service.renew_by_email("m@example.com")
    assert sender.invitation_link is None

    seed_link(db_session, user, expired=True)
    service.renew_by_email("M@Example.com")
    assert sender.invitation_link is not None
