import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from backend.app.models.client.auth_token import AuthToken
from backend.app.models.client.token_kind import TokenKind
from backend.app.models.client.user import User
from backend.app.models.client.user_role import UserRole
from backend.app.models.client.user_status import UserStatus
from backend.app.utils.service.token_factory import TokenFactory
from backend.tests.conftest import DEFAULT_INSTITUTION_ID


def seed_account(
    session: Session,
    status: UserStatus,
    email: str = "m@example.com",
    username: str | None = None,
    institution_id: uuid.UUID = DEFAULT_INSTITUTION_ID,
) -> User:
    user = User(
        full_name="Manager",
        email=email,
        username=username,
        role=UserRole.MANAGER,
        status=status,
        institution_id=institution_id,
    )
    session.add(user)
    session.flush()
    return user


def seed_link(
    session: Session,
    user: User,
    kind: TokenKind = TokenKind.INVITE,
    expired: bool = False,
    used: bool = False,
) -> str:
    raw, token_hash = TokenFactory().create()
    now = datetime.now(UTC)
    session.add(
        AuthToken(
            user_id=user.id,
            kind=kind,
            token_hash=token_hash,
            expires_at=now + timedelta(hours=-1 if expired else 1),
            used_at=now if used else None,
        )
    )
    session.flush()
    return raw
