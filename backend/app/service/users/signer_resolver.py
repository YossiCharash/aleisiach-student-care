import uuid
from collections.abc import Iterable

from backend.app.client.users.user_repository import UserRepository
from backend.app.errors.service.invalid_signer_error import InvalidSignerError
from backend.app.models.client.student import Student
from backend.app.models.client.user import User
from backend.app.models.client.user_status import UserStatus
from backend.app.schema.routes.staff_member_response import StaffMemberResponse


class SignerResolver:
    def __init__(self, user_repository: UserRepository) -> None:
        self._users = user_repository

    def candidates(self, student: Student) -> list[StaffMemberResponse]:
        return [
            StaffMemberResponse(id=user.id, full_name=user.full_name)
            for user in self._users.list_all()
            if self._is_active_member(user, student)
        ]

    def validate(
        self, student: Student, signer_ids: Iterable[uuid.UUID], current: Iterable[str]
    ) -> None:
        kept = {uuid.UUID(value) for value in current}
        for signer_id in signer_ids:
            user = self._users.get(signer_id)
            if user is None or not self._users.is_member(user, student.institution_id):
                raise InvalidSignerError()
            if signer_id not in kept and user.status != UserStatus.ACTIVE:
                raise InvalidSignerError()

    def members(
        self, signer_ids: Iterable[str], cache: dict[uuid.UUID, str | None]
    ) -> list[StaffMemberResponse]:
        return [
            StaffMemberResponse(id=signer_id, full_name=name)
            for signer_id in map(uuid.UUID, signer_ids)
            if (name := self._name(signer_id, cache)) is not None
        ]

    def _name(self, user_id: uuid.UUID, cache: dict[uuid.UUID, str | None]) -> str | None:
        if user_id not in cache:
            user = self._users.get(user_id)
            cache[user_id] = user.full_name if user is not None else None
        return cache[user_id]

    def _is_active_member(self, user: User, student: Student) -> bool:
        return user.status == UserStatus.ACTIVE and self._users.is_member(
            user, student.institution_id
        )
