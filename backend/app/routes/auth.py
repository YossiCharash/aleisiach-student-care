from typing import Annotated

from fastapi import APIRouter, Depends, status

from backend.app.client.audit.audit_log_repository import AuditLogRepository
from backend.app.client.auth.auth_token_repository import AuthTokenRepository
from backend.app.client.auth.session_repository import SessionRepository
from backend.app.client.database.provider import SessionDep
from backend.app.client.institutions.institution_repository import InstitutionRepository
from backend.app.client.users.user_repository import UserRepository
from backend.app.configuration.bootstrap import Bootstrap
from backend.app.configuration.provider import get_bootstrap
from backend.app.errors.service.authentication_error import AuthenticationError
from backend.app.routes.security import (
    CredentialsDep,
    CurrentUser,
    Manager,
    build_active_institution_resolver,
    build_session_service,
)
from backend.app.schema.routes.accessible_institutions_response import (
    AccessibleInstitutionsResponse,
)
from backend.app.schema.routes.active_institution_request import ActiveInstitutionRequest
from backend.app.schema.routes.invitation_accept_request import InvitationAcceptRequest
from backend.app.schema.routes.login_request import LoginRequest
from backend.app.schema.routes.login_response import LoginResponse
from backend.app.schema.routes.password_change_request import PasswordChangeRequest
from backend.app.schema.routes.password_change_response import PasswordChangeResponse
from backend.app.schema.routes.password_reset_confirm_request import PasswordResetConfirmRequest
from backend.app.schema.routes.password_reset_request import PasswordResetRequest
from backend.app.schema.routes.user_response import UserResponse
from backend.app.schema.service.auth_event_context import AuthEventContext
from backend.app.schema.service.invitation_command import InvitationCommand
from backend.app.service.audit.audit_logger import AuditLogger
from backend.app.service.auth.authentication_service import AuthenticationService
from backend.app.service.auth.credential_reset_finalizer import CredentialResetFinalizer
from backend.app.service.auth.institution_switch_service import InstitutionSwitchService
from backend.app.service.auth.invitation_service import InvitationService
from backend.app.service.auth.invitation_service_factory import InvitationServiceFactory
from backend.app.service.auth.password_change_service import PasswordChangeService
from backend.app.service.auth.password_reset_service import PasswordResetService
from backend.app.service.auth.session_service import SessionService
from backend.app.service.auth.token_consumer import TokenConsumer
from backend.app.service.auth.token_issuer import TokenIssuer
from backend.app.utils.routes.rate_limit import rate_limited
from backend.app.utils.routes.request_context import get_auth_event_context

BootstrapDep = Annotated[Bootstrap, Depends(get_bootstrap)]


def get_institution_repository(session: SessionDep) -> InstitutionRepository:
    return InstitutionRepository(session)


InstitutionsDep = Annotated[InstitutionRepository, Depends(get_institution_repository)]


def get_invitation_service(session: SessionDep, bootstrap: BootstrapDep) -> InvitationService:
    return InvitationServiceFactory.create(session, bootstrap)


def get_authentication_service(
    session: SessionDep, bootstrap: BootstrapDep
) -> AuthenticationService:
    return AuthenticationService(
        UserRepository(session),
        InstitutionRepository(session),
        bootstrap.password_hasher,
        bootstrap.settings.auth,
        bootstrap.clock,
        AuditLogger(AuditLogRepository(session)),
    )


def _credential_reset_finalizer(
    session: SessionDep, bootstrap: BootstrapDep
) -> CredentialResetFinalizer:
    return CredentialResetFinalizer(
        SessionRepository(session),
        AuthTokenRepository(session),
        bootstrap.clock,
    )


def get_password_change_service(
    session: SessionDep, bootstrap: BootstrapDep
) -> PasswordChangeService:
    return PasswordChangeService(
        UserRepository(session),
        bootstrap.password_hasher,
        _credential_reset_finalizer(session, bootstrap),
        AuditLogger(AuditLogRepository(session)),
    )


def get_password_reset_service(
    session: SessionDep, bootstrap: BootstrapDep
) -> PasswordResetService:
    tokens = AuthTokenRepository(session)
    return PasswordResetService(
        UserRepository(session),
        InstitutionRepository(session),
        TokenIssuer(tokens, bootstrap.token_factory),
        TokenConsumer(tokens, bootstrap.token_factory),
        bootstrap.password_hasher,
        bootstrap.email_sender,
        bootstrap.settings.auth,
        bootstrap.settings.email,
        bootstrap.clock,
        _credential_reset_finalizer(session, bootstrap),
        AuditLogger(AuditLogRepository(session)),
    )


