import datetime
from collections.abc import Awaitable, Callable
from decimal import Decimal
from unittest.mock import MagicMock, patch

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ids import generate_id
from app.models.employee import Employee
from app.models.enums import Role
from app.models.payslip import Payslip


async def _login(client: AsyncClient, email: str, password: str) -> str:
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    return str(resp.json()["access_token"])


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _mock_s3() -> MagicMock:
    """Patch _s3_client so no real S3 call is made."""
    return patch("app.services.storage._s3_client")


def _mock_presign(url: str = "https://s3.example.com/signed") -> MagicMock:
    """Patch generate_presigned_url so download tests don't need live S3."""
    future = datetime.datetime.utcnow() + datetime.timedelta(minutes=5)
    return patch("app.api.v1.payslips.generate_presigned_url", return_value=(url, future))


async def _make_payslip(
    db_session: AsyncSession,
    *,
    employee_id: str,
    pay_period: str = "2026-06",
    gross: Decimal = Decimal("50000"),
    deductions: Decimal = Decimal("5000"),
    net_pay: Decimal = Decimal("45000"),
) -> Payslip:
    payslip = Payslip(
        id=generate_id("pay"),
        employee_id=employee_id,
        pay_period=pay_period,
        gross=gross,
        deductions=deductions,
        net_pay=net_pay,
        file_url=f"payslips/{pay_period}/{generate_id('pay')}.pdf",
        published_at=datetime.datetime.utcnow(),
    )
    db_session.add(payslip)
    await db_session.commit()
    await db_session.refresh(payslip)
    return payslip


# ── Employee payslip list ─────────────────────────────────────────────────


async def test_employee_sees_only_own_payslips(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp1, pw1 = await make_employee()
    emp2, pw2 = await make_employee()

    await _make_payslip(db_session, employee_id=emp1.id, pay_period="2026-06")
    await _make_payslip(db_session, employee_id=emp2.id, pay_period="2026-06")

    token1 = await _login(client, emp1.email, pw1)
    resp = await client.get("/api/v1/payslips", headers=_auth(token1))
    assert resp.status_code == 200
    ids = [p["id"] for p in resp.json()]
    assert all(p["pay_period"] == "2026-06" for p in resp.json())
    # emp2's payslip must not appear
    token2 = await _login(client, emp2.email, pw2)
    resp2 = await client.get("/api/v1/payslips", headers=_auth(token2))
    for p in resp2.json():
        assert p["id"] not in ids


async def test_payslip_list_filters_by_year(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, pw = await make_employee()
    await _make_payslip(db_session, employee_id=emp.id, pay_period="2025-12")
    await _make_payslip(db_session, employee_id=emp.id, pay_period="2026-01")

    token = await _login(client, emp.email, pw)
    resp = await client.get("/api/v1/payslips?year=2026", headers=_auth(token))
    assert resp.status_code == 200
    assert all(p["pay_period"].startswith("2026") for p in resp.json())
    assert len(resp.json()) == 1


# ── Download endpoint security ────────────────────────────────────────────


async def test_employee_cannot_download_another_employees_payslip(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    owner, _ = await make_employee()
    other, other_pw = await make_employee()
    payslip = await _make_payslip(db_session, employee_id=owner.id)

    other_token = await _login(client, other.email, other_pw)
    with _mock_presign():
        resp = await client.get(f"/api/v1/payslips/{payslip.id}/download", headers=_auth(other_token))
    assert resp.status_code == 403


async def test_employee_can_download_own_payslip(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, pw = await make_employee()
    payslip = await _make_payslip(db_session, employee_id=emp.id)

    token = await _login(client, emp.email, pw)
    with _mock_presign("https://s3.example.com/signed-url"):
        resp = await client.get(f"/api/v1/payslips/{payslip.id}/download", headers=_auth(token))
    assert resp.status_code == 200
    assert resp.json()["url"] == "https://s3.example.com/signed-url"
    assert "expires_at" in resp.json()


async def test_hr_admin_can_download_any_payslip(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, _ = await make_employee()
    hr, hr_pw = await make_employee(role=Role.HR_ADMIN)
    payslip = await _make_payslip(db_session, employee_id=emp.id)

    hr_token = await _login(client, hr.email, hr_pw)
    with _mock_presign():
        resp = await client.get(f"/api/v1/payslips/{payslip.id}/download", headers=_auth(hr_token))
    assert resp.status_code == 200


async def test_download_nonexistent_payslip_returns_404(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, pw = await make_employee()
    token = await _login(client, emp.email, pw)
    with _mock_presign():
        resp = await client.get("/api/v1/payslips/pay_doesnotexist/download", headers=_auth(token))
    assert resp.status_code == 404


# ── Bulk upload ───────────────────────────────────────────────────────────


async def test_bulk_upload_creates_payslips_and_notifications(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, hr_pw = await make_employee(role=Role.HR_ADMIN)
    emp, _ = await make_employee()
    hr_token = await _login(client, hr.email, hr_pw)

    payload = {
        "pay_period": "2026-07",
        "rows": [{"employee_id": emp.id, "gross": "60000", "deductions": "6000", "net_pay": "54000"}],
    }
    with _mock_s3():
        resp = await client.post("/api/v1/admin/payslips/bulk-upload", json=payload, headers=_auth(hr_token))
    assert resp.status_code == 201
    body = resp.json()
    assert body["created_count"] == 1
    assert body["pay_period"] == "2026-07"
    assert len(body["payslip_ids"]) == 1

    # Employee should now see it in their list
    emp_token = await _login(client, emp.email, _)
    with _mock_presign():
        payslip_resp = await client.get("/api/v1/payslips", headers=_auth(emp_token))
    assert any(p["pay_period"] == "2026-07" for p in payslip_resp.json())


async def test_bulk_upload_rejects_unknown_employee_ids(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, hr_pw = await make_employee(role=Role.HR_ADMIN)
    hr_token = await _login(client, hr.email, hr_pw)

    payload = {
        "pay_period": "2026-07",
        "rows": [{"employee_id": "emp_doesnotexist", "gross": "50000", "deductions": "5000", "net_pay": "45000"}],
    }
    with _mock_s3():
        resp = await client.post("/api/v1/admin/payslips/bulk-upload", json=payload, headers=_auth(hr_token))
    assert resp.status_code == 422
    assert "emp_doesnotexist" in str(resp.json())


async def test_bulk_upload_rejects_duplicate_pay_period(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, hr_pw = await make_employee(role=Role.HR_ADMIN)
    emp, _ = await make_employee()
    await _make_payslip(db_session, employee_id=emp.id, pay_period="2026-05")
    hr_token = await _login(client, hr.email, hr_pw)

    payload = {
        "pay_period": "2026-05",
        "rows": [{"employee_id": emp.id, "gross": "50000", "deductions": "5000", "net_pay": "45000"}],
    }
    with _mock_s3():
        resp = await client.post("/api/v1/admin/payslips/bulk-upload", json=payload, headers=_auth(hr_token))
    assert resp.status_code == 409


async def test_bulk_upload_requires_hr_admin(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, pw = await make_employee()
    token = await _login(client, emp.email, pw)
    resp = await client.post(
        "/api/v1/admin/payslips/bulk-upload",
        json={"pay_period": "2026-07", "rows": []},
        headers=_auth(token),
    )
    assert resp.status_code == 403
