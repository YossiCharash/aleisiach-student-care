import uuid
from collections.abc import Callable

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.client.audit.audit_log_repository import AuditLogRepository
from backend.app.client.database.tenant_binding import TenantBinding
from backend.app.client.institutions.institution_repository import InstitutionRepository
from backend.app.client.users.network_access_repository import NetworkAccessRepository
from backend.app.client.users.user_repository import UserRepository
from backend.app.errors.service.network_manager_not_found_error import (
    NetworkManagerNotFoundError,
)
from backend.app.errors.service.network_manager_same_institution_error import (
    NetworkManagerSameInstitutionError,
)
from backend.app.errors.service.not_found_error import NotFoundError
from backend.app.models.client.audit_action import AuditAction
from backend.app.models.client.audit_log import AuditLog
from backend.app.models.client.institution import Institution
from backend.app.models.client.user import User
from backend.app.models.client.user_role import UserRole
from backend.app.service.audit.audit_logger import AuditLogger
from backend.app.service.institutions.network_manager_service import NetworkManagerService

SeedUser = Callable[..., User]
SeedInstitution = Callable[..., Institution]
ACTOR = uuid.uuid4()


def _service(session: Session) -> NetworkManagerService:
    return NetworkManagerService(
        InstitutionRepository(session),
        NetworkAccessRepository(session),
        UserRepository(session),
        AuditLogger(AuditLogRepository(session)),
    )


def _audit_actions(session: Session) -> list[AuditAction]:
    with TenantBinding.platform(session):
        return list(
            session.scalars(
                select(AuditLog.action).where(AuditLog.entity_type == "network_access")
            ).all()
        )


def test_sets_several_institutions_and_audits_each(
    db_session: Session,
    seed_user: SeedUser,
    seed_institution: SeedInstitution,
    institution: Institution,
) -> None:
    branches = [seed_institution(name) for name in ("א", "ב", "ג")]
    manager = seed_user("net", UserRole.MANAGER)

    response = _service(db_session).set_institutions(
        manager.id, [branch.id for branch in branches], ACTOR
    )

    assert response.home_institution_name == institution.name
    assert response.institution_ids == [branch.id for branch in branches]
    assert _audit_actions(db_session) == [AuditAction.CREATE] * 3


def test_saving_again_changes_only_the_difference(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution
) -> None:
    kept, dropped, new = (seed_institution(name) for name in ("א", "ב", "ג"))
    manager = seed_user("net", UserRole.MANAGER)
    service = _service(db_session)
    service.set_institutions(manager.id, [kept.id, dropped.id], ACTOR)

    response = service.set_institutions(manager.id, [kept.id, new.id], ACTOR)

    assert response.institution_ids == [kept.id, new.id]
    actions = _audit_actions(db_session)
    assert actions.count(AuditAction.CREATE) == 3
    assert actions.count(AuditAction.ARCHIVE) == 1


def test_rejects_the_home_institution(
    db_session: Session, seed_user: SeedUser, institution: Institution
) -> None:
    manager = seed_user("net", UserRole.MANAGER)

    with pytest.raises(NetworkManagerSameInstitutionError):
        _service(db_session).set_institutions(manager.id, [institution.id], ACTOR)


@pytest.mark.parametrize("role", [UserRole.INSTRUCTOR, UserRole.SUPER_ADMIN])
def test_only_managers_may_be_granted(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution, role: UserRole
) -> None:
    user = seed_user("other", role)

    with pytest.raises(NetworkManagerNotFoundError):
        _service(db_session).set_institutions(user.id, [seed_institution("סניף").id], ACTOR)


def test_an_unknown_institution_grants_nothing(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution
) -> None:
    manager = seed_user("net", UserRole.MANAGER)
    service = _service(db_session)

    with pytest.raises(NotFoundError):
        service.set_institutions(manager.id, [seed_institution("סניף").id, uuid.uuid4()], ACTOR)

    assert [item.institution_ids for item in service.list_managers()] == [[]]


def test_a_demoted_manager_can_still_be_cleared(
    db_session: Session, seed_user: SeedUser, seed_institution: SeedInstitution
) -> None:
    manager = seed_user("net", UserRole.MANAGER)
    service = _service(db_session)
    service.set_institutions(manager.id, [seed_institution("סניף").id], ACTOR)
    manager.role = UserRole.INSTRUCTOR
    db_session.flush()

    assert service.set_institutions(manager.id, [], ACTOR).institution_ids == []
