from collections.abc import Callable

from sqlalchemy.orm import Session

from backend.app.client.institutions.institution_repository import InstitutionRepository
from backend.app.client.users.network_access_repository import NetworkAccessRepository
from backend.app.models.client.institution import Institution
from backend.app.models.client.network_access_grant import NetworkAccessGrant
from backend.app.models.client.user import User
from backend.app.models.client.user_role import UserRole
from backend.app.service.auth.active_institution_resolver import ActiveInstitutionResolver

SeedUser = Callable[..., User]
SeedInstitution = Callable[..., Institution]


def _resolver(session: Session) -> ActiveInstitutionResolver:
    return ActiveInstitutionResolver(
        NetworkAccessRepository(session), InstitutionRepository(session)
    )


def _grant(session: Session, user: User, institution: Institution) -> None:
    session.add(
        NetworkAccessGrant(user_id=user.id, institution_id=institution.id, granted_by=user.id)
    )
    session.flush()


def test_without_a_request_the_home_institution_is_active(
    db_session: Session, seed_user: SeedUser, institution: Institution
) -> None:
    manager = seed_user("net", UserRole.MANAGER)

    assert _resolver(db_session).effective(manager, None) == institution.id


def test_a_granted_institution_becomes_active(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution
) -> None:
    branch = seed_institution("סניף")
    manager = seed_user("net", UserRole.MANAGER)
    _grant(db_session, manager, branch)

    assert _resolver(db_session).effective(manager, branch.id) == branch.id


def test_an_ungranted_request_falls_back_home(
    db_session: Session,
    seed_user: SeedUser,
    seed_institution: SeedInstitution,
    institution: Institution,
) -> None:
    manager = seed_user("net", UserRole.MANAGER)

    assert _resolver(db_session).effective(manager, seed_institution("סניף").id) == institution.id


def test_an_inactive_branch_cannot_be_entered(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution
) -> None:
    branch = seed_institution("סניף", is_active=False)
    manager = seed_user("net", UserRole.MANAGER)
    _grant(db_session, manager, branch)
    resolver = _resolver(db_session)

    assert not resolver.can_enter(manager, branch.id)
    assert resolver.granted_institutions(manager) == []


def test_a_non_manager_grant_is_ignored(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution
) -> None:
    branch = seed_institution("סניף")
    instructor = seed_user("teacher", UserRole.INSTRUCTOR)
    _grant(db_session, instructor, branch)

    assert not _resolver(db_session).can_enter(instructor, branch.id)


def test_a_super_admin_enters_nothing(
    db_session: Session, seed_user: SeedUser, institution: Institution
) -> None:
    admin = seed_user("root", UserRole.SUPER_ADMIN)
    resolver = _resolver(db_session)

    assert resolver.effective(admin, institution.id) is None
    assert resolver.granted_institutions(admin) == []