def get_session_service(session: SessionDep, bootstrap: BootstrapDep) -> SessionService:
    return build_session_service(session, bootstrap)


def get_institution_switch_service(
    session: SessionDep, bootstrap: BootstrapDep
) -> InstitutionSwitchService:
    return InstitutionSwitchService(
        build_active_institution_resolver(session),
        build_session_service(session, bootstrap),
        InstitutionRepository(session),
    )


InstitutionSwitchDep = Annotated[InstitutionSwitchService, Depends(get_institution_switch_service)]
InvitationDep = Annotated[InvitationService, Depends(get_invitation_service)]
AuthenticationDep = Annotated[AuthenticationService, Depends(get_authentication_service)]
PasswordChangeDep = Annotated[PasswordChangeService, Depends(get_password_change_service)]
PasswordResetDep = Annotated[PasswordResetService, Depends(get_password_reset_service)]
SessionServiceDep = Annotated[SessionService, Depends(get_session_service)]
AuthEventContextDep = Annotated[AuthEventContext, Depends(get_auth_event_context)]


def _require_token(credentials: CredentialsDep) -> str:
    if credentials is None:
        raise AuthenticationError
    return credentials.credentials


TokenDep = Annotated[str, Depends(_require_token)]

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/login",
    response_model=LoginResponse,
    dependencies=[Depends(rate_limited("login"))],
)
def login(
    request: LoginRequest,
    auth: AuthenticationDep,
    sessions: SessionServiceDep,
    context: AuthEventContextDep,
    institutions: InstitutionsDep,
) -> LoginResponse:
    user = auth.authenticate(request.username, request.password, context)
    token = sessions.create(user.id)
    institution = None if user.institution_id is None else institutions.get(user.institution_id)
    return LoginResponse(
        token=token,
        user=user,
        institution_name=None if institution is None else institution.name,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(credentials: CredentialsDep, sessions: SessionServiceDep) -> None:
    if credentials is not None:
        sessions.revoke(credentials.credentials)


@router.get("/institutions", response_model=AccessibleInstitutionsResponse)
def list_accessible_institutions(
    user: CurrentUser,
    token: TokenDep,
    sessions: SessionServiceDep,
    switcher: InstitutionSwitchDep,
) -> AccessibleInstitutionsResponse:
    identity = sessions.resolve(token)
    return switcher.options(user, None if identity is None else identity.active_institution_id)


@router.put("/active-institution", response_model=AccessibleInstitutionsResponse)
def switch_active_institution(
    request: ActiveInstitutionRequest,
    user: CurrentUser,
    token: TokenDep,
    switcher: InstitutionSwitchDep,
) -> AccessibleInstitutionsResponse:
    return switcher.switch(user, token, request.institution_id)


@router.post("/invitations", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_invitation(
    request: InvitationCommand, service: InvitationDep, manager: Manager
) -> UserResponse:
    return service.invite(request, manager.id)


@router.post(
    "/invitations/accept",
    response_model=UserResponse,
    dependencies=[Depends(rate_limited("invitation_accept"))],
)
def accept_invitation(
    request: InvitationAcceptRequest, service: InvitationDep, context: AuthEventContextDep
) -> UserResponse:
    return service.accept(request.token, request.username, request.password, context)


@router.post("/password/change", response_model=PasswordChangeResponse)
def change_password(
    request: PasswordChangeRequest,
    service: PasswordChangeDep,
    user: CurrentUser,
    context: AuthEventContextDep,
    token: TokenDep,
    sessions: SessionServiceDep,
) -> PasswordChangeResponse:
    identity = sessions.resolve(token)
    active_institution_id = None if identity is None else identity.active_institution_id
    service.change(user.id, request.current_password, request.new_password, context)
    return PasswordChangeResponse(token=sessions.create(user.id, active_institution_id))


@router.post(
    "/password-reset/request",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(rate_limited("password_reset_request"))],
)
def request_password_reset(request: PasswordResetRequest, service: PasswordResetDep) -> None:
    service.request(request.email)


@router.post(
    "/password-reset/confirm",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(rate_limited("password_reset_confirm"))],
)
def confirm_password_reset(
    request: PasswordResetConfirmRequest,
    service: PasswordResetDep,
    context: AuthEventContextDep,
) -> None:
    service.reset(request.token, request.new_password, context)
