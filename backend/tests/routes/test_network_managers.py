import uuid
from collections.abc import Callable
from dataclasses import dataclass

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy.orm import Session

from backend.app.models.client.institution import Institution
from backend.app.models.client.user import User
from backend.app.models.client.user_role import UserRole

SeedUser = Callable[..., User]
AuthHeaders = Callable[..., dict[str, str]]


@dataclass
class Network:
    home: Institution
    branch: Institution
    admin: dict[str, str]
    network_manager: User
    home_student: uuid.UUID
    branch_student: uuid.UUID


@pytest.fixture
def network(
    api: TestClient,
    institution: Institution,
    seed_institution: Callable[..., Institution],
    seed_user: SeedUser,
    seed_workshop: Callable[..., uuid.UUID],
    seed_student: Callable[..., uuid.UUID],
    auth_headers: AuthHeaders,
) -> Network:
    branch = seed_institution("סניף")
    seed_user("root", UserRole.SUPER_ADMIN)
    network_manager = seed_user("net", UserRole.MANAGER)
    seed_user("local", UserRole.MANAGER, institution_id=branch.id)
    home_student = seed_student(seed_workshop("בית"), "תלמיד בית")
    branch_workshop = seed_workshop("סניף", institution_id=branch.id)
    branch_student = seed_student(branch_workshop, "תלמיד סניף", institution_id=branch.id)
    return Network(
        home=institution,
        branch=branch,
        admin=auth_headers(api, "root"),
        network_manager=network_manager,
        home_student=home_student,
        branch_student=branch_student,
    )


def _set(
    api: TestClient, headers: dict[str, str], user_id: uuid.UUID, institution_ids: list[uuid.UUID]
) -> Response:
    return api.put(
        f"/network-managers/{user_id}",
        headers=headers,
        json={"institution_ids": [str(item) for item in institution_ids]},
    )


def _grant(api: TestClient, network: Network) -> None:
    response = _set(api, network.admin, network.network_manager.id, [network.branch.id])
    assert response.status_code == 200


def _switch(api: TestClient, headers: dict[str, str], institution_id: uuid.UUID) -> int:
    response = api.put(
        "/auth/active-institution", headers=headers, json={"institution_id": str(institution_id)}
    )
    return response.status_code


def _student_names(api: TestClient, headers: dict[str, str]) -> list[str]:
    response = api.get("/students", headers=headers)
    assert response.status_code == 200
    return [student["full_name"] for student in response.json()]


def test_super_admin_lists_managers_of_every_institution(api: TestClient, network: Network) -> None:
    _grant(api, network)

    response = api.get("/network-managers", headers=network.admin)

    assert response.status_code == 200
    granted = {item["email"]: item["institution_ids"] for item in response.json()}
    assert granted == {"net@example.com": [str(network.branch.id)], "local@example.com": []}


def test_a_manager_may_work_in_four_institutions(
    api: TestClient,
    network: Network,
    auth_headers: AuthHeaders,
    seed_institution: Callable[..., Institution],
) -> None:
    others = [network.branch, seed_institution("סניף ב"), seed_institution("סניף ג")]

    response = _set(api, network.admin, network.network_manager.id, [item.id for item in others])

    assert response.status_code == 200
    headers = auth_headers(api, "net")
    options = api.get("/auth/institutions", headers=headers).json()["institutions"]
    assert [item["name"] for item in options] == [
        network.home.name,
        "סניף",
        "סניף ב",
        "סניף ג",
    ]
    assert [_switch(api, headers, item.id) for item in others] == [200, 200, 200]


def test_choosing_the_home_institution_is_rejected(api: TestClient, network: Network) -> None:
    response = _set(api, network.admin, network.network_manager.id, [network.home.id])

    assert response.status_code == 409


def test_choosing_an_unknown_user_answers_not_found(api: TestClient, network: Network) -> None:
    response = _set(api, network.admin, uuid.uuid4(), [network.branch.id])

    assert response.status_code == 404
    assert response.json()["code"] == "network_manager_not_found"


