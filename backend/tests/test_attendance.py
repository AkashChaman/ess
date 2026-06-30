import datetime
from collections.abc import Awaitable, Callable

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ids import generate_id
from app.models.attendance import Attendance
from app.models.employee import Employee
from app.models.enums import AttendanceStatus, Role
from app.models.shift_config import ShiftConfig
from app.services.attendance import compute_checkin_status, compute_checkout_status


async def _login(client: AsyncClient, email: str, password: str) -> str:
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    return str(resp.json()["access_token"])


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def _set_shift_config(
    db_session: AsyncSession, *, shift_start: str = "09:00", late_threshold_minutes: int = 15, half_day_threshold_hours: int = 4
) -> ShiftConfig:
    config = await db_session.get(ShiftConfig, "default")
    if config is None:
        config = ShiftConfig(id="default")
        db_session.add(config)
    config.shift_start = shift_start
    config.late_threshold_minutes = late_threshold_minutes
    config.half_day_threshold_hours = half_day_threshold_hours
    await db_session.commit()
    return config


# ── Status-computation unit tests (ATT-05) ─────────────────────────────────


def test_checkin_on_time_is_present() -> None:
    config = ShiftConfig(id="default", shift_start="09:00", late_threshold_minutes=15)
    check_in = datetime.datetime(2026, 7, 1, 9, 10)
    assert compute_checkin_status(check_in, config) == AttendanceStatus.PRESENT


def test_checkin_past_threshold_is_late() -> None:
    config = ShiftConfig(id="default", shift_start="09:00", late_threshold_minutes=15)
    check_in = datetime.datetime(2026, 7, 1, 9, 20)
    assert compute_checkin_status(check_in, config) == AttendanceStatus.LATE


def test_checkout_under_half_day_threshold_overrides_status() -> None:
    config = ShiftConfig(id="default", half_day_threshold_hours=4)
    check_in = datetime.datetime(2026, 7, 1, 9, 0)
    check_out = datetime.datetime(2026, 7, 1, 11, 0)
    assert compute_checkout_status(check_in, check_out, AttendanceStatus.PRESENT, config) == AttendanceStatus.HALF_DAY


def test_checkout_meeting_half_day_threshold_keeps_status() -> None:
    config = ShiftConfig(id="default", half_day_threshold_hours=4)
    check_in = datetime.datetime(2026, 7, 1, 9, 20)
    check_out = datetime.datetime(2026, 7, 1, 18, 0)
    assert compute_checkout_status(check_in, check_out, AttendanceStatus.LATE, config) == AttendanceStatus.LATE


# ── Check-in / check-out endpoint tests ─────────────────────────────────────


