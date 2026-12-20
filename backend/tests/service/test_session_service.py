from sqlalchemy.orm import Session

from backend.app.client.auth.session_repository import SessionRepository
from backend.app.configuration.auth.auth_settings import AuthSettings
from backend.app.service.auth.session_service import SessionService
from backend.app.utils.service.token_factory import TokenFactory
from backend.tests.conftest import DEFAULT_INSTITUTION_ID
from backend.tests.support.seeding import seed_actor


def _service(session: Session) -> SessionService:
    return SessionService(SessionRepository(session), TokenFactory(), AuthSettings())


def test_create_then_resolve_returns_user_id(db_session: Session) -> None:
    service = _service(db_session)
    user_id = seed_actor(db_session)

    token = service.create(user_id)

    identity = service.resolve(token)

    assert identity is not None
    assert identity.user_id == user_id
    assert identity.active_institution_id is None


def test_revoke_invalidates_session(db_session: Session) -> None:
    service = _service(db_session)
    token = service.create(seed_actor(db_session))

    service.revoke(token)

    assert service.resolve(token) is None


def test_resolve_unknown_token_returns_none(db_session: Session) -> None:
    assert _service(db_session).resolve("not-a-real-token") is None


def test_set_active_institution_is_returned_by_resolve(db_session: Session) -> None:
    service = _service(db_session)
    token = service.create(seed_actor(db_session))

    service.set_active_institution(token, DEFAULT_INSTITUTION_ID)
    identity = service.resolve(token)

    assert identity is not None
    assert identity.active_institution_id == DEFAULT_INSTITUTION_ID


def test_set_active_institution_ignores_a_revoked_session(db_session: Session) -> None:
    service = _service(db_session)
    token = service.create(seed_actor(db_session))
    service.revoke(token)

    service.set_active_institution(token, DEFAULT_INSTITUTION_ID)

    assert service.resolve(token) is None
