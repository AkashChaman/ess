import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import Mapped, mapped_column


# Prisma's `DateTime` maps to Postgres TIMESTAMP(3) WITHOUT TIME ZONE (no
# `@db.Timestamptz`), so every datetime column here is naive — the app must
# consistently write/compare naive UTC values (see app.core.time.utcnow()),
# never tz-aware ones, or asyncpg round-trips raise on aware/naive comparison.
class TimestampMixin:
    # created_at has a DB-level DEFAULT (Prisma migration sets CURRENT_TIMESTAMP).
    # updated_at does not: Prisma's `@updatedAt` is applied by Prisma Client at the
    # application layer, not as a DB DEFAULT, so SQLAlchemy must supply it client-side
    # on every insert/update via default=/onupdate= rather than server_default=.
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(), server_default=func.now()
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(), default=func.now(), onupdate=func.now()
    )
