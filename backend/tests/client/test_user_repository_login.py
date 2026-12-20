from collections.abc import Callable

from sqlalchemy.orm import Session

from backend.app.client.users.user_repository import UserRepository
from backend.app.models.client.institution import Institution
from backend.app.models.client.user_status import UserStatus
from backend.tests.support.link_tokens import seed_account


def test_login_accepts_username_or_email_in_any_case(db_session: Session) -> None:
    user = seed_account(db_session, UserStatus.ACTIVE, "Dana@Example.com", "dana")
    users = UserRepository(db_session)

    for identifier in ("dana", "Dana", "dana@example.com", "DANA@EXAMPLE.COM"):
        assert users.get_by_login(identifier) is user


def test_usernames_that_differ_only_by_case_need_an_exact_match(db_session: Session) -> None:
    lower = seed_account(db_session, UserStatus.ACTIVE, "a@example.com", "dana")
    upper = seed_account(db_session, UserStatus.ACTIVE, "b@example.com", "Dana")
    users = UserRepository(db_session)

    assert users.get_by_login("dana") is lower
    assert users.get_by_login("Dana") is upper
    assert users.get_by_login("DANA") is None


def test_email_shared_by_two_institutions_needs_the_username(
    db_session: Session, seed_institution: Callable[..., Institution]
) -> None:
    other = seed_institution("מוסד אחר")
    first = seed_account(db_session, UserStatus.ACTIVE, username="first")
    seed_account(db_session, UserStatus.ACTIVE, username="second", institution_id=other.id)
    users = UserRepository(db_session)

    assert users.get_by_login("m@example.com") is None
    assert users.get_by_login("first") is first


def test_username_cannot_take_over_someone_elses_email(db_session: Session) -> None:
    seed_account(db_session, UserStatus.ACTIVE, "owner@example.com", "owner")
    users = UserRepository(db_session)

    assert users.is_username_available("Owner@example.com", "other@example.com") is False
    assert users.is_username_available("OWNER", "other@example.com") is False
    assert users.is_username_available("other@example.com", "other@example.com") is True
