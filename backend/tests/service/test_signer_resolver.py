import uuid

import pytest
from sqlalchemy.orm import Session

from backend.app.client.students.student_repository import StudentRepository
from backend.app.client.users.user_repository import UserRepository
from backend.app.errors.service.invalid_signer_error import InvalidSignerError
from backend.app.models.client.student import Student
from backend.app.models.client.user import User
from backend.app.models.client.user_role import UserRole
from backend.app.models.client.user_status import UserStatus
from backend.app.service.users.signer_resolver import SignerResolver
from backend.tests.support.seeding import seed_actor, seed_student


def _setup(session: Session) -> tuple[SignerResolver, Student, uuid.UUID]:
    student = StudentRepository(session).get(seed_student(session))
    assert student is not None
    return SignerResolver(UserRepository(session)), student, seed_actor(session)


def _change(
    session: Session,
    user_id: uuid.UUID,
    role: UserRole = UserRole.MANAGER,
    status: UserStatus = UserStatus.ACTIVE,
) -> None:
    user = session.get(User, user_id)
    assert user is not None
    user.role = role
    user.status = status
    session.flush()


def test_candidates_are_only_active_managers(db_session: Session) -> None:
    resolver, student, manager = _setup(db_session)
    instructor = seed_actor(db_session, "instructor")
    _change(db_session, instructor, role=UserRole.INSTRUCTOR)
    disabled = seed_actor(db_session, "gone")
    _change(db_session, disabled, status=UserStatus.DISABLED)
    invited = seed_actor(db_session, "invited")
    _change(db_session, invited, status=UserStatus.INVITED)

    ids = [member.id for member in resolver.candidates(student)]

    assert ids == [manager]


def test_validate_accepts_none_and_active_managers(db_session: Session) -> None:
    resolver, student, manager = _setup(db_session)

    resolver.validate(student, None, None)
    resolver.validate(student, manager, None)


def test_validate_rejects_unknown_and_non_manager_users(db_session: Session) -> None:
    resolver, student, _ = _setup(db_session)
    instructor = seed_actor(db_session, "instructor")
    _change(db_session, instructor, role=UserRole.INSTRUCTOR)

    with pytest.raises(InvalidSignerError):
        resolver.validate(student, instructor, None)
    with pytest.raises(InvalidSignerError):
        resolver.validate(student, uuid.uuid4(), None)


def test_validate_keeps_a_signer_who_is_no_longer_eligible(db_session: Session) -> None:
    resolver, student, manager = _setup(db_session)
    _change(db_session, manager, status=UserStatus.DISABLED)

    resolver.validate(student, manager, manager)
    with pytest.raises(InvalidSignerError):
        resolver.validate(student, manager, None)
