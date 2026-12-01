import uuid

from backend.app.client.users.user_repository import UserRepository
from backend.app.errors.service.invalid_signer_error import InvalidSignerError
from backend.app.models.client.student import Student
from backend.app.models.client.user import User
from backend.app.models.client.user_role import UserRole
from backend.app.models.client.user_status import UserStatus
from backend.app.schema.routes.staff_member_response import StaffMemberResponse


class SignerResolver:
    def __init__(self, user_repository: UserRepository) -> None:
        self._users = user_repository

    def candidates(self, student: Student) -> list[StaffMemberResponse]:
        return [
            StaffMemberResponse(id=user.id, full_name=user.full_name)
            for user in self._users.list_all()
            if self._is_active_manager(user, student)
        ]

    def validate(
        self, student: Student, signer_id: uuid.UUID | None, current: uuid.UUID | None
    ) -> None:
        if signer_id is None or signer_id == current:
            return
        user = self._users.get(signer_id)
        if user is None or not self._is_active_manager(user, student):
            raise InvalidSignerError()

    def _is_active_manager(self, user: User, student: Student) -> bool:
        return (
            user.institution_id == student.institution_id
            and user.role == UserRole.MANAGER
            and user.status == UserStatus.ACTIVE
        )
