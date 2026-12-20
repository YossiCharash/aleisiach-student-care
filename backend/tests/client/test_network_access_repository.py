import uuid
from collections.abc import Callable

from sqlalchemy.orm import Session

from backend.app.client.users.network_access_repository import NetworkAccessRepository
from backend.app.models.client.institution import Institution
from backend.app.models.client.network_access_grant import NetworkAccessGrant
from backend.app.models.client.user import User
from backend.app.models.client.user_role import UserRole

SeedUser = Callable[..., User]
SeedInstitution = Callable[..., Institution]


def _grant(session: Session, user_id: uuid.UUID, institution_id: uuid.UUID) -> None:
    NetworkAccessRepository(session).add(
        NetworkAccessGrant(user_id=user_id, institution_id=institution_id, granted_by=user_id)
    )


def test_add_then_has_access(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution
) -> None:
    manager = seed_user("net", UserRole.MANAGER)
    branch = seed_institution("סניף")

    _grant(db_session, manager.id, branch.id)

    assert NetworkAccessRepository(db_session).has_access(manager.id, branch.id)


def test_has_access_is_false_without_a_grant(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution
) -> None:
    manager = seed_user("net", UserRole.MANAGER)

    assert not NetworkAccessRepository(db_session).has_access(
        manager.id, seed_institution("סניף").id
    )


def test_institutions_of_and_by_user(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution
) -> None:
    manager = seed_user("net", UserRole.MANAGER)
    first = seed_institution("א")
    second = seed_institution("ב")
    _grant(db_session, manager.id, first.id)
    _grant(db_session, manager.id, second.id)
    repository = NetworkAccessRepository(db_session)

    assert set(repository.institutions_of(manager.id)) == {first.id, second.id}
    assert {user: set(ids) for user, ids in repository.institutions_by_user().items()} == {
        manager.id: {first.id, second.id}
    }


def test_remove_reports_whether_a_grant_existed(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution
) -> None:
    manager = seed_user("net", UserRole.MANAGER)
    branch = seed_institution("סניף")
    _grant(db_session, manager.id, branch.id)
    repository = NetworkAccessRepository(db_session)

    assert repository.remove(manager.id, branch.id) is True
    assert repository.remove(manager.id, branch.id) is False
    assert not repository.has_access(manager.id, branch.id)
