import pytest
from sqlalchemy.orm import Session

from backend.app.client.auth.auth_token_repository import AuthTokenRepository
from backend.app.client.users.user_repository import UserRepository
from backend.app.models.client.token_kind import TokenKind
from backend.app.models.client.user_status import UserStatus
from backend.app.schema.routes.link_status import LinkStatus
from backend.app.service.auth.link_status_service import LinkStatusService
from backend.app.service.auth.token_consumer import TokenConsumer
from backend.app.utils.service.token_factory import TokenFactory
from backend.tests.support.link_tokens import seed_account, seed_link


def _service(session: Session) -> LinkStatusService:
    consumer = TokenConsumer(AuthTokenRepository(session), TokenFactory())
    return LinkStatusService(UserRepository(session), consumer)


@pytest.mark.parametrize(
    ("user_status", "expired", "used", "expected"),
    [
        (UserStatus.INVITED, False, False, LinkStatus.VALID),
        (UserStatus.INVITED, True, False, LinkStatus.EXPIRED),
        (UserStatus.INVITED, False, True, LinkStatus.EXPIRED),
        (UserStatus.ACTIVE, False, True, LinkStatus.ALREADY_ACTIVE),
        (UserStatus.DISABLED, False, True, LinkStatus.INVALID),
    ],
)
def test_invitation_status(
    db_session: Session,
    user_status: UserStatus,
    expired: bool,
    used: bool,
    expected: LinkStatus,
) -> None:
    raw = seed_link(db_session, seed_account(db_session, user_status), expired=expired, used=used)

    assert _service(db_session).invitation(raw) is expected


def test_checking_a_link_does_not_consume_it(db_session: Session) -> None:
    raw = seed_link(db_session, seed_account(db_session, UserStatus.INVITED))
    service = _service(db_session)

    assert service.invitation(raw) is LinkStatus.VALID
    assert service.invitation(raw) is LinkStatus.VALID


def test_reset_link_is_not_an_invitation(db_session: Session) -> None:
    user = seed_account(db_session, UserStatus.ACTIVE)
    raw = seed_link(db_session, user, TokenKind.PASSWORD_RESET)
    service = _service(db_session)

    assert service.password_reset(raw) is LinkStatus.VALID
    assert service.invitation(raw) is LinkStatus.INVALID


def test_used_reset_link_is_expired_and_unknown_is_invalid(db_session: Session) -> None:
    user = seed_account(db_session, UserStatus.ACTIVE)
    raw = seed_link(db_session, user, TokenKind.PASSWORD_RESET, used=True)
    service = _service(db_session)

    assert service.password_reset(raw) is LinkStatus.EXPIRED
    assert service.password_reset("unknown") is LinkStatus.INVALID
