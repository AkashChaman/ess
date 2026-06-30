import enum

from sqlalchemy.dialects.postgresql import ENUM as PgEnum


class Role(str, enum.Enum):
    EMPLOYEE = "EMPLOYEE"
    MANAGER = "MANAGER"
    HR_ADMIN = "HR_ADMIN"


class EmployeeStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    DEACTIVATED = "DEACTIVATED"


class RequestStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class AttendanceStatus(str, enum.Enum):
    PRESENT = "PRESENT"
    ABSENT = "ABSENT"
    LATE = "LATE"
    HALF_DAY = "HALF_DAY"


class DocumentVisibility(str, enum.Enum):
    PRIVATE = "PRIVATE"
    ORG_WIDE = "ORG_WIDE"


# Postgres enum types are owned by Prisma Migrate (create_type=False) — these
# column types must reference the exact type names Prisma generated.
role_enum = PgEnum(Role, name="Role", create_type=False, values_callable=lambda e: [m.value for m in e])
employee_status_enum = PgEnum(
    EmployeeStatus, name="EmployeeStatus", create_type=False, values_callable=lambda e: [m.value for m in e]
)
request_status_enum = PgEnum(
    RequestStatus, name="RequestStatus", create_type=False, values_callable=lambda e: [m.value for m in e]
)
attendance_status_enum = PgEnum(
    AttendanceStatus, name="AttendanceStatus", create_type=False, values_callable=lambda e: [m.value for m in e]
)
document_visibility_enum = PgEnum(
    DocumentVisibility, name="DocumentVisibility", create_type=False, values_callable=lambda e: [m.value for m in e]
)
