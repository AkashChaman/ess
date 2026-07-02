import datetime
from decimal import Decimal

from pydantic import BaseModel

from app.schemas.base import ORMModel


class PayslipListItem(ORMModel):
    id: str
    pay_period: str
    gross: Decimal
    deductions: Decimal
    net_pay: Decimal
    published_at: datetime.datetime | None


class BulkUploadRow(BaseModel):
    employee_id: str
    gross: Decimal
    deductions: Decimal
    net_pay: Decimal


class BulkUploadRequest(BaseModel):
    pay_period: str
    rows: list[BulkUploadRow]


class BulkUploadResponse(BaseModel):
    pay_period: str
    created_count: int
    payslip_ids: list[str]


class DownloadResponse(BaseModel):
    url: str
    expires_at: datetime.datetime
