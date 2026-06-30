import datetime


def utcnow() -> datetime.datetime:
    """Naive UTC now, matching Prisma's TIMESTAMP(3) (no timezone) columns."""
    return datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
