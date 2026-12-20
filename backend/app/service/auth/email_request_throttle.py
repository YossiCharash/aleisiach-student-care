from datetime import UTC, timedelta

from backend.app.configuration.auth.auth_settings import AuthSettings
from backend.app.models.client.user import User
from backend.app.utils.service.clock import Clock


class EmailRequestThrottle:
    def __init__(self, auth_settings: AuthSettings, clock: Clock) -> None:
        self._interval = timedelta(minutes=auth_settings.reset_request_interval_minutes)
        self._clock = clock

    def try_acquire(self, user: User) -> bool:
        now = self._clock.now()
        last = user.last_reset_request_at
        if last is not None:
            if last.tzinfo is None:
                last = last.replace(tzinfo=UTC)
            if now - last < self._interval:
                return False
        user.last_reset_request_at = now
        return True
