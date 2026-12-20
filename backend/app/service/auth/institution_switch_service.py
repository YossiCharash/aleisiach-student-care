import uuid

from backend.app.client.institutions.institution_repository import InstitutionRepository
from backend.app.errors.service.not_found_error import NotFoundError
from backend.app.models.client.user import User
from backend.app.schema.routes.accessible_institutions_response import (
    AccessibleInstitutionsResponse,
)
from backend.app.schema.routes.institution_option import InstitutionOption
from backend.app.service.auth.active_institution_resolver import ActiveInstitutionResolver
from backend.app.service.auth.session_service import SessionService

_INSTITUTION = "institution"


class InstitutionSwitchService:
    def __init__(
        self,
        resolver: ActiveInstitutionResolver,
        sessions: SessionService,
        institutions: InstitutionRepository,
    ) -> None:
        self._resolver = resolver
        self._sessions = sessions
        self._institutions = institutions

    def options(self, user: User, requested: uuid.UUID | None) -> AccessibleInstitutionsResponse:
        return AccessibleInstitutionsResponse(
            active_institution_id=self._resolver.effective(user, requested),
            institutions=self._accessible(user),
        )

    def switch(
        self, user: User, raw_token: str, institution_id: uuid.UUID
    ) -> AccessibleInstitutionsResponse:
        if not self._resolver.can_enter(user, institution_id):
            raise NotFoundError(_INSTITUTION)
        stored = None if institution_id == user.institution_id else institution_id
        self._sessions.set_active_institution(raw_token, stored)
        return self.options(user, institution_id)

    def _accessible(self, user: User) -> list[InstitutionOption]:
        if user.institution_id is None:
            return []
        home = self._option(user.institution_id, is_home=True)
        granted = [
            option
            for institution_id in self._resolver.granted_institutions(user)
            if (option := self._option(institution_id, is_home=False)) is not None
        ]
        granted.sort(key=lambda option: option.name)
        return ([home] if home is not None else []) + granted

    def _option(self, institution_id: uuid.UUID, is_home: bool) -> InstitutionOption | None:
        institution = self._institutions.get(institution_id)
        if institution is None:
            return None
        return InstitutionOption(id=institution.id, name=institution.name, is_home=is_home)
