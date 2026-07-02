from collections.abc import Awaitable, Callable

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ids import generate_id
from app.models.employee import Employee
from app.models.notification import Notification


async def _login(client: AsyncClient, email: str, password: str) -> str:
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    return str(resp.json()["access_token"])


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def _insert_notif(
    db_session: AsyncSession,
    *,
    employee_id: str,
    message: str = "Test notification",
    type_: str = "test",
    read: bool = False,
    created_at_offset_seconds: int = 0,
) -> Notification:
    import datetime
    from app.core.time import utcnow

    base = utcnow() + datetime.timedelta(seconds=created_at_offset_seconds)
    notif = Notification(
        id=generate_id("notif"),
        employee_id=employee_id,
        type=type_,
        message=message,
        read_at=utcnow() if read else None,
        created_at=base,
    )
    db_session.add(notif)
    await db_session.commit()
    await db_session.refresh(notif)
    return notif


# ── list ─────────────────────────────────────────────────────────────────────

async def test_list_returns_own_notifications(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, pw = await make_employee()
    other, _ = await make_employee()
    own = await _insert_notif(db_session, employee_id=emp.id, message="For emp")
    await _insert_notif(db_session, employee_id=other.id, message="For other")

    token = await _login(client, emp.email, pw)
    resp = await client.get("/api/v1/notifications", headers=_auth(token))
    assert resp.status_code == 200
    ids = [n["id"] for n in resp.json()]
    assert own.id in ids
    assert all(n["employee_id"] == emp.id for n in resp.json())


async def test_list_ordered_most_recent_first(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, pw = await make_employee()
    first = await _insert_notif(db_session, employee_id=emp.id, message="First", created_at_offset_seconds=-10)
    second = await _insert_notif(db_session, employee_id=emp.id, message="Second", created_at_offset_seconds=0)

    token = await _login(client, emp.email, pw)
    resp = await client.get("/api/v1/notifications", headers=_auth(token))
    ids = [n["id"] for n in resp.json()]
    assert ids.index(second.id) < ids.index(first.id)


async def test_list_includes_read_flag(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, pw = await make_employee()
    await _insert_notif(db_session, employee_id=emp.id, read=False)
    await _insert_notif(db_session, employee_id=emp.id, read=True)

    token = await _login(client, emp.email, pw)
    resp = await client.get("/api/v1/notifications", headers=_auth(token))
    read_ats = [n["read_at"] for n in resp.json()]
    assert None in read_ats
    assert any(r is not None for r in read_ats)


# ── mark single read ──────────────────────────────────────────────────────────

async def test_mark_read_sets_read_at(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, pw = await make_employee()
    notif = await _insert_notif(db_session, employee_id=emp.id)
    assert notif.read_at is None

    token = await _login(client, emp.email, pw)
    resp = await client.patch(f"/api/v1/notifications/{notif.id}/read", headers=_auth(token))
    assert resp.status_code == 200
    assert resp.json()["read_at"] is not None


async def test_mark_read_is_idempotent(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, pw = await make_employee()
    notif = await _insert_notif(db_session, employee_id=emp.id)
    token = await _login(client, emp.email, pw)

    resp1 = await client.patch(f"/api/v1/notifications/{notif.id}/read", headers=_auth(token))
    resp2 = await client.patch(f"/api/v1/notifications/{notif.id}/read", headers=_auth(token))
    assert resp1.status_code == 200
    assert resp2.status_code == 200
    assert resp1.json()["read_at"] == resp2.json()["read_at"]


async def test_mark_other_employee_notification_returns_404(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp1, _ = await make_employee()
    emp2, pw2 = await make_employee()
    notif = await _insert_notif(db_session, employee_id=emp1.id)

    token2 = await _login(client, emp2.email, pw2)
    resp = await client.patch(f"/api/v1/notifications/{notif.id}/read", headers=_auth(token2))
    assert resp.status_code == 404


# ── mark all read ─────────────────────────────────────────────────────────────

async def test_mark_all_read_clears_unread(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, pw = await make_employee()
    await _insert_notif(db_session, employee_id=emp.id, read=False)
    await _insert_notif(db_session, employee_id=emp.id, read=False)
    await _insert_notif(db_session, employee_id=emp.id, read=True)

    token = await _login(client, emp.email, pw)
    resp = await client.patch("/api/v1/notifications/read-all", headers=_auth(token))
    assert resp.status_code == 204

    list_resp = await client.get("/api/v1/notifications", headers=_auth(token))
    assert all(n["read_at"] is not None for n in list_resp.json())


async def test_mark_all_read_does_not_affect_other_employees(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp1, pw1 = await make_employee()
    emp2, pw2 = await make_employee()
    other_notif = await _insert_notif(db_session, employee_id=emp2.id, read=False)

    token1 = await _login(client, emp1.email, pw1)
    await client.patch("/api/v1/notifications/read-all", headers=_auth(token1))

    # emp2's notification must still be unread
    token2 = await _login(client, emp2.email, pw2)
    list_resp = await client.get("/api/v1/notifications", headers=_auth(token2))
    notif_data = next(n for n in list_resp.json() if n["id"] == other_notif.id)
    assert notif_data["read_at"] is None
