import uuid

from backend.app.client.institutions.institution_repository import InstitutionRepository
from backend.app.client.users.network_access_repository import NetworkAccessRepository
from backend.app.models.client.user import User
from backend.app.models.client.user_role import UserRole


class ActiveInstitutionResolver:
    def __init__(
        self, grants: NetworkAccessRepository, institutions: InstitutionRepository
    ) -> None:
        self._grants = grants
        self._institutions = institutions

    def effective(self, user: User, requested: uuid.UUID | None) -> uuid.UUID | None:
        if requested is not None and self.can_enter(user, requested):
            return requested
        return user.institution_id

    def can_enter(self, user: User, institution_id: uuid.UUID) -> bool:
        if user.institution_id is None:
            return False
        if institution_id == user.institution_id:
            return True
        return self._is_granted(user, institution_id)

    def granted_institutions(self, user: User) -> list[uuid.UUID]:
        if user.institution_id is None:
            return []
        return [
            institution_id
            for institution_id in self._grants.institutions_of(user.id)
            if self._is_granted(user, institution_id)
        ]

    def _is_granted(self, user: User, institution_id: uuid.UUID) -> bool:
        if user.role != UserRole.MANAGER:
            return False
        if not self._grants.has_access(user.id, institution_id):
            return False
        institution = self._institutions.get(institution_id)
        return institution is not None and institution.is_active
