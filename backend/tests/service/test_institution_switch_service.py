from collections.abc import Callable

import pytest
from sqlalchemy.orm import Session

from backend.app.client.auth.session_repository import SessionRepository
from backend.app.client.institutions.institution_repository import InstitutionRepository
from backend.app.client.users.network_access_repository import NetworkAccessRepository
from backend.app.configuration.auth.auth_settings import AuthSettings
from backend.app.errors.service.not_found_error import NotFoundError
from backend.app.models.client.institution import Institution
from backend.app.models.client.network_access_grant import NetworkAccessGrant
from backend.app.models.client.user import User
from backend.app.models.client.user_role import UserRole
from backend.app.service.auth.active_institution_resolver import ActiveInstitutionResolver
from backend.app.service.auth.institution_switch_service import InstitutionSwitchService
from backend.app.service.auth.session_service import SessionService
from backend.app.utils.service.token_factory import TokenFactory

SeedUser = Callable[..., User]
SeedInstitution = Callable[..., Institution]


def _sessions(session: Session) -> SessionService:
    return SessionService(SessionRepository(session), TokenFactory(), AuthSettings())


def _service(session: Session) -> InstitutionSwitchService:
    institutions = InstitutionRepository(session)
    return InstitutionSwitchService(
        ActiveInstitutionResolver(NetworkAccessRepository(session), institutions),
        _sessions(session),
        institutions,
    )


def _grant(session: Session, user: User, institution: Institution) -> None:
    session.add(
        NetworkAccessGrant(user_id=user.id, institution_id=institution.id, granted_by=user.id)
    )
    session.flush()


def test_options_list_home_first_then_granted_by_name(
    db_session: Session,
    seed_user: SeedUser,
    seed_institution: SeedInstitution,
    institution: Institution,
) -> None:
    manager = seed_user("net", UserRole.MANAGER)
    _grant(db_session, manager, seed_institution("ת סניף"))
    _grant(db_session, manager, seed_institution("א סניף"))

    options = _service(db_session).options(manager, None)

    assert options.active_institution_id == institution.id
    assert [option.name for option in options.institutions] == [
        institution.name,
        "א סניף",
        "ת סניף",
    ]
    assert [option.is_home for option in options.institutions] == [True, False, False]


def test_switch_stores_the_branch_on_the_session(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution
) -> None:
    branch = seed_institution("סניף")
    manager = seed_user("net", UserRole.MANAGER)
    _grant(db_session, manager, branch)
    token = _sessions(db_session).create(manager.id)

    result = _service(db_session).switch(manager, token, branch.id)
    identity = _sessions(db_session).resolve(token)

    assert result.active_institution_id == branch.id
    assert identity is not None
    assert identity.active_institution_id == branch.id


def test_switching_home_clears_the_session_choice(
    db_session: Session,
    seed_user: SeedUser,
    seed_institution: SeedInstitution,
    institution: Institution,
) -> None:
    branch = seed_institution("סניף")
    manager = seed_user("net", UserRole.MANAGER)
    _grant(db_session, manager, branch)
    token = _sessions(db_session).create(manager.id)
    service = _service(db_session)
    service.switch(manager, token, branch.id)

    service.switch(manager, token, institution.id)
    identity = _sessions(db_session).resolve(token)

    assert identity is not None
    assert identity.active_institution_id is None


def test_switching_to_an_ungranted_institution_is_not_found(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution
) -> None:
    manager = seed_user("net", UserRole.MANAGER)
    token = _sessions(db_session).create(manager.id)

    with pytest.raises(NotFoundError):
        _service(db_session).switch(manager, token, seed_institution("סניף").id)
