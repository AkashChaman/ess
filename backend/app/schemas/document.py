import datetime

from pydantic import BaseModel

from app.models.enums import DocumentVisibility
from app.schemas.base import ORMModel


class DocumentListItem(ORMModel):
    id: str
    employee_id: str | None
    type: str
    uploaded_by: str
    visibility: DocumentVisibility
    created_at: datetime.datetime


class DownloadResponse(BaseModel):
    url: str
    expires_at: datetime.datetime