def test_only_a_super_admin_manages_network_managers(
    api: TestClient, network: Network, auth_headers: AuthHeaders
) -> None:
    headers = auth_headers(api, "net")

    assert api.get("/network-managers", headers=headers).status_code == 403
    assert _set(api, headers, network.network_manager.id, [network.branch.id]).status_code == 403


def test_network_manager_lists_home_first_then_granted(
    api: TestClient, network: Network, auth_headers: AuthHeaders
) -> None:
    _grant(api, network)

    response = api.get("/auth/institutions", headers=auth_headers(api, "net"))

    assert response.status_code == 200
    body = response.json()
    assert body["active_institution_id"] == str(network.home.id)
    assert [(item["name"], item["is_home"]) for item in body["institutions"]] == [
        (network.home.name, True),
        (network.branch.name, False),
    ]


def test_switching_shows_only_the_chosen_institution(
    api: TestClient, network: Network, auth_headers: AuthHeaders
) -> None:
    _grant(api, network)
    headers = auth_headers(api, "net")

    assert _student_names(api, headers) == ["תלמיד בית"]
    assert _switch(api, headers, network.branch.id) == 200
    assert _student_names(api, headers) == ["תלמיד סניף"]
    assert _switch(api, headers, network.home.id) == 200
    assert _student_names(api, headers) == ["תלמיד בית"]


def test_switching_without_a_grant_answers_not_found(
    api: TestClient, network: Network, auth_headers: AuthHeaders
) -> None:
    headers = auth_headers(api, "net")

    assert _switch(api, headers, network.branch.id) == 404
    assert _student_names(api, headers) == ["תלמיד בית"]


def test_revoking_falls_back_to_the_home_institution(
    api: TestClient, network: Network, auth_headers: AuthHeaders
) -> None:
    _grant(api, network)
    headers = auth_headers(api, "net")
    _switch(api, headers, network.branch.id)

    response = _set(api, network.admin, network.network_manager.id, [])

    assert response.status_code == 200
    assert _student_names(api, headers) == ["תלמיד בית"]


def test_branch_users_list_shows_the_network_manager(
    api: TestClient, network: Network, auth_headers: AuthHeaders
) -> None:
    _grant(api, network)

    response = api.get("/users", headers=auth_headers(api, "local"))

    assert response.status_code == 200
    usernames = {user["username"] for user in response.json()}
    assert usernames == {"local", "net"}


def test_branch_manager_cannot_disable_the_network_manager(
    api: TestClient, network: Network, auth_headers: AuthHeaders
) -> None:
    _grant(api, network)

    response = api.post(
        f"/users/{network.network_manager.id}/disable", headers=auth_headers(api, "local")
    )

    assert response.status_code == 404


def test_a_demoted_network_manager_loses_the_branch(
    api: TestClient, network: Network, auth_headers: AuthHeaders, db_session: Session
) -> None:
    _grant(api, network)
    headers = auth_headers(api, "net")
    _switch(api, headers, network.branch.id)
    network.network_manager.role = UserRole.INSTRUCTOR
    db_session.commit()

    assert _switch(api, headers, network.branch.id) == 404
    assert "net" not in {
        user["username"] for user in api.get("/users", headers=auth_headers(api, "local")).json()
    }


def test_changing_the_password_keeps_the_active_institution(
    api: TestClient, network: Network, auth_headers: AuthHeaders
) -> None:
    _grant(api, network)
    headers = auth_headers(api, "net")
    _switch(api, headers, network.branch.id)

    response = api.post(
        "/auth/password/change",
        headers=headers,
        json={"current_password": "password123", "new_password": "another-password-456"},
    )

    assert response.status_code == 200
    renewed = {"Authorization": f"Bearer {response.json()['token']}"}
    assert _student_names(api, renewed) == ["תלמיד סניף"]
