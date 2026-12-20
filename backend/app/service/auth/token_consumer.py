from datetime import UTC, datetime

from backend.app.client.auth.auth_token_repository import AuthTokenRepository
from backend.app.errors.service.invalid_token_error import InvalidTokenError
from backend.app.models.client.auth_token import AuthToken
from backend.app.models.client.token_kind import TokenKind
from backend.app.utils.service.token_factory import TokenFactory


class TokenConsumer:
    def __init__(self, tokens: AuthTokenRepository, token_factory: TokenFactory) -> None:
        self._tokens = tokens
        self._token_factory = token_factory

    def consume(self, raw_token: str, kind: TokenKind) -> AuthToken:
        token = self.find(raw_token, kind)
        if token is None or not self.is_usable(token):
            raise InvalidTokenError
        token.used_at = datetime.now(UTC)
        return token

    def find(self, raw_token: str, kind: TokenKind) -> AuthToken | None:
        token = self._tokens.find_by_hash(self._token_factory.hash_token(raw_token))
        return token if token is not None and token.kind == kind else None

    def is_usable(self, token: AuthToken) -> bool:
        return token.used_at is None and self._as_utc(token.expires_at) > datetime.now(UTC)

    @staticmethod
    def _as_utc(value: datetime) -> datetime:
        return value if value.tzinfo is not None else value.replace(tzinfo=UTC)
