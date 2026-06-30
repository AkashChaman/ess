import datetime

from app.models.enums import DocumentVisibility
from app.schemas.base import ORMModel


class DocumentRead(ORMModel):
    id: str
    employee_id: str | None
    type: str
    uploaded_by: str
    visibility: DocumentVisibility
    created_at: datetime.datetime
