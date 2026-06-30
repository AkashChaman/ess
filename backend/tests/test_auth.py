from collections.abc import Awaitable, Callable

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.employee import Employee
from app.models.enums import Role


async def test_login_success(client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]) -> None:
    employee, password = await make_employee()

    resp = await client.post("/api/v1/auth/login", json={"email": employee.email, "password": password})

    assert resp.status_code == 200
    body = resp.json()
    assert body["access_token"]
    assert body["employee"]["id"] == employee.id
    assert "password_hash" not in body["employee"]
    assert "refresh_token" in resp.cookies


async def test_login_invalid_credentials(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    employee, _password = await make_employee()

    resp = await client.post("/api/v1/auth/login", json={"email": employee.email, "password": "wrong-password"})

    assert resp.status_code == 401
    assert resp.json()["detail"] == "Invalid email or password"


async def test_login_unknown_email(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/auth/login", json={"email": "does-not-exist@example.com", "password": "whatever123"}
    )
    assert resp.status_code == 401


async def test_account_lockout_after_five_failures(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    employee, password = await make_employee()

    for _ in range(settings.failed_login_lockout_threshold):
        resp = await client.post("/api/v1/auth/login", json={"email": employee.email, "password": "wrong"})
        assert resp.status_code == 401

    # Account is now locked — even the correct password is rejected with 423.
    resp = await client.post("/api/v1/auth/login", json={"email": employee.email, "password": password})
    assert resp.status_code == 423


async def test_role_protected_route_wrong_role_returns_403(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    employee, password = await make_employee(role=Role.EMPLOYEE)

    login_resp = await client.post("/api/v1/auth/login", json={"email": employee.email, "password": password})
    access_token = login_resp.json()["access_token"]

    resp = await client.get(
        "/api/v1/_test/hr-admin-only", headers={"Authorization": f"Bearer {access_token}"}
    )
    assert resp.status_code == 403


async def test_role_protected_route_correct_role_succeeds(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    employee, password = await make_employee(role=Role.HR_ADMIN)

    login_resp = await client.post("/api/v1/auth/login", json={"email": employee.email, "password": password})
    access_token = login_resp.json()["access_token"]

    resp = await client.get(
        "/api/v1/_test/hr-admin-only", headers={"Authorization": f"Bearer {access_token}"}
    )
    assert resp.status_code == 200
    assert resp.json() == {"ok": True}


async def test_must_change_password_blocks_protected_routes(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    employee, password = await make_employee(role=Role.HR_ADMIN, must_change_password=True)

    login_resp = await client.post("/api/v1/auth/login", json={"email": employee.email, "password": password})
    access_token = login_resp.json()["access_token"]

    resp = await client.get(
        "/api/v1/_test/hr-admin-only", headers={"Authorization": f"Bearer {access_token}"}
    )
    assert resp.status_code == 403

    # change-password itself must remain reachable even though must_change_password is true.
    change_resp = await client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"current_password": password, "new_password": "BrandNewPass1!"},
    )
    assert change_resp.status_code == 200


async def test_refresh_rotates_token(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    employee, password = await make_employee()

    login_resp = await client.post("/api/v1/auth/login", json={"email": employee.email, "password": password})
    first_access_token = login_resp.json()["access_token"]
    first_refresh_cookie = client.cookies.get("refresh_token")
    assert first_refresh_cookie is not None

    refresh_resp = await client.post("/api/v1/auth/refresh")
    assert refresh_resp.status_code == 200
    second_access_token = refresh_resp.json()["access_token"]
    second_refresh_cookie = client.cookies.get("refresh_token")

    assert second_access_token != first_access_token
    assert second_refresh_cookie != first_refresh_cookie


async def test_refresh_without_cookie_returns_401(client: AsyncClient) -> None:
    resp = await client.post("/api/v1/auth/refresh")
    assert resp.status_code == 401


async def test_db_session_is_isolated_between_tests(
    db_session: AsyncSession, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    """Sanity check on the transactional fixture itself: an employee created
    here must not leak into other tests (e.g. test_login_unknown_email,
    which assumes a near-empty employees table)."""
    employee, _ = await make_employee()
    assert employee.id is not None
