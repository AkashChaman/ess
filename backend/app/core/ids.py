import uuid


def generate_id(prefix: str) -> str:
    """Application-level id generation for rows the API creates directly.

    Prisma's `@default(cuid())` is generated client-side by the Prisma
    client, not as a Postgres column default, so rows inserted through
    SQLAlchemy (everything from Phase 2 onward) need their own id here."""
    return f"{prefix}_{uuid.uuid4().hex}"
