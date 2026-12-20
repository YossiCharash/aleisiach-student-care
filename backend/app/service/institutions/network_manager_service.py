import uuid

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
from backend.app.models.client.network_access_grant import NetworkAccessGrant
from backend.app.models.client.user import User
from backend.app.models.client.user_role import UserRole
from backend.app.models.client.user_status import UserStatus
from backend.app.schema.routes.network_manager_response import NetworkManagerResponse
from backend.app.service.audit.audit_logger import AuditLogger
from backend.app.service.audit.entity_audit_recorder import EntityAuditRecorder

_INSTITUTION = "institution"
_ENTITY_TYPE = "network_access"


class NetworkManagerService:
    def __init__(
        self,
        institutions: InstitutionRepository,
        grants: NetworkAccessRepository,
        users: UserRepository,
        audit_logger: AuditLogger,
    ) -> None:
        self._institutions = institutions
        self._grants = grants
        self._users = users
        self._audit = EntityAuditRecorder(audit_logger, _ENTITY_TYPE)

    def list_managers(self) -> list[NetworkManagerResponse]:
        names = self._institution_names()
        granted = self._grants.institutions_by_user()
        return [
            self._describe(user, user.institution_id, names, granted.get(user.id, []))
            for user in self._users.list_network_candidates()
            if user.institution_id is not None
        ]

    def set_institutions(
        self, user_id: uuid.UUID, institution_ids: list[uuid.UUID], actor_id: uuid.UUID
    ) -> NetworkManagerResponse:
        user = self._users.get_account(user_id)
        if user is None or user.institution_id is None:
            raise NetworkManagerNotFoundError
        if user.institution_id in institution_ids:
            raise NetworkManagerSameInstitutionError
        names = self._institution_names()
        if not names.keys() >= set(institution_ids):
            raise NotFoundError(_INSTITUTION)

        current = self._grants.institutions_of(user_id)
        added = [item for item in institution_ids if item not in current]
        if added and not _is_active_manager(user):
            raise NetworkManagerNotFoundError
        for institution_id in added:
            self._grant(user_id, institution_id, actor_id)
        for institution_id in current:
            if institution_id not in institution_ids:
                self._revoke(user_id, institution_id, actor_id)
        return self._describe(
            user, user.institution_id, names, self._grants.institutions_of(user_id)
        )

    def _grant(self, user_id: uuid.UUID, institution_id: uuid.UUID, actor_id: uuid.UUID) -> None:
        self._grants.add(
            NetworkAccessGrant(user_id=user_id, institution_id=institution_id, granted_by=actor_id)
        )
        self._audit.record(actor_id, AuditAction.CREATE, user_id, [_change(institution_id)])

    def _revoke(self, user_id: uuid.UUID, institution_id: uuid.UUID, actor_id: uuid.UUID) -> None:
        self._grants.remove(user_id, institution_id)
        self._audit.record(actor_id, AuditAction.ARCHIVE, user_id, [_change(institution_id)])

    def _institution_names(self) -> dict[uuid.UUID, str]:
        return {item.id: item.name for item in self._institutions.list_all()}

    @staticmethod
    def _describe(
        user: User,
        home_id: uuid.UUID,
        names: dict[uuid.UUID, str],
        institution_ids: list[uuid.UUID],
    ) -> NetworkManagerResponse:
        return NetworkManagerResponse(
            user_id=user.id,
            full_name=user.full_name,
            email=user.email,
            home_institution_id=home_id,
            home_institution_name=names[home_id],
            institution_ids=sorted(institution_ids, key=lambda item: names[item]),
        )


def _is_active_manager(user: User) -> bool:
    return user.role == UserRole.MANAGER and user.status == UserStatus.ACTIVE


def _change(institution_id: uuid.UUID) -> str:
    return f"institution:{institution_id}"
