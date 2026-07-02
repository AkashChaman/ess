"""Tests for GET /admin/dashboard and GET /admin/audit-log (Task 4.1)."""
from collections.abc import Awaitable, Callable
from unittest.mock import patch

from httpx import AsyncClient

from app.models.employee import Employee
from app.models.enums import Role


async def _login(client: AsyncClient, email: str, password: str) -> str:
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    return str(resp.json()["access_token"])


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# ── dashboard ─────────────────────────────────────────────────────────────────

async def test_dashboard_returns_kpis(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, pw = await make_employee(role=Role.HR_ADMIN)
    token = await _login(client, hr.email, pw)

    resp = await client.get("/api/v1/admin/dashboard", headers=_auth(token))
    assert resp.status_code == 200
    body = resp.json()
    for key in ("total_headcount", "active_count", "deactivated_count",
                "pending_leave_approvals", "pending_regularizations",
                "today_attendance_percentage"):
        assert key in body


async def test_dashboard_requires_hr_admin(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, pw = await make_employee()
    token = await _login(client, emp.email, pw)
    resp = await client.get("/api/v1/admin/dashboard", headers=_auth(token))
    assert resp.status_code == 403


async def test_dashboard_headcount_reflects_created_employees(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, pw = await make_employee(role=Role.HR_ADMIN)
    token = await _login(client, hr.email, pw)

    r1 = await client.get("/api/v1/admin/dashboard", headers=_auth(token))
    before = r1.json()["total_headcount"]

    await make_employee()
    await make_employee()

    r2 = await client.get("/api/v1/admin/dashboard", headers=_auth(token))
    assert r2.json()["total_headcount"] == before + 2


# ── audit log ─────────────────────────────────────────────────────────────────

async def test_audit_log_requires_hr_admin(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, pw = await make_employee()
    token = await _login(client, emp.email, pw)
    resp = await client.get("/api/v1/admin/audit-log", headers=_auth(token))
    assert resp.status_code == 403


async def test_audit_log_returns_paginated_shape(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, pw = await make_employee(role=Role.HR_ADMIN)
    token = await _login(client, hr.email, pw)

    resp = await client.get("/api/v1/admin/audit-log", headers=_auth(token))
    assert resp.status_code == 200
    body = resp.json()
    for key in ("items", "total", "page", "page_size"):
        assert key in body
    assert isinstance(body["items"], list)


async def test_audit_log_produced_on_employee_create(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, pw = await make_employee(role=Role.HR_ADMIN)
    token = await _login(client, hr.email, pw)

    # Create a new employee via the admin endpoint so an audit row is written.
    import random
    import string
    suffix = "".join(random.choices(string.ascii_lowercase, k=6))
    await client.post(
        "/api/v1/admin/employees",
        headers=_auth(token),
        json={
            "employee_code": f"EMP{suffix}",
            "name": "Audit Test Employee",
            "email": f"audit_{suffix}@example.com",
            "temporary_password": "Password1!",
            "role": "EMPLOYEE",
        },
    )

    resp = await client.get("/api/v1/admin/audit-log?entity=Employee", headers=_auth(token))
    assert resp.status_code == 200
    actions = [item["action"] for item in resp.json()["items"]]
    assert "employee.create" in actions


async def test_audit_log_produced_on_payslip_bulk_upload(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, pw = await make_employee(role=Role.HR_ADMIN)
    emp, _ = await make_employee()
    token = await _login(client, hr.email, pw)

    with patch("app.api.v1.admin.upload_payslip_pdf"), \
         patch("app.services.payslip.generate_payslip_pdf", return_value=b"%PDF"):
        await client.post(
            "/api/v1/admin/payslips/bulk-upload",
            headers=_auth(token),
            json={
                "pay_period": "2026-06",
                "rows": [{"employee_id": emp.id, "gross": 50000, "deductions": 5000, "net_pay": 45000}],
            },
        )

    resp = await client.get("/api/v1/admin/audit-log?entity=Payslip", headers=_auth(token))
    assert resp.status_code == 200
    actions = [item["action"] for item in resp.json()["items"]]
    assert "payslip.bulk_upload" in actions


async def test_audit_log_produced_on_org_wide_document_publish(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, pw = await make_employee(role=Role.HR_ADMIN)
    token = await _login(client, hr.email, pw)

    with patch("app.services.storage._s3_client"):
        await client.post(
            "/api/v1/documents",
            headers=_auth(token),
            files={"file": ("policy.pdf", b"%PDF-1.4", "application/pdf")},
            data={"type": "Policy"},
        )

    resp = await client.get("/api/v1/admin/audit-log?entity=Document", headers=_auth(token))
    assert resp.status_code == 200
    actions = [item["action"] for item in resp.json()["items"]]
    assert "document.org_wide_publish" in actions


async def test_audit_log_entity_filter(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, pw = await make_employee(role=Role.HR_ADMIN)
    token = await _login(client, hr.email, pw)

    resp = await client.get("/api/v1/admin/audit-log?entity=Payslip", headers=_auth(token))
    assert resp.status_code == 200
    for item in resp.json()["items"]:
        assert item["entity"] == "Payslip"


async def test_audit_log_date_filter(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, pw = await make_employee(role=Role.HR_ADMIN)
    token = await _login(client, hr.email, pw)

    resp = await client.get(
        "/api/v1/admin/audit-log?date_from=2020-01-01&date_to=2020-01-02",
        headers=_auth(token),
    )
    assert resp.status_code == 200
    assert resp.json()["total"] == 0


async def test_audit_log_pagination(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, pw = await make_employee(role=Role.HR_ADMIN)
    token = await _login(client, hr.email, pw)

    resp = await client.get("/api/v1/admin/audit-log?page=1&page_size=2", headers=_auth(token))
    assert resp.status_code == 200
    body = resp.json()
    assert body["page"] == 1
    assert body["page_size"] == 2
    assert len(body["items"]) <= 2
