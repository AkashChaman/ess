import datetime

from app.schemas.base import ORMModel


class NotificationRead(ORMModel):
    id: str
    employee_id: str
    type: str
    message: str
    read_at: datetime.datetime | None
    created_at: datetime.datetime
