from collections.abc import Callable

from sqlalchemy.orm import Session

from backend.app.client.database.tenant_binding import TenantBinding
from backend.app.client.users.user_repository import UserRepository
from backend.app.models.client.institution import Institution
from backend.app.models.client.network_access_grant import NetworkAccessGrant
from backend.app.models.client.user import User
from backend.app.models.client.user_role import UserRole

SeedUser = Callable[..., User]
SeedInstitution = Callable[..., Institution]


def _grant(session: Session, user: User, institution: Institution) -> None:
    session.add(
        NetworkAccessGrant(user_id=user.id, institution_id=institution.id, granted_by=user.id)
    )
    session.flush()


def test_granted_manager_is_listed_in_the_branch(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution
) -> None:
    branch = seed_institution("סניף")
    manager = seed_user("net", UserRole.MANAGER)
    seed_user("local", UserRole.MANAGER, institution_id=branch.id)
    _grant(db_session, manager, branch)

    TenantBinding.bind(db_session, branch.id)

    assert {user.username for user in UserRepository(db_session).list_all()} == {"net", "local"}


def test_granted_non_manager_is_not_listed_in_the_branch(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution
) -> None:
    branch = seed_institution("סניף")
    instructor = seed_user("teacher", UserRole.INSTRUCTOR)
    _grant(db_session, instructor, branch)

    TenantBinding.bind(db_session, branch.id)

    assert UserRepository(db_session).list_all() == []


def test_is_member_covers_home_and_granted_institutions(
    db_session: Session,
    seed_user: SeedUser,
    seed_institution: SeedInstitution,
    institution: Institution,
) -> None:
    branch = seed_institution("סניף")
    other = seed_institution("אחר")
    manager = seed_user("net", UserRole.MANAGER)
    _grant(db_session, manager, branch)
    users = UserRepository(db_session)

    assert users.is_member(manager, institution.id)
    assert users.is_member(manager, branch.id)
    assert not users.is_member(manager, other.id)


def test_get_home_member_hides_a_visiting_manager(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution
) -> None:
    branch = seed_institution("סניף")
    manager = seed_user("net", UserRole.MANAGER)
    local = seed_user("local", UserRole.MANAGER, institution_id=branch.id)
    _grant(db_session, manager, branch)

    TenantBinding.bind(db_session, branch.id)
    users = UserRepository(db_session)

    assert users.get_home_member(manager.id) is None
    assert users.get_home_member(local.id) is local


def test_network_candidates_span_institutions_and_keep_grant_holders(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution
) -> None:
    branch = seed_institution("סניף")
    seed_user("a-home", UserRole.MANAGER)
    seed_user("b-branch", UserRole.MANAGER, institution_id=branch.id)
    seed_user("teacher", UserRole.INSTRUCTOR)
    seed_user("root", UserRole.SUPER_ADMIN)
    demoted = seed_user("demoted", UserRole.INSTRUCTOR)
    _grant(db_session, demoted, branch)

    candidates = UserRepository(db_session).list_network_candidates()

    assert {user.username for user in candidates} == {"a-home", "b-branch", "demoted"}
