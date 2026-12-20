from collections.abc import Callable, Iterator

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from starlette.types import Message, Receive, Scope, Send

from backend.app.client.database.provider import get_session
from backend.app.models.client.user import User
from backend.app.models.client.user_role import UserRole


class _RecordingApp:
    def __init__(self, app: FastAPI, events: list[str]) -> None:
        self._app = app
        self._events = events

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        async def recording_send(message: Message) -> None:
            if message["type"] == "http.response.start":
                self._events.append("response")
            await send(message)

        await self._app(scope, receive, recording_send)


def test_the_session_commits_before_the_response_is_sent(
    api: TestClient, db_session: Session, seed_user: Callable[..., User]
) -> None:
    seed_user("boss", UserRole.MANAGER)
    events: list[str] = []
    app = api.app
    assert isinstance(app, FastAPI)

    def recording_session() -> Iterator[Session]:
        yield db_session
        db_session.commit()
        events.append("commit")

    app.dependency_overrides[get_session] = recording_session
    client = TestClient(_RecordingApp(app, events))

    login = client.post("/auth/login", json={"username": "boss", "password": "password123"})
    headers = {"Authorization": f"Bearer {login.json()['token']}"}
    created = client.post("/workshops", headers=headers, json={"name": "נגרות", "color": "#3F8420"})

    assert created.status_code == 201
    assert events == ["commit", "response", "commit", "response"]
