"""ADM-02: employee directory — search/filter and CSV export tests.

The perf test requires the 1,000-employee seed (scripts/seed_employees.py).
It is skipped automatically when the DB has fewer than 500 employees so the
normal test suite (which uses a clean test DB) stays fast.
"""
import time
from collections.abc import Awaitable, Callable

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.employee import Employee
from app.models.enums import Role


async def _login(client: AsyncClient, email: str, password: str) -> str:
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    return str(resp.json()["access_token"])


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# ── search / filter ──────────────────────────────────────────────────────────

async def test_search_by_name(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, pw = await make_employee(role=Role.HR_ADMIN)
    target, _ = await make_employee(name="Zelda Uniquename")
    token = await _login(client, hr.email, pw)

    resp = await client.get("/api/v1/admin/employees?search=Zelda+Uniquename", headers=_auth(token))
    assert resp.status_code == 200
    ids = [e["id"] for e in resp.json()["items"]]
    assert target.id in ids


async def test_search_by_email(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, pw = await make_employee(role=Role.HR_ADMIN)
    target, _ = await make_employee(email="unique_search_addr@example.com")
    token = await _login(client, hr.email, pw)

    resp = await client.get(
        "/api/v1/admin/employees?search=unique_search_addr", headers=_auth(token)
    )
    assert resp.status_code == 200
    ids = [e["id"] for e in resp.json()["items"]]
    assert target.id in ids


async def test_filter_by_status(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, pw = await make_employee(role=Role.HR_ADMIN)
    token = await _login(client, hr.email, pw)

    resp = await client.get(
        "/api/v1/admin/employees?status_filter=DEACTIVATED", headers=_auth(token)
    )
    assert resp.status_code == 200
    for emp in resp.json()["items"]:
        assert emp["status"] == "DEACTIVATED"


async def test_filter_by_designation(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, pw = await make_employee(role=Role.HR_ADMIN)
    await make_employee(designation="UniqueDesig2026")
    token = await _login(client, hr.email, pw)

    resp = await client.get(
        "/api/v1/admin/employees?designation=UniqueDesig2026", headers=_auth(token)
    )
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1
    for emp in resp.json()["items"]:
        assert emp["designation"] == "UniqueDesig2026"


async def test_pagination(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, pw = await make_employee(role=Role.HR_ADMIN)
    for _ in range(5):
        await make_employee()
    token = await _login(client, hr.email, pw)

    resp = await client.get("/api/v1/admin/employees?page=1&page_size=3", headers=_auth(token))
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["items"]) <= 3
    assert body["page"] == 1
    assert body["page_size"] == 3


# ── CSV export ────────────────────────────────────────────────────────────────

async def test_csv_export_requires_hr_admin(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, pw = await make_employee()
    token = await _login(client, emp.email, pw)
    resp = await client.get("/api/v1/admin/employees/export-csv", headers=_auth(token))
    assert resp.status_code == 403


async def test_csv_export_returns_csv(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, pw = await make_employee(role=Role.HR_ADMIN)
    await make_employee(name="CSV Export User")
    token = await _login(client, hr.email, pw)

    resp = await client.get("/api/v1/admin/employees/export-csv", headers=_auth(token))
    assert resp.status_code == 200
    assert "text/csv" in resp.headers["content-type"]
    assert "attachment" in resp.headers.get("content-disposition", "")
    lines = resp.text.strip().splitlines()
    assert lines[0] == "id,employee_code,name,email,department,designation,status,joining_date"
    assert len(lines) >= 2  # header + at least one row


async def test_csv_export_respects_search_filter(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, pw = await make_employee(role=Role.HR_ADMIN)
    await make_employee(name="FilteredCsvEmployee")
    await make_employee(name="ShouldNotAppear")
    token = await _login(client, hr.email, pw)

    resp = await client.get(
        "/api/v1/admin/employees/export-csv?search=FilteredCsvEmployee",
        headers=_auth(token),
    )
    assert resp.status_code == 200
    lines = resp.text.strip().splitlines()
    assert any("FilteredCsvEmployee" in line for line in lines[1:])
    assert not any("ShouldNotAppear" in line for line in lines[1:])


# ── performance (skipped on clean test DB) ────────────────────────────────────

@pytest.mark.asyncio
async def test_search_under_one_second_with_1k_employees(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    total = (await db_session.execute(select(func.count()).select_from(Employee))).scalar_one()
    if total < 500:
        pytest.skip("Seed the dev DB with scripts/seed_employees.py before running this test")

    hr, pw = await make_employee(role=Role.HR_ADMIN)
    token = await _login(client, hr.email, pw)

    start = time.perf_counter()
    resp = await client.get("/api/v1/admin/employees?search=Engineer", headers=_auth(token))
    elapsed = time.perf_counter() - start

    assert resp.status_code == 200
    assert elapsed < 1.0, f"Search took {elapsed:.2f}s — expected < 1s"
