import datetime
from typing import Any

from pydantic import Field

from app.schemas.base import ORMModel


class AuditLogRead(ORMModel):
    id: str
    actor_id: str
    action: str
    entity: str
    entity_id: str
    timestamp: datetime.datetime
    # SQLAlchemy attribute is `metadata_` (column "metadata") since
    # `metadata` is a reserved DeclarativeBase attribute; serialize back to
    # "metadata" so the JSON shape matches the API contract.
    metadata_: dict[str, Any] | None = Field(default=None, serialization_alias="metadata")
