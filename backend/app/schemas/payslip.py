import datetime
from decimal import Decimal

from app.schemas.base import ORMModel


class PayslipRead(ORMModel):
    id: str
    employee_id: str
    pay_period: str
    gross: Decimal
    deductions: Decimal
    net_pay: Decimal
    published_at: datetime.datetime | None
