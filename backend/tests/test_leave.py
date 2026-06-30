import datetime
from collections.abc import Awaitable, Callable

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ids import generate_id
from app.models.employee import Employee
from app.models.enums import Role
from app.models.holiday import Holiday
from app.models.leave import LeaveType


async def _login(client: AsyncClient, email: str, password: str) -> str:
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    return str(resp.json()["access_token"])


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _next_monday(after: datetime.date) -> datetime.date:
    days_ahead = (7 - after.weekday()) % 7 or 7
    return after + datetime.timedelta(days=days_ahead)


async def _make_leave_type(db_session: AsyncSession, *, annual_quota: int = 12) -> LeaveType:
    leave_type = LeaveType(
        id=generate_id("leavetype"),
        name=f"Casual-{generate_id('')[:8]}",
        annual_quota=annual_quota,
        carry_forward_allowed=False,
    )
    db_session.add(leave_type)
    await db_session.commit()
    await db_session.refresh(leave_type)
    return leave_type


@pytest.fixture
def future_monday_tuesday() -> tuple[datetime.date, datetime.date]:
    """A Mon-Tue pair far enough in the future to never collide with `today`
    and to make weekend exclusion irrelevant to the 2-day count itself."""
    monday = _next_monday(datetime.date.today() + datetime.timedelta(days=14))
    return monday, monday + datetime.timedelta(days=1)


