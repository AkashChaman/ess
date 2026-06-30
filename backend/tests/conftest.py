import os
import uuid
from collections.abc import AsyncGenerator, Awaitable, Callable

import pytest_asyncio
from fastapi import APIRouter, Depends
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.api.deps import require_role
from app.core.database import get_db
from app.core.security import hash_password
from app.main import app
from app.models.employee import Employee
from app.models.enums import EmployeeStatus, Role

# Test-only route exercising require_role(), since no real HR-admin-only
# route exists yet (those land in Phase 2+) but AUTH-03/require_role still
# needs RBAC coverage now, per the task's own test requirements.
_test_router = APIRouter(prefix="/_test", tags=["test-only"])


@_test_router.get("/hr-admin-only")
async def _hr_admin_only(_employee: Employee = Depends(require_role(Role.HR_ADMIN))) -> dict[str, bool]:
    return {"ok": True}


app.include_router(_test_router, prefix="/api/v1")

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+asyncpg://ess_user:ess_password@localhost:5432/ess_portal_test"
)


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Wraps each test in an outer transaction + SAVEPOINT so that the route
    handlers under test can call session.commit() freely (matching real
    request behavior) while the whole test's effect is rolled back at the
    end — keeping ess_portal_test clean between tests without truncating
    tables manually.

    The engine is created (and disposed) inside this function-scoped fixture
    rather than at module level: pytest-asyncio gives each test its own
    event loop, and an asyncpg connection pool created on one loop cannot be
    reused from another, so a module-level engine breaks on the second test."""
    test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    try:
        async with test_engine.connect() as conn:
            outer_tx = await conn.begin()
            session = AsyncSession(bind=conn, expire_on_commit=False)
            nested = await conn.begin_nested()

            @event.listens_for(session.sync_session, "after_transaction_end")
            def _restart_savepoint(sync_session: object, transaction: object) -> None:
                nonlocal nested
                if not nested.is_active:
                    nested = conn.sync_connection.begin_nested()

            try:
                yield session
            finally:
                await session.close()
                await outer_tx.rollback()
    finally:
        await test_engine.dispose()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.pop(get_db, None)


@pytest_asyncio.fixture
def make_employee(
    db_session: AsyncSession,
) -> Callable[..., Awaitable[tuple[Employee, str]]]:
    """Factory fixture: returns (employee, raw_password). Inserts via the
    same db_session the test client's overridden get_db uses, so the row is
    visible to requests made through `client` within the same test."""

    async def _make(
        *,
        role: Role = Role.EMPLOYEE,
        password: str = "CorrectHorse1!",
        must_change_password: bool = False,
        status: EmployeeStatus = EmployeeStatus.ACTIVE,
        **overrides: object,
    ) -> tuple[Employee, str]:
        unique = uuid.uuid4().hex[:8]
        defaults: dict[str, object] = {
            "id": f"emp_{unique}",
            "employee_code": f"E{unique}",
            "name": "Test Employee",
            "email": f"{unique}@example.com",
        }
        defaults.update(overrides)
        employee = Employee(
            password_hash=hash_password(password),
            role=role,
            status=status,
            must_change_password=must_change_password,
            **defaults,
        )
        db_session.add(employee)
        await db_session.commit()
        await db_session.refresh(employee)
        return employee, password

    return _make
