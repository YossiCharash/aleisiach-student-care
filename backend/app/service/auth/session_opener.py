from backend.app.client.institutions.institution_repository import InstitutionRepository
from backend.app.errors.service.institution_inactive_error import InstitutionInactiveError
from backend.app.schema.routes.login_response import LoginResponse
from backend.app.schema.routes.user_response import UserResponse
from backend.app.service.auth.session_service import SessionService


class SessionOpener:
    def __init__(self, institutions: InstitutionRepository, sessions: SessionService) -> None:
        self._institutions = institutions
        self._sessions = sessions

    def open(self, user: UserResponse) -> LoginResponse:
        institution_name = self._active_institution_name(user)
        return LoginResponse(
            token=self._sessions.create(user.id),
            user=user,
            institution_name=institution_name,
        )

    def _active_institution_name(self, user: UserResponse) -> str | None:
        if user.institution_id is None:
            return None
        institution = self._institutions.get(user.institution_id)
        if institution is None or not institution.is_active:
            raise InstitutionInactiveError
        return institution.name