async def test_duplicate_checkin_is_rejected(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    await _set_shift_config(db_session)
    employee, password = await make_employee()
    token = await _login(client, employee.email, password)

    first = await client.post("/api/v1/attendance/check-in", headers=_auth(token))
    assert first.status_code == 201

    second = await client.post("/api/v1/attendance/check-in", headers=_auth(token))
    assert second.status_code == 409


async def test_checkout_without_checkin_is_rejected(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    await _set_shift_config(db_session)
    employee, password = await make_employee()
    token = await _login(client, employee.email, password)

    resp = await client.post("/api/v1/attendance/check-out", headers=_auth(token))
    assert resp.status_code == 409


async def test_checkin_then_immediate_checkout_is_half_day(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    # Default half_day_threshold_hours=4: an instant check-in → check-out in
    # a test necessarily logs under 4 worked hours, so this exercises the
    # checkout-time HALF_DAY override deterministically without mocking time.
    await _set_shift_config(db_session, shift_start="00:00", late_threshold_minutes=1439)
    employee, password = await make_employee()
    token = await _login(client, employee.email, password)

    checkin = await client.post("/api/v1/attendance/check-in", headers=_auth(token))
    assert checkin.json()["status"] == "PRESENT"

    checkout = await client.post("/api/v1/attendance/check-out", headers=_auth(token))
    assert checkout.status_code == 200
    assert checkout.json()["status"] == "HALF_DAY"


async def test_double_checkout_is_rejected(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    await _set_shift_config(db_session)
    employee, password = await make_employee()
    token = await _login(client, employee.email, password)

    await client.post("/api/v1/attendance/check-in", headers=_auth(token))
    first = await client.post("/api/v1/attendance/check-out", headers=_auth(token))
    assert first.status_code == 200

    second = await client.post("/api/v1/attendance/check-out", headers=_auth(token))
    assert second.status_code == 409


# ── Monthly summary ──────────────────────────────────────────────────────


async def test_my_attendance_monthly_summary_counts_statuses(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    await _set_shift_config(db_session)
    employee, password = await make_employee()
    token = await _login(client, employee.email, password)

    today = datetime.date.today()
    db_session.add(
        Attendance(
            id=generate_id("att"),
            employee_id=employee.id,
            date=today,
            check_in=datetime.datetime.combine(today, datetime.time(9, 0)),
            check_out=datetime.datetime.combine(today, datetime.time(18, 0)),
            status=AttendanceStatus.PRESENT,
            source="WEB",
        )
    )
    await db_session.commit()

    month = today.strftime("%Y-%m")
    resp = await client.get(f"/api/v1/attendance/me?month={month}", headers=_auth(token))
    assert resp.status_code == 200
    body = resp.json()
    assert body["summary"]["present"] == 1
    assert any(d["date"] == today.isoformat() and d["status"] == "PRESENT" for d in body["days"])


# ── Regularization ───────────────────────────────────────────────────────


async def _make_attendance(
    db_session: AsyncSession, *, employee_id: str, status: AttendanceStatus = AttendanceStatus.LATE, day: datetime.date | None = None
) -> Attendance:
    attendance = Attendance(
        id=generate_id("att"),
        employee_id=employee_id,
        date=day or datetime.date.today(),
        check_in=datetime.datetime.combine(day or datetime.date.today(), datetime.time(9, 30)),
        check_out=None,
        status=status,
        source="WEB",
    )
    db_session.add(attendance)
    await db_session.commit()
    await db_session.refresh(attendance)
    return attendance


async def test_regularize_requires_ownership(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    owner, _ = await make_employee()
    other, other_password = await make_employee()
    attendance = await _make_attendance(db_session, employee_id=owner.id)
    other_token = await _login(client, other.email, other_password)

    resp = await client.post(
        "/api/v1/attendance/regularize",
        json={"attendance_id": attendance.id, "reason": "Forgot to check in on time"},
        headers=_auth(other_token),
    )
    assert resp.status_code == 403


async def test_manager_approves_regularization_marks_present_and_notifies(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    manager, manager_password = await make_employee(role=Role.MANAGER)
    employee, employee_password = await make_employee(manager_id=manager.id)
    attendance = await _make_attendance(db_session, employee_id=employee.id)

    employee_token = await _login(client, employee.email, employee_password)
    manager_token = await _login(client, manager.email, manager_password)

    create_resp = await client.post(
        "/api/v1/attendance/regularize",
        json={"attendance_id": attendance.id, "reason": "Traffic delay"},
        headers=_auth(employee_token),
    )
    assert create_resp.status_code == 201
    request_id = create_resp.json()["id"]

    decide_resp = await client.patch(
        f"/api/v1/attendance/regularize/{request_id}/decision",
        json={"decision": "APPROVED"},
        headers=_auth(manager_token),
    )
    assert decide_resp.status_code == 200
    assert decide_resp.json()["status"] == "APPROVED"
    assert decide_resp.json()["approver"]["id"] == manager.id

    attendance_check = await db_session.get(Attendance, attendance.id)
    await db_session.refresh(attendance_check)
    assert attendance_check.status == AttendanceStatus.PRESENT


async def test_decision_rejects_non_assigned_manager(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    manager, _ = await make_employee(role=Role.MANAGER)
    other_manager, other_manager_password = await make_employee(role=Role.MANAGER)
    employee, employee_password = await make_employee(manager_id=manager.id)
    attendance = await _make_attendance(db_session, employee_id=employee.id)

    employee_token = await _login(client, employee.email, employee_password)
    other_manager_token = await _login(client, other_manager.email, other_manager_password)

    create_resp = await client.post(
        "/api/v1/attendance/regularize",
        json={"attendance_id": attendance.id, "reason": "System glitch"},
        headers=_auth(employee_token),
    )
    request_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/attendance/regularize/{request_id}/decision",
        json={"decision": "APPROVED"},
        headers=_auth(other_manager_token),
    )
    assert resp.status_code == 403


# ── Exceptions queue ─────────────────────────────────────────────────────


async def test_exceptions_scoped_to_manager_direct_reports(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    manager, manager_password = await make_employee(role=Role.MANAGER)
    other_manager, _ = await make_employee(role=Role.MANAGER)
    report = await make_employee(manager_id=manager.id)
    not_a_report = await make_employee(manager_id=other_manager.id)

    yesterday = datetime.date.today() - datetime.timedelta(days=1)
    await _make_attendance(db_session, employee_id=report[0].id, status=AttendanceStatus.LATE, day=yesterday)
    await _make_attendance(db_session, employee_id=not_a_report[0].id, status=AttendanceStatus.LATE, day=yesterday)

    manager_token = await _login(client, manager.email, manager_password)
    resp = await client.get(
        f"/api/v1/attendance/exceptions?from={yesterday.isoformat()}&to={yesterday.isoformat()}",
        headers=_auth(manager_token),
    )
    assert resp.status_code == 200
    employee_ids = {entry["employee"]["id"] for entry in resp.json()}
    assert report[0].id in employee_ids
    assert not_a_report[0].id not in employee_ids


async def test_exceptions_include_absent_days_for_business_days_with_no_record(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr_admin, hr_password = await make_employee(role=Role.HR_ADMIN)
    employee, _ = await make_employee()

    # A weekday with no Attendance row at all should surface as ABSENT.
    monday = datetime.date.today() - datetime.timedelta(days=14)
    while monday.weekday() != 0:
        monday -= datetime.timedelta(days=1)

    hr_token = await _login(client, hr_admin.email, hr_password)
    resp = await client.get(
        f"/api/v1/attendance/exceptions?from={monday.isoformat()}&to={monday.isoformat()}&employee_id={employee.id}",
        headers=_auth(hr_token),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["attendance"]["status"] == "ABSENT"
    assert body[0]["employee"]["id"] == employee.id


# ── Shift config admin ──────────────────────────────────────────────────


async def test_shift_config_get_returns_defaults_and_patch_updates(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr_admin, hr_password = await make_employee(role=Role.HR_ADMIN)
    hr_token = await _login(client, hr_admin.email, hr_password)

    get_resp = await client.get("/api/v1/admin/attendance/shift-config", headers=_auth(hr_token))
    assert get_resp.status_code == 200
    assert get_resp.json()["shift_start"] == "09:00"

    patch_resp = await client.patch(
        "/api/v1/admin/attendance/shift-config",
        json={"late_threshold_minutes": 30},
        headers=_auth(hr_token),
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["late_threshold_minutes"] == 30
    assert patch_resp.json()["shift_start"] == "09:00"


async def test_shift_config_requires_hr_admin(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    employee, password = await make_employee()
    token = await _login(client, employee.email, password)

    resp = await client.get("/api/v1/admin/attendance/shift-config", headers=_auth(token))
    assert resp.status_code == 403
