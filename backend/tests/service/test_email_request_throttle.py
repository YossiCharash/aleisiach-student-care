from datetime import UTC, datetime, timedelta

from backend.app.configuration.auth.auth_settings import AuthSettings
from backend.app.models.client.user import User
from backend.app.service.auth.email_request_throttle import EmailRequestThrottle
from backend.tests.support.fake_clock import FakeClock


def test_allows_one_request_per_interval() -> None:
    clock = FakeClock(datetime(2026, 12, 20, tzinfo=UTC))
    settings = AuthSettings()
    throttle = EmailRequestThrottle(settings, clock)
    user = User()

    assert throttle.try_acquire(user) is True
    assert throttle.try_acquire(user) is False

    clock.moment += timedelta(minutes=settings.reset_request_interval_minutes)
    assert throttle.try_acquire(user) is True
