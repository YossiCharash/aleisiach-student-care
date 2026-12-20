from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.app.client.audit.audit_log_repository import AuditLogRepository
from backend.app.client.auth.auth_token_repository import AuthTokenRepository
from backend.app.client.auth.session_repository import SessionRepository
from backend.app.client.database.provider import get_session
from backend.app.client.institutions.institution_repository import InstitutionRepository
from backend.app.client.users.user_repository import UserRepository
from backend.app.configuration.bootstrap import Bootstrap
from backend.app.configuration.provider import get_bootstrap
from backend.app.routes.security import (
    CredentialsDep,
    CurrentUser,
    Manager,
    build_session_service,
)
from backend.app.schema.routes.invitation_accept_request import InvitationAcceptRequest
from backend.app.schema.routes.link_status_response import LinkStatusResponse
from backend.app.schema.routes.link_token_request import LinkTokenRequest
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
from backend.app.service.auth.email_request_throttle import EmailRequestThrottle
from backend.app.service.auth.invitation_dispatcher_factory import InvitationDispatcherFactory
from backend.app.service.auth.invitation_renewal_service import InvitationRenewalService
from backend.app.service.auth.invitation_service import InvitationService
from backend.app.service.auth.invitation_service_factory import InvitationServiceFactory
from backend.app.service.auth.link_status_service import LinkStatusService
from backend.app.service.auth.password_change_service import PasswordChangeService
from backend.app.service.auth.password_reset_service import PasswordResetService
from backend.app.service.auth.session_opener import SessionOpener
from backend.app.service.auth.session_service import SessionService
from backend.app.service.auth.token_consumer import TokenConsumer
from backend.app.service.auth.token_issuer import TokenIssuer
from backend.app.utils.routes.rate_limit import rate_limited
from backend.app.utils.routes.request_context import get_auth_event_context

SessionDep = Annotated[Session, Depends(get_session)]
BootstrapDep = Annotated[Bootstrap, Depends(get_bootstrap)]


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


def _email_request_throttle(bootstrap: Bootstrap) -> EmailRequestThrottle:
    return EmailRequestThrottle(bootstrap.settings.auth, bootstrap.clock)


def get_link_status_service(session: SessionDep, bootstrap: BootstrapDep) -> LinkStatusService:
    return LinkStatusService(
        UserRepository(session),
        TokenConsumer(AuthTokenRepository(session), bootstrap.token_factory),
    )


def get_invitation_renewal_service(
    session: SessionDep, bootstrap: BootstrapDep
) -> InvitationRenewalService:
    tokens = AuthTokenRepository(session)
    return InvitationRenewalService(
        UserRepository(session),
        tokens,
        TokenConsumer(tokens, bootstrap.token_factory),
        InvitationDispatcherFactory.create(session, bootstrap),
        _email_request_throttle(bootstrap),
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
        _email_request_throttle(bootstrap),
        get_invitation_renewal_service(session, bootstrap),
        _credential_reset_finalizer(session, bootstrap),
        AuditLogger(AuditLogRepository(session)),
    )


def get_session_service(session: SessionDep, bootstrap: BootstrapDep) -> SessionService:
    return build_session_service(session, bootstrap)


def get_session_opener(session: SessionDep, bootstrap: BootstrapDep) -> SessionOpener:
    return SessionOpener(InstitutionRepository(session), build_session_service(session, bootstrap))


InvitationDep = Annotated[InvitationService, Depends(get_invitation_service)]
AuthenticationDep = Annotated[AuthenticationService, Depends(get_authentication_service)]
PasswordChangeDep = Annotated[PasswordChangeService, Depends(get_password_change_service)]
PasswordResetDep = Annotated[PasswordResetService, Depends(get_password_reset_service)]
LinkStatusDep = Annotated[LinkStatusService, Depends(get_link_status_service)]
InvitationRenewalDep = Annotated[InvitationRenewalService, Depends(get_invitation_renewal_service)]
SessionServiceDep = Annotated[SessionService, Depends(get_session_service)]
SessionOpenerDep = Annotated[SessionOpener, Depends(get_session_opener)]
AuthEventContextDep = Annotated[AuthEventContext, Depends(get_auth_event_context)]

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/login",
    response_model=LoginResponse,
    dependencies=[Depends(rate_limited("login"))],
)
def login(
    request: LoginRequest,
    auth: AuthenticationDep,
    opener: SessionOpenerDep,
    context: AuthEventContextDep,
) -> LoginResponse:
    return opener.open(auth.authenticate(request.username, request.password, context))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(credentials: CredentialsDep, sessions: SessionServiceDep) -> None:
    if credentials is not None:
        sessions.revoke(credentials.credentials)


@router.post("/invitations", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_invitation(
    request: InvitationCommand, service: InvitationDep, manager: Manager
) -> UserResponse:
    return service.invite(request, manager.id)


@router.post(
    "/invitations/accept",
    response_model=LoginResponse,
    dependencies=[Depends(rate_limited("invitation_accept"))],
)
def accept_invitation(
    request: InvitationAcceptRequest,
    service: InvitationDep,
    opener: SessionOpenerDep,
    context: AuthEventContextDep,
) -> LoginResponse:
    return opener.open(service.accept(request.token, request.username, request.password, context))


@router.post(
    "/invitations/status",
    response_model=LinkStatusResponse,
    dependencies=[Depends(rate_limited("link_status"))],
)
def get_invitation_status(request: LinkTokenRequest, service: LinkStatusDep) -> LinkStatusResponse:
    return LinkStatusResponse(status=service.invitation(request.token))


@router.post(
    "/invitations/renew",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(rate_limited("invitation_renew"))],
)
def renew_invitation(request: LinkTokenRequest, service: InvitationRenewalDep) -> None:
    service.renew_by_token(request.token)


@router.post("/password/change", response_model=PasswordChangeResponse)
def change_password(
    request: PasswordChangeRequest,
    service: PasswordChangeDep,
    user: CurrentUser,
    context: AuthEventContextDep,
    sessions: SessionServiceDep,
) -> PasswordChangeResponse:
    service.change(user.id, request.current_password, request.new_password, context)
    return PasswordChangeResponse(token=sessions.create(user.id))


@router.post(
    "/password-reset/request",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(rate_limited("password_reset_request"))],
)
def request_password_reset(request: PasswordResetRequest, service: PasswordResetDep) -> None:
    service.request(request.email)


@router.post(
    "/password-reset/status",
    response_model=LinkStatusResponse,
    dependencies=[Depends(rate_limited("link_status"))],
)
def get_password_reset_status(
    request: LinkTokenRequest, service: LinkStatusDep
) -> LinkStatusResponse:
    return LinkStatusResponse(status=service.password_reset(request.token))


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
