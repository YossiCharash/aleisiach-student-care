from backend.app.client.users.user_repository import UserRepository
from backend.app.models.client.token_kind import TokenKind
from backend.app.models.client.user_status import UserStatus
from backend.app.schema.routes.link_status import LinkStatus
from backend.app.service.auth.token_consumer import TokenConsumer


class LinkStatusService:
    def __init__(self, users: UserRepository, token_consumer: TokenConsumer) -> None:
        self._users = users
        self._token_consumer = token_consumer

    def invitation(self, raw_token: str) -> LinkStatus:
        token = self._token_consumer.find(raw_token, TokenKind.INVITE)
        user = None if token is None else self._users.get_account(token.user_id)
        if token is None or user is None or user.status is UserStatus.DISABLED:
            return LinkStatus.INVALID
        if user.status is UserStatus.ACTIVE:
            return LinkStatus.ALREADY_ACTIVE
        return LinkStatus.VALID if self._token_consumer.is_usable(token) else LinkStatus.EXPIRED

    def password_reset(self, raw_token: str) -> LinkStatus:
        token = self._token_consumer.find(raw_token, TokenKind.PASSWORD_RESET)
        if token is None:
            return LinkStatus.INVALID
        return LinkStatus.VALID if self._token_consumer.is_usable(token) else LinkStatus.EXPIRED