async def test_get_balance_lazily_creates_row_at_annual_quota(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    leave_type = await _make_leave_type(db_session, annual_quota=15)
    employee, password = await make_employee()
    token = await _login(client, employee.email, password)

    resp = await client.get("/api/v1/leave/balance", headers=_auth(token))

    assert resp.status_code == 200
    entry = next(b for b in resp.json() if b["leave_type"]["id"] == leave_type.id)
    assert entry["allocated"] == 15
    assert entry["used"] == 0
    assert entry["remaining"] == 15


async def test_apply_for_leave_excludes_weekend_from_day_count(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    leave_type = await _make_leave_type(db_session)
    employee, password = await make_employee()
    token = await _login(client, employee.email, password)

    monday = _next_monday(datetime.date.today() + datetime.timedelta(days=14))
    friday = monday + datetime.timedelta(days=4)
    following_monday = monday + datetime.timedelta(days=7)

    resp = await client.post(
        "/api/v1/leave/requests",
        json={
            "leave_type_id": leave_type.id,
            "start_date": friday.isoformat(),
            "end_date": following_monday.isoformat(),
            "reason": "Long weekend",
        },
        headers=_auth(token),
    )

    assert resp.status_code == 201
    # Fri, Mon = 2 working days; Sat/Sun excluded.
    assert resp.json()["days_count"] == 2


async def test_apply_for_leave_excludes_configured_holiday(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
    future_monday_tuesday: tuple[datetime.date, datetime.date],
) -> None:
    leave_type = await _make_leave_type(db_session)
    monday, tuesday = future_monday_tuesday
    db_session.add(Holiday(id=generate_id("holiday"), date=tuesday, name="Test Holiday"))
    await db_session.commit()

    employee, password = await make_employee()
    token = await _login(client, employee.email, password)

    resp = await client.post(
        "/api/v1/leave/requests",
        json={
            "leave_type_id": leave_type.id,
            "start_date": monday.isoformat(),
            "end_date": tuesday.isoformat(),
            "reason": "Trip",
        },
        headers=_auth(token),
    )

    assert resp.status_code == 201
    assert resp.json()["days_count"] == 1


async def test_overlapping_leave_request_is_rejected(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
    future_monday_tuesday: tuple[datetime.date, datetime.date],
) -> None:
    leave_type = await _make_leave_type(db_session)
    monday, tuesday = future_monday_tuesday
    employee, password = await make_employee()
    token = await _login(client, employee.email, password)

    first = await client.post(
        "/api/v1/leave/requests",
        json={
            "leave_type_id": leave_type.id,
            "start_date": monday.isoformat(),
            "end_date": tuesday.isoformat(),
            "reason": "First",
        },
        headers=_auth(token),
    )
    assert first.status_code == 201

    second = await client.post(
        "/api/v1/leave/requests",
        json={
            "leave_type_id": leave_type.id,
            "start_date": tuesday.isoformat(),
            "end_date": (tuesday + datetime.timedelta(days=1)).isoformat(),
            "reason": "Overlaps",
        },
        headers=_auth(token),
    )
    assert second.status_code == 409


async def test_leave_request_exceeding_balance_is_rejected(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
    future_monday_tuesday: tuple[datetime.date, datetime.date],
) -> None:
    leave_type = await _make_leave_type(db_session, annual_quota=1)
    monday, tuesday = future_monday_tuesday
    employee, password = await make_employee()
    token = await _login(client, employee.email, password)

    resp = await client.post(
        "/api/v1/leave/requests",
        json={
            "leave_type_id": leave_type.id,
            "start_date": monday.isoformat(),
            "end_date": tuesday.isoformat(),
            "reason": "Too long",
        },
        headers=_auth(token),
    )

    assert resp.status_code == 422


async def test_cancel_approved_future_request_restores_balance(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
    future_monday_tuesday: tuple[datetime.date, datetime.date],
) -> None:
    leave_type = await _make_leave_type(db_session, annual_quota=10)
    monday, tuesday = future_monday_tuesday
    manager, manager_password = await make_employee(role=Role.MANAGER)
    employee, password = await make_employee(manager_id=manager.id)
    employee_token = await _login(client, employee.email, password)
    manager_token = await _login(client, manager.email, manager_password)

    create_resp = await client.post(
        "/api/v1/leave/requests",
        json={
            "leave_type_id": leave_type.id,
            "start_date": monday.isoformat(),
            "end_date": tuesday.isoformat(),
            "reason": "Trip",
        },
        headers=_auth(employee_token),
    )
    request_id = create_resp.json()["id"]

    decision_resp = await client.patch(
        f"/api/v1/leave/requests/{request_id}/decision",
        json={"decision": "APPROVED"},
        headers=_auth(manager_token),
    )
    assert decision_resp.status_code == 200

    balance_after_approval = await client.get("/api/v1/leave/balance", headers=_auth(employee_token))
    entry = next(b for b in balance_after_approval.json() if b["leave_type"]["id"] == leave_type.id)
    assert entry["used"] == 2

    cancel_resp = await client.delete(f"/api/v1/leave/requests/{request_id}", headers=_auth(employee_token))
    assert cancel_resp.status_code == 204

    balance_after_cancel = await client.get("/api/v1/leave/balance", headers=_auth(employee_token))
    entry = next(b for b in balance_after_cancel.json() if b["leave_type"]["id"] == leave_type.id)
    assert entry["used"] == 0


async def test_only_assigned_manager_or_hr_admin_can_decide(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
    future_monday_tuesday: tuple[datetime.date, datetime.date],
) -> None:
    leave_type = await _make_leave_type(db_session)
    monday, tuesday = future_monday_tuesday
    real_manager, _ = await make_employee(role=Role.MANAGER)
    other_manager, other_password = await make_employee(role=Role.MANAGER)
    employee, password = await make_employee(manager_id=real_manager.id)
    employee_token = await _login(client, employee.email, password)
    other_manager_token = await _login(client, other_manager.email, other_password)

    create_resp = await client.post(
        "/api/v1/leave/requests",
        json={
            "leave_type_id": leave_type.id,
            "start_date": monday.isoformat(),
            "end_date": tuesday.isoformat(),
            "reason": "Trip",
        },
        headers=_auth(employee_token),
    )
    request_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/leave/requests/{request_id}/decision",
        json={"decision": "APPROVED"},
        headers=_auth(other_manager_token),
    )
    assert resp.status_code == 403


async def test_hr_admin_can_decide_any_request(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
    future_monday_tuesday: tuple[datetime.date, datetime.date],
) -> None:
    leave_type = await _make_leave_type(db_session)
    monday, tuesday = future_monday_tuesday
    manager, _ = await make_employee(role=Role.MANAGER)
    hr_admin, hr_password = await make_employee(role=Role.HR_ADMIN)
    employee, password = await make_employee(manager_id=manager.id)
    employee_token = await _login(client, employee.email, password)
    hr_token = await _login(client, hr_admin.email, hr_password)

    create_resp = await client.post(
        "/api/v1/leave/requests",
        json={
            "leave_type_id": leave_type.id,
            "start_date": monday.isoformat(),
            "end_date": tuesday.isoformat(),
            "reason": "Trip",
        },
        headers=_auth(employee_token),
    )
    request_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/leave/requests/{request_id}/decision",
        json={"decision": "REJECTED", "comment": "Not enough coverage"},
        headers=_auth(hr_token),
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "REJECTED"
    assert resp.json()["approver"]["id"] == hr_admin.id


async def test_manager_approvals_queue_scoped_to_direct_reports(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
    future_monday_tuesday: tuple[datetime.date, datetime.date],
) -> None:
    leave_type = await _make_leave_type(db_session)
    monday, tuesday = future_monday_tuesday
    manager_a, manager_a_password = await make_employee(role=Role.MANAGER)
    manager_b, _ = await make_employee(role=Role.MANAGER)
    report_of_a, password_a = await make_employee(manager_id=manager_a.id)
    report_of_b, password_b = await make_employee(manager_id=manager_b.id)

    token_a = await _login(client, report_of_a.email, password_a)
    token_b = await _login(client, report_of_b.email, password_b)
    await client.post(
        "/api/v1/leave/requests",
        json={
            "leave_type_id": leave_type.id,
            "start_date": monday.isoformat(),
            "end_date": tuesday.isoformat(),
            "reason": "A's request",
        },
        headers=_auth(token_a),
    )
    await client.post(
        "/api/v1/leave/requests",
        json={
            "leave_type_id": leave_type.id,
            "start_date": monday.isoformat(),
            "end_date": tuesday.isoformat(),
            "reason": "B's request",
        },
        headers=_auth(token_b),
    )

    manager_a_token = await _login(client, manager_a.email, manager_a_password)
    resp = await client.get("/api/v1/leave/approvals", headers=_auth(manager_a_token))

    assert resp.status_code == 200
    employee_ids = {item["employee"]["id"] for item in resp.json()["items"]}
    assert employee_ids == {report_of_a.id}


async def test_calendar_hides_reason_for_non_owner_non_manager(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
    future_monday_tuesday: tuple[datetime.date, datetime.date],
) -> None:
    leave_type = await _make_leave_type(db_session)
    monday, tuesday = future_monday_tuesday
    manager, manager_password = await make_employee(role=Role.MANAGER)
    employee, password = await make_employee(manager_id=manager.id)
    bystander, bystander_password = await make_employee()

    employee_token = await _login(client, employee.email, password)
    manager_token = await _login(client, manager.email, manager_password)
    bystander_token = await _login(client, bystander.email, bystander_password)

    create_resp = await client.post(
        "/api/v1/leave/requests",
        json={
            "leave_type_id": leave_type.id,
            "start_date": monday.isoformat(),
            "end_date": tuesday.isoformat(),
            "reason": "Private medical reason",
        },
        headers=_auth(employee_token),
    )
    request_id = create_resp.json()["id"]
    await client.patch(
        f"/api/v1/leave/requests/{request_id}/decision",
        json={"decision": "APPROVED"},
        headers=_auth(manager_token),
    )

    params = {"from": monday.isoformat(), "to": tuesday.isoformat()}
    bystander_resp = await client.get("/api/v1/leave/calendar", params=params, headers=_auth(bystander_token))
    owner_resp = await client.get("/api/v1/leave/calendar", params=params, headers=_auth(employee_token))

    bystander_entry = next(e for e in bystander_resp.json() if e["employee"]["id"] == employee.id)
    owner_entry = next(e for e in owner_resp.json() if e["employee"]["id"] == employee.id)
    assert "reason" not in bystander_entry
    assert owner_entry["reason"] == "Private medical reason"
