from app.schemas.base import ORMModel


class DepartmentRead(ORMModel):
    id: str
    name: str
    head_id: str | None
