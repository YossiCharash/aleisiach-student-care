import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.client.network_access_grant import NetworkAccessGrant


class NetworkAccessRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, grant: NetworkAccessGrant) -> NetworkAccessGrant:
        self._session.add(grant)
        self._session.flush()
        return grant

    def get(self, user_id: uuid.UUID, institution_id: uuid.UUID) -> NetworkAccessGrant | None:
        return self._session.get(NetworkAccessGrant, (user_id, institution_id))

    def has_access(self, user_id: uuid.UUID, institution_id: uuid.UUID) -> bool:
        return self.get(user_id, institution_id) is not None

    def remove(self, user_id: uuid.UUID, institution_id: uuid.UUID) -> bool:
        grant = self.get(user_id, institution_id)
        if grant is None:
            return False
        self._session.delete(grant)
        self._session.flush()
        return True

    def institutions_by_user(self) -> dict[uuid.UUID, list[uuid.UUID]]:
        grouped: dict[uuid.UUID, list[uuid.UUID]] = {}
        for grant in self._session.scalars(select(NetworkAccessGrant)):
            grouped.setdefault(grant.user_id, []).append(grant.institution_id)
        return grouped

    def institutions_of(self, user_id: uuid.UUID) -> list[uuid.UUID]:
        statement = select(NetworkAccessGrant.institution_id).where(
            NetworkAccessGrant.user_id == user_id
        )
        return list(self._session.scalars(statement).all())
