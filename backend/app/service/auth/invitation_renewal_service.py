from backend.app.client.auth.auth_token_repository import AuthTokenRepository
from backend.app.client.users.user_repository import UserRepository
from backend.app.models.client.token_kind import TokenKind
from backend.app.models.client.user import User
from backend.app.models.client.user_status import UserStatus
from backend.app.service.auth.email_request_throttle import EmailRequestThrottle
from backend.app.service.auth.invitation_dispatcher import InvitationDispatcher
from backend.app.service.auth.token_consumer import TokenConsumer


class InvitationRenewalService:
    def __init__(
        self,
        users: UserRepository,
        tokens: AuthTokenRepository,
        token_consumer: TokenConsumer,
        invitation_dispatcher: InvitationDispatcher,
        throttle: EmailRequestThrottle,
    ) -> None:
        self._users = users
        self._tokens = tokens
        self._token_consumer = token_consumer
        self._dispatcher = invitation_dispatcher
        self._throttle = throttle

    def renew_by_token(self, raw_token: str) -> None:
        token = self._token_consumer.find(raw_token, TokenKind.INVITE)
        user = None if token is None else self._users.get_account(token.user_id)
        if user is not None:
            self._renew(user)

    def renew_by_email(self, email: str) -> None:
        for user in self._users.list_by_email(email, UserStatus.INVITED):
            if self._tokens.was_issued(user.id, TokenKind.INVITE):
                self._renew(user)

    def _renew(self, user: User) -> None:
        if user.status is UserStatus.INVITED and self._throttle.try_acquire(user):
            self._dispatcher.dispatch(user.id, user.email)
