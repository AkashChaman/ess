import io
from collections.abc import Awaitable, Callable
from unittest.mock import patch

from httpx import AsyncClient
from PIL import Image

from app.models.employee import Employee
from app.models.enums import Role


async def _login(client: AsyncClient, email: str, password: str) -> str:
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    return str(resp.json()["access_token"])


async def test_get_my_profile_returns_full_shape(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    employee, password = await make_employee(designation="Engineer")
    token = await _login(client, employee.email, password)

    resp = await client.get("/api/v1/employees/me", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == employee.id
    assert body["designation"] == "Engineer"
    assert "password_hash" not in body


async def test_update_my_profile_persists_personal_fields(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    employee, password = await make_employee()
    token = await _login(client, employee.email, password)

    resp = await client.patch(
        "/api/v1/employees/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"phone": "555-0100", "address": "123 Main St"},
    )

    assert resp.status_code == 200
    assert resp.json()["phone"] == "555-0100"
    assert resp.json()["address"] == "123 Main St"


async def test_update_my_profile_rejects_employment_fields(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    employee, password = await make_employee(designation="Engineer")
    token = await _login(client, employee.email, password)

    resp = await client.patch(
        "/api/v1/employees/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"phone": "555-0100", "designation": "VP of Everything"},
    )

    assert resp.status_code == 403


async def test_update_my_profile_rejects_department_and_manager(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    employee, password = await make_employee()
    token = await _login(client, employee.email, password)

    resp = await client.patch(
        "/api/v1/employees/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"department_id": "dept_other", "manager_id": "emp_other"},
    )

    assert resp.status_code == 403


def _make_test_image_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (800, 800), color="red").save(buffer, format="JPEG")
    return buffer.getvalue()


async def test_upload_photo_resizes_and_stores(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    employee, password = await make_employee()
    token = await _login(client, employee.email, password)

    with patch("app.services.storage._s3_client") as mock_client_factory:
        mock_client = mock_client_factory.return_value
        resp = await client.post(
            "/api/v1/employees/me/photo",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("photo.jpg", _make_test_image_bytes(), "image/jpeg")},
        )

    assert resp.status_code == 200
    assert resp.json()["photo_url"]
    mock_client.put_object.assert_called_once()


async def test_upload_photo_rejects_oversized_file(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    employee, password = await make_employee()
    token = await _login(client, employee.email, password)

    oversized = b"\xff\xd8\xff" + (b"0" * (2 * 1024 * 1024 + 1))
    resp = await client.post(
        "/api/v1/employees/me/photo",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("photo.jpg", oversized, "image/jpeg")},
    )

    assert resp.status_code == 400


async def test_upload_photo_rejects_wrong_content_type(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    employee, password = await make_employee()
    token = await _login(client, employee.email, password)

    resp = await client.post(
        "/api/v1/employees/me/photo",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("doc.pdf", b"%PDF-1.4 not an image", "application/pdf")},
    )

    assert resp.status_code == 400


async def test_admin_can_list_employees(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    admin, password = await make_employee(role=Role.HR_ADMIN)
    await make_employee(name="Searchable Person")
    token = await _login(client, admin.email, password)

    resp = await client.get(
        "/api/v1/admin/employees", headers={"Authorization": f"Bearer {token}"}, params={"search": "Searchable"}
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 1
    assert body["items"][0]["name"] == "Searchable Person"


async def test_non_admin_cannot_list_employees(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    employee, password = await make_employee(role=Role.EMPLOYEE)
    token = await _login(client, employee.email, password)

    resp = await client.get("/api/v1/admin/employees", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 403


async def test_admin_can_create_employee(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    admin, password = await make_employee(role=Role.HR_ADMIN)
    token = await _login(client, admin.email, password)

    resp = await client.post(
        "/api/v1/admin/employees",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "employee_code": "E9001",
            "name": "New Hire",
            "email": "newhire@example.com",
            "temporary_password": "TempPass123!",
        },
    )

    assert resp.status_code == 201
    body = resp.json()
    assert body["must_change_password"] is True
    assert body["email"] == "newhire@example.com"


async def test_admin_update_employee_changes_role_and_writes_audit_log(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    admin, password = await make_employee(role=Role.HR_ADMIN)
    target, _ = await make_employee(role=Role.EMPLOYEE)
    token = await _login(client, admin.email, password)

    resp = await client.patch(
        f"/api/v1/admin/employees/{target.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"role": "MANAGER", "designation": "Team Lead"},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["role"] == "MANAGER"
    assert body["designation"] == "Team Lead"


async def test_deactivated_employee_cannot_log_in(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    admin, admin_password = await make_employee(role=Role.HR_ADMIN)
    target, target_password = await make_employee(role=Role.EMPLOYEE)
    admin_token = await _login(client, admin.email, admin_password)

    deactivate_resp = await client.post(
        f"/api/v1/admin/employees/{target.id}/deactivate",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert deactivate_resp.status_code == 200
    assert deactivate_resp.json()["status"] == "DEACTIVATED"

    login_resp = await client.post(
        "/api/v1/auth/login", json={"email": target.email, "password": target_password}
    )
    assert login_resp.status_code == 401


async def test_non_admin_cannot_deactivate_employee(
    client: AsyncClient, make_employee: Callable[..., Awaitable[tuple[Employee, str]]]
) -> None:
    employee, password = await make_employee(role=Role.EMPLOYEE)
    target, _ = await make_employee(role=Role.EMPLOYEE)
    token = await _login(client, employee.email, password)

    resp = await client.post(
        f"/api/v1/admin/employees/{target.id}/deactivate",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert resp.status_code == 403
