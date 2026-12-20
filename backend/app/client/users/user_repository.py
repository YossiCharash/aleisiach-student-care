import uuid

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from backend.app.client.database.tenant_binding import TenantBinding
from backend.app.models.client.user import User
from backend.app.models.client.user_status import UserStatus


class UserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, user: User) -> User:
        if user.institution_id is None:
            user.institution_id = TenantBinding.require(self._session)
        self._session.add(user)
        self._session.flush()
        return user

    def commit(self) -> None:
        self._session.commit()

    def get_account(self, user_id: uuid.UUID) -> User | None:
        with TenantBinding.platform(self._session):
            return self._session.get(User, user_id, populate_existing=True)

    def get(self, user_id: uuid.UUID) -> User | None:
        return self._session.get(User, user_id, populate_existing=True)

    def list_all(self) -> list[User]:
        return list(self._session.scalars(select(User).order_by(User.full_name)).all())

    def get_by_email(self, email: str) -> User | None:
        return self._session.scalar(select(User).where(self._same_email(email)))

    def list_by_email(self, email: str, status: UserStatus) -> list[User]:
        with TenantBinding.platform(self._session):
            statement = (
                select(User)
                .where(self._same_email(email), User.status == status)
                .order_by(User.username)
            )
            return list(self._session.scalars(statement).all())

    def get_by_username(self, username: str) -> User | None:
        matches = self._list_by_username(username)
        exact = next((user for user in matches if user.username == username), None)
        if exact is not None:
            return exact
        return matches[0] if len(matches) == 1 else None

    def get_by_login(self, identifier: str) -> User | None:
        user = self.get_by_username(identifier)
        if user is not None:
            return user
        by_email = self.list_by_email(identifier, UserStatus.ACTIVE)
        return by_email[0] if len(by_email) == 1 else None

    def is_username_available(self, username: str, email: str) -> bool:
        if self._list_by_username(username):
            return False
        if username.lower() == email.lower():
            return True
        with TenantBinding.platform(self._session):
            statement = select(User.id).where(self._same_email(username)).limit(1)
            return self._session.scalar(statement) is None

    def _list_by_username(self, username: str) -> list[User]:
        with TenantBinding.platform(self._session):
            statement = select(User).where(func.lower(User.username) == username.lower())
            return list(self._session.scalars(statement).all())

    @staticmethod
    def _same_email(email: str) -> ColumnElement[bool]:
        return func.lower(User.email) == email.lower()
