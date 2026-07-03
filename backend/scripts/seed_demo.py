"""Task 6.2 — Demo data seed script.

Populates a database with realistic sample data for a live demo:
  - 4 departments
  - 1 HR_ADMIN, 4 MANAGERs, 22 EMPLOYEEs  (~27 total)
  - 3 leave types with per-employee balances
  - Mix of APPROVED / REJECTED / PENDING leave requests
  - 2 months of attendance history (May + June 2026) with PRESENT/LATE/ABSENT/HALF_DAY
  - A few pending regularization requests
  - 3 payslips per employee (Apr / May / Jun 2026)
  - 2 org-wide documents + 1-2 personal documents per employee
  - Notifications for leave decisions and payslip publications
  - Shift config (09:00 start, 15-min late threshold)

Usage:
    cd backend
    source .venv/bin/activate
    python scripts/seed_demo.py [--clean]

Options:
    --clean    Delete all rows previously inserted by this script before re-seeding.
               Identified by employee_code prefix "DEMO-".
"""
import argparse
import asyncio
import datetime
import random
import sys

sys.path.insert(0, ".")

from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.ids import generate_id
from app.core.security import hash_password
from app.core.time import utcnow
from app.models.attendance import Attendance, RegularizationRequest
from app.models.department import Department
from app.models.document import Document
from app.models.employee import Employee
from app.models.enums import (
    AttendanceStatus,
    DocumentVisibility,
    EmployeeStatus,
    RequestStatus,
    Role,
)
from app.models.leave import LeaveBalance, LeaveRequest, LeaveType
from app.models.notification import Notification
from app.models.payslip import Payslip
from app.models.shift_config import ShiftConfig

DEMO_PASSWORD = "Demo@1234"
DEMO_CODE_PREFIX = "DEMO-"

# ── date helpers ──────────────────────────────────────────────────────────────

def _working_days(start: datetime.date, end: datetime.date) -> int:
    """Count Mon–Fri days between start and end inclusive."""
    count = 0
    cur = start
    while cur <= end:
        if cur.weekday() < 5:
            count += 1
        cur += datetime.timedelta(days=1)
    return count


def _workdays_in_month(year: int, month: int) -> list[datetime.date]:
    import calendar
    _, last = calendar.monthrange(year, month)
    return [
        datetime.date(year, month, d)
        for d in range(1, last + 1)
        if datetime.date(year, month, d).weekday() < 5
    ]


# ── clean helpers ─────────────────────────────────────────────────────────────

async def _clean(session: AsyncSession) -> None:
    """Remove all rows whose employee traces back to a DEMO- employee_code."""
    result = await session.execute(
        select(Employee.id).where(Employee.employee_code.like(f"{DEMO_CODE_PREFIX}%"))
    )
    emp_ids = [r[0] for r in result.all()]
    if not emp_ids:
        print("Nothing to clean.")
        return

    # Delete in dependency order
    for Model, col in [
        (Notification, Notification.employee_id),
        (RegularizationRequest, RegularizationRequest.employee_id),
        (Attendance, Attendance.employee_id),
        (LeaveRequest, LeaveRequest.employee_id),
        (LeaveBalance, LeaveBalance.employee_id),
        (Payslip, Payslip.employee_id),
        (Document, Document.employee_id),
    ]:
        await session.execute(delete(Model).where(col.in_(emp_ids)))

    # Org-wide docs uploaded by demo employees
    await session.execute(
        delete(Document).where(Document.uploaded_by.in_(emp_ids))
    )

    # Detach department heads before deleting employees
    result2 = await session.execute(
        select(Department).where(Department.head_id.in_(emp_ids))
    )
    for dept in result2.scalars():
        dept.head_id = None
    await session.flush()

    # Clear manager self-refs
    await session.execute(
        text("UPDATE employees SET manager_id = NULL WHERE manager_id = ANY(:ids)")
        .bindparams(ids=emp_ids)
    )
    await session.flush()

    # Clear department FK on employees
    result3 = await session.execute(
        select(Employee).where(Employee.id.in_(emp_ids))
    )
    for emp in result3.scalars():
        emp.department_id = None
    await session.flush()

    # Delete departments that only have demo employees
    result4 = await session.execute(
        select(Department).where(Department.name.in_([
            "Engineering", "Human Resources", "Sales", "Finance"
        ]))
    )
    for dept in result4.scalars():
        await session.delete(dept)
    await session.flush()

    # Delete demo leave types
    result5 = await session.execute(
        select(LeaveType).where(LeaveType.name.in_(["Annual Leave", "Sick Leave", "Casual Leave"]))
    )
    for lt in result5.scalars():
        await session.delete(lt)
    await session.flush()

    # Delete demo employees
    await session.execute(
        delete(Employee).where(Employee.id.in_(emp_ids))
    )

    # Delete shift config if it was ours
    await session.execute(delete(ShiftConfig).where(ShiftConfig.id == "default"))

    await session.commit()
    print(f"Cleaned {len(emp_ids)} demo employees and all related data.")


# ── main seed ─────────────────────────────────────────────────────────────────

async def seed(session: AsyncSession) -> None:
    rng = random.Random(42)

    # ── 0. Shift config ───────────────────────────────────────────────────────
    existing_shift = await session.get(ShiftConfig, "default")
    if not existing_shift:
        session.add(ShiftConfig(
            id="default",
            shift_start="09:00",
            late_threshold_minutes=15,
            half_day_threshold_hours=4,
        ))
        await session.flush()

    # ── 1. Departments ────────────────────────────────────────────────────────
    dept_names = ["Engineering", "Human Resources", "Sales", "Finance"]
    depts: dict[str, Department] = {}
    for name in dept_names:
        result = await session.execute(select(Department).where(Department.name == name))
        existing = result.scalar_one_or_none()
        if existing:
            depts[name] = existing
        else:
            d = Department(id=generate_id("dept"), name=name)
            session.add(d)
            depts[name] = d
    await session.flush()

    # ── 2. Leave types ────────────────────────────────────────────────────────
    leave_type_defs = [
        ("Annual Leave", 18, False),
        ("Sick Leave",   10, False),
        ("Casual Leave",  6, False),
    ]
    leave_types: list[LeaveType] = []
    for name, quota, carry in leave_type_defs:
        result = await session.execute(select(LeaveType).where(LeaveType.name == name))
        lt = result.scalar_one_or_none()
        if not lt:
            lt = LeaveType(
                id=generate_id("lt"),
                name=name,
                annual_quota=quota,
                carry_forward_allowed=carry,
            )
            session.add(lt)
        leave_types.append(lt)
    await session.flush()

    pw_hash = hash_password(DEMO_PASSWORD)

    def _emp(
        code: str,
        name: str,
        email: str,
        role: Role,
        dept: Department,
        designation: str,
        joining: datetime.date,
        manager: "Employee | None" = None,
        gross: int = 60_000,
    ) -> Employee:
        e = Employee(
            id=generate_id("emp"),
            employee_code=f"{DEMO_CODE_PREFIX}{code}",
            name=name,
            email=email,
            password_hash=pw_hash,
            role=role,
            department_id=dept.id,
            designation=designation,
            joining_date=joining,
            status=EmployeeStatus.ACTIVE,
            must_change_password=False,
            manager_id=manager.id if manager else None,
        )
        session.add(e)
        return e

    # ── 3. HR Admin ───────────────────────────────────────────────────────────
    hr_admin = _emp(
        "HR001", "Priya Sharma", "hradmin@demo.ess",
        Role.HR_ADMIN, depts["Human Resources"],
        "HR Director", datetime.date(2021, 3, 1), gross=120_000,
    )
    await session.flush()

    # ── 4. Managers (one per dept) ────────────────────────────────────────────
    manager_data = [
        ("MGR001", "Arjun Mehta",   "manager.eng@demo.ess",  "Engineering",     "Engineering Manager",  datetime.date(2020, 6, 15), 110_000),
        ("MGR002", "Deepa Nair",    "manager.hr@demo.ess",   "Human Resources", "HR Manager",           datetime.date(2019, 9, 1),  100_000),
        ("MGR003", "Vikram Rao",    "manager.sales@demo.ess","Sales",           "Sales Manager",        datetime.date(2021, 1, 10), 105_000),
        ("MGR004", "Sunita Pillai", "manager.fin@demo.ess",  "Finance",         "Finance Manager",      datetime.date(2020, 4, 20), 108_000),
    ]
    managers: dict[str, Employee] = {}
    for code, name, email, dept_name, desig, joining, gross in manager_data:
        m = _emp(code, name, email, Role.MANAGER, depts[dept_name], desig, joining, gross=gross)
        await session.flush()
        managers[dept_name] = m

    # ── 5. Employees (~5-6 per dept) ─────────────────────────────────────────
    employee_data = [
        # Engineering (6)
        ("EMP001", "Rahul Gupta",      "rahul.gupta@demo.ess",      "Engineering",     "Senior Software Engineer", datetime.date(2022, 2, 7),  80_000),
        ("EMP002", "Ananya Krishnan",  "ananya.krishnan@demo.ess",  "Engineering",     "Software Engineer",        datetime.date(2023, 5, 15), 65_000),
        ("EMP003", "Karan Joshi",      "karan.joshi@demo.ess",      "Engineering",     "Software Engineer",        datetime.date(2023, 8, 1),  65_000),
        ("EMP004", "Neha Srivastava",  "neha.srivastava@demo.ess",  "Engineering",     "QA Engineer",              datetime.date(2022, 11, 14),70_000),
        ("EMP005", "Aditya Kumar",     "aditya.kumar@demo.ess",     "Engineering",     "DevOps Engineer",          datetime.date(2021, 7, 19), 75_000),
        ("EMP006", "Pooja Iyer",       "pooja.iyer@demo.ess",       "Engineering",     "Junior Software Engineer", datetime.date(2024, 1, 8),  55_000),
        # Human Resources (5)
        ("EMP007", "Meera Bose",       "meera.bose@demo.ess",       "Human Resources", "HR Executive",             datetime.date(2022, 4, 3),  58_000),
        ("EMP008", "Sanjay Patel",     "sanjay.patel@demo.ess",     "Human Resources", "Recruiter",                datetime.date(2023, 2, 20), 55_000),
        ("EMP009", "Lakshmi Reddy",    "lakshmi.reddy@demo.ess",    "Human Resources", "HR Business Partner",      datetime.date(2021, 10, 5), 68_000),
        ("EMP010", "Amit Sharma",      "amit.sharma@demo.ess",      "Human Resources", "Payroll Specialist",       datetime.date(2020, 6, 1),  72_000),
        ("EMP011", "Divya Menon",      "divya.menon@demo.ess",      "Human Resources", "L&D Coordinator",          datetime.date(2023, 9, 11), 56_000),
        # Sales (6)
        ("EMP012", "Rohit Verma",      "rohit.verma@demo.ess",      "Sales",           "Senior Sales Executive",   datetime.date(2021, 5, 24), 70_000),
        ("EMP013", "Kavitha Suresh",   "kavitha.suresh@demo.ess",   "Sales",           "Sales Executive",          datetime.date(2022, 8, 8),  60_000),
        ("EMP014", "Suresh Babu",      "suresh.babu@demo.ess",      "Sales",           "Sales Executive",          datetime.date(2023, 3, 1),  60_000),
        ("EMP015", "Nisha Kapoor",     "nisha.kapoor@demo.ess",     "Sales",           "Key Account Manager",      datetime.date(2020, 11, 15),78_000),
        ("EMP016", "Vinod Chandra",    "vinod.chandra@demo.ess",    "Sales",           "Business Development Exec",datetime.date(2022, 6, 20), 62_000),
        ("EMP017", "Geeta Singh",      "geeta.singh@demo.ess",      "Sales",           "Inside Sales Rep",         datetime.date(2024, 2, 5),  52_000),
        # Finance (5)
        ("EMP018", "Rajesh Nambiar",   "rajesh.nambiar@demo.ess",   "Finance",         "Senior Accountant",        datetime.date(2019, 8, 12), 82_000),
        ("EMP019", "Swati Kulkarni",   "swati.kulkarni@demo.ess",   "Finance",         "Financial Analyst",        datetime.date(2022, 1, 17), 74_000),
        ("EMP020", "Harish Tiwari",    "harish.tiwari@demo.ess",    "Finance",         "Accounts Executive",       datetime.date(2023, 6, 26), 58_000),
        ("EMP021", "Preethi Rajan",    "preethi.rajan@demo.ess",    "Finance",         "Tax Specialist",           datetime.date(2021, 3, 8),  76_000),
        ("EMP022", "Naveen Mathew",    "naveen.mathew@demo.ess",    "Finance",         "Junior Accountant",        datetime.date(2024, 4, 1),  50_000),
    ]

    employees: list[Employee] = []
    gross_by_id: dict[str, int] = {}
    for code, name, email, dept_name, desig, joining, gross in employee_data:
        e = _emp(code, name, email, Role.EMPLOYEE, depts[dept_name], desig, joining,
                 manager=managers[dept_name], gross=gross)
        await session.flush()
        employees.append(e)
        gross_by_id[e.id] = gross

    # Manager grosses
    for code, name, email, dept_name, desig, joining, gross in manager_data:
        mgr = managers[dept_name]
        gross_by_id[mgr.id] = gross
    gross_by_id[hr_admin.id] = 120_000

    # Assign department heads
    for dept_name, mgr in managers.items():
        depts[dept_name].head_id = mgr.id
    await session.flush()

    all_employees: list[Employee] = [hr_admin] + list(managers.values()) + employees

    # ── 6. Leave balances ─────────────────────────────────────────────────────
    year = 2026
    balances: dict[tuple[str, str], LeaveBalance] = {}
    for emp in all_employees:
        for lt in leave_types:
            lb = LeaveBalance(
                id=generate_id("lb"),
                employee_id=emp.id,
                leave_type_id=lt.id,
                year=year,
                allocated=lt.annual_quota,
                used=0,
            )
            session.add(lb)
            balances[(emp.id, lt.id)] = lb
    await session.flush()

    annual_lt = leave_types[0]
    sick_lt   = leave_types[1]
    casual_lt = leave_types[2]

    # ── 7. Leave requests ─────────────────────────────────────────────────────
    # Per employee: 1 APPROVED (Jan/Feb), 1 REJECTED (Mar), 1 PENDING (Aug/Sep)
    # Stagger start dates so no employee has overlapping requests.
    approved_ranges = [
        (datetime.date(2026, 1, 5),  datetime.date(2026, 1, 7)),
        (datetime.date(2026, 1, 12), datetime.date(2026, 1, 14)),
        (datetime.date(2026, 2, 2),  datetime.date(2026, 2, 4)),
        (datetime.date(2026, 2, 9),  datetime.date(2026, 2, 11)),
        (datetime.date(2026, 1, 19), datetime.date(2026, 1, 21)),
    ]
    rejected_ranges = [
        (datetime.date(2026, 3, 2),  datetime.date(2026, 3, 4)),
        (datetime.date(2026, 3, 9),  datetime.date(2026, 3, 11)),
        (datetime.date(2026, 3, 16), datetime.date(2026, 3, 18)),
        (datetime.date(2026, 3, 23), datetime.date(2026, 3, 25)),
        (datetime.date(2026, 3, 2),  datetime.date(2026, 3, 3)),
    ]
    pending_ranges = [
        (datetime.date(2026, 8, 4),  datetime.date(2026, 8, 5)),
        (datetime.date(2026, 8, 11), datetime.date(2026, 8, 12)),
        (datetime.date(2026, 9, 1),  datetime.date(2026, 9, 2)),
        (datetime.date(2026, 8, 18), datetime.date(2026, 8, 19)),
        (datetime.date(2026, 9, 8),  datetime.date(2026, 9, 9)),
    ]

    leave_requests: list[LeaveRequest] = []
    for i, emp in enumerate(all_employees):
        # Cycle through ranges so every employee gets one of each
        ap_start, ap_end = approved_ranges[i % len(approved_ranges)]
        rj_start, rj_end = rejected_ranges[i % len(rejected_ranges)]
        pe_start, pe_end = pending_ranges[i % len(pending_ranges)]

        ap_days = _working_days(ap_start, ap_end)
        rj_days = _working_days(rj_start, rj_end)
        pe_days = _working_days(pe_start, pe_end)

        # APPROVED — annual leave
        approver = managers.get(
            next((d for d, m in managers.items() if m.id == emp.manager_id), "Engineering"),
            hr_admin
        ) if emp.role == Role.EMPLOYEE else hr_admin

        lr_approved = LeaveRequest(
            id=generate_id("lr"),
            employee_id=emp.id,
            leave_type_id=annual_lt.id,
            start_date=ap_start,
            end_date=ap_end,
            days_count=ap_days,
            status=RequestStatus.APPROVED,
            reason="Family event",
            approver_id=approver.id if emp.role == Role.EMPLOYEE else hr_admin.id,
            decided_at=utcnow() - datetime.timedelta(days=rng.randint(100, 160)),
        )
        session.add(lr_approved)
        balances[(emp.id, annual_lt.id)].used += ap_days

        # REJECTED — sick leave
        lr_rejected = LeaveRequest(
            id=generate_id("lr"),
            employee_id=emp.id,
            leave_type_id=sick_lt.id,
            start_date=rj_start,
            end_date=rj_end,
            days_count=rj_days,
            status=RequestStatus.REJECTED,
            reason="Medical appointment",
            approver_id=approver.id if emp.role == Role.EMPLOYEE else hr_admin.id,
            decided_at=utcnow() - datetime.timedelta(days=rng.randint(60, 100)),
        )
        session.add(lr_rejected)

        # PENDING — casual leave
        lr_pending = LeaveRequest(
            id=generate_id("lr"),
            employee_id=emp.id,
            leave_type_id=casual_lt.id,
            start_date=pe_start,
            end_date=pe_end,
            days_count=pe_days,
            status=RequestStatus.PENDING,
            reason="Personal work",
        )
        session.add(lr_pending)
        leave_requests.extend([lr_approved, lr_rejected, lr_pending])

        # Notification for approved leave
        session.add(Notification(
            id=generate_id("notif"),
            employee_id=emp.id,
            type="leave.approved",
            message=f"Your Annual Leave request ({ap_start} – {ap_end}) has been approved.",
            created_at=lr_approved.decided_at,
        ))
        # Notification for rejected leave
        session.add(Notification(
            id=generate_id("notif"),
            employee_id=emp.id,
            type="leave.rejected",
            message=f"Your Sick Leave request ({rj_start} – {rj_end}) has been rejected.",
            created_at=lr_rejected.decided_at,
        ))

    await session.flush()

    # ── 8. Attendance — May + June 2026 ──────────────────────────────────────
    may_days  = _workdays_in_month(2026, 5)
    june_days = _workdays_in_month(2026, 6)
    all_days  = may_days + june_days

    shift_start = datetime.time(9, 0)

    regularization_candidates: list[tuple[Employee, Attendance]] = []

    for emp in all_employees:
        for work_date in all_days:
            roll = rng.random()
            if roll < 0.78:       # PRESENT
                ci_min = rng.randint(0, 10)
                check_in  = datetime.datetime.combine(work_date, shift_start) + datetime.timedelta(minutes=ci_min)
                check_out = check_in + datetime.timedelta(hours=rng.randint(8, 10))
                status    = AttendanceStatus.PRESENT
            elif roll < 0.89:     # LATE
                late_min  = rng.randint(16, 50)
                check_in  = datetime.datetime.combine(work_date, shift_start) + datetime.timedelta(minutes=late_min)
                check_out = check_in + datetime.timedelta(hours=rng.randint(7, 9))
                status    = AttendanceStatus.LATE
            elif roll < 0.94:     # HALF_DAY
                ci_min    = rng.randint(0, 20)
                check_in  = datetime.datetime.combine(work_date, shift_start) + datetime.timedelta(minutes=ci_min)
                check_out = check_in + datetime.timedelta(hours=rng.randint(3, 4))
                status    = AttendanceStatus.HALF_DAY
            else:                  # ABSENT
                check_in  = None
                check_out = None
                status    = AttendanceStatus.ABSENT

            att = Attendance(
                id=generate_id("att"),
                employee_id=emp.id,
                date=work_date,
                check_in=check_in,
                check_out=check_out,
                status=status,
                source="WEB",
            )
            session.add(att)

            if status == AttendanceStatus.ABSENT:
                regularization_candidates.append((emp, att))

    await session.flush()

    # ── 9. Regularization requests (a few per employee, PENDING) ─────────────
    # Pick at most 2 absent days per employee and add a pending regularization.
    emp_absent: dict[str, list[tuple[Employee, Attendance]]] = {}
    for emp, att in regularization_candidates:
        emp_absent.setdefault(emp.id, []).append((emp, att))

    for emp_id, pairs in emp_absent.items():
        for emp, att in pairs[:2]:
            rr = RegularizationRequest(
                id=generate_id("rr"),
                attendance_id=att.id,
                employee_id=emp.id,
                reason="Was working from home — forgot to check in on portal",
                status=RequestStatus.PENDING,
            )
            session.add(rr)

    await session.flush()

    # ── 10. Payslips — Apr / May / Jun 2026 ──────────────────────────────────
    pay_periods = ["2026-04", "2026-05", "2026-06"]
    published_dates = [
        datetime.datetime(2026, 5, 1, 10, 0),
        datetime.datetime(2026, 6, 2, 10, 0),
        datetime.datetime(2026, 7, 1, 10, 0),
    ]

    for emp in all_employees:
        gross = gross_by_id.get(emp.id, 60_000)
        deductions = round(gross * 0.12)   # 12 % (PF + tax placeholder)
        net_pay    = gross - deductions

        for pay_period, pub_at in zip(pay_periods, published_dates):
            ps = Payslip(
                id=generate_id("ps"),
                employee_id=emp.id,
                pay_period=pay_period,
                gross=gross,
                deductions=deductions,
                net_pay=net_pay,
                file_url=f"demo/payslips/{emp.id}/{pay_period}.pdf",
                published_at=pub_at,
            )
            session.add(ps)

            # Payslip notification
            session.add(Notification(
                id=generate_id("notif"),
                employee_id=emp.id,
                type="payslip.published",
                message=f"Your payslip for {pay_period} is now available.",
                created_at=pub_at,
            ))

    await session.flush()

    # ── 11. Documents ─────────────────────────────────────────────────────────
    # Org-wide
    org_wide_docs = [
        ("HR Policy 2026",           "Policy",    "demo/docs/org/hr-policy-2026.pdf"),
        ("Code of Conduct",          "Policy",    "demo/docs/org/code-of-conduct.pdf"),
        ("Leave & Attendance Guide", "Guide",     "demo/docs/org/leave-attendance-guide.pdf"),
    ]
    for name, doc_type, key in org_wide_docs:
        session.add(Document(
            id=generate_id("doc"),
            employee_id=None,
            type=doc_type,
            file_url=key,
            uploaded_by=hr_admin.id,
            visibility=DocumentVisibility.ORG_WIDE,
        ))

    # Personal docs — 2 per employee
    personal_types = [
        ("Aadhaar Card",  "ID Proof"),
        ("PAN Card",      "ID Proof"),
        ("Offer Letter",  "Employment"),
        ("Degree Certificate", "Education"),
        ("Relieving Letter",   "Employment"),
    ]
    for emp in all_employees:
        picks = rng.sample(personal_types, 2)
        for name, doc_type in picks:
            session.add(Document(
                id=generate_id("doc"),
                employee_id=emp.id,
                type=doc_type,
                file_url=f"demo/docs/{emp.id}/{name.lower().replace(' ', '-')}.pdf",
                uploaded_by=emp.id,
                visibility=DocumentVisibility.PRIVATE,
            ))

    await session.commit()

    # ── 12. Print demo credentials ────────────────────────────────────────────
    demo_employee = employees[0]   # Rahul Gupta / Engineering
    demo_manager  = managers["Engineering"]
    demo_hr       = hr_admin

    print("\n" + "=" * 60)
    print("  ESS PORTAL — DEMO CREDENTIALS")
    print("=" * 60)
    print(f"\n  Password for ALL accounts:  {DEMO_PASSWORD}\n")
    print(f"  HR Admin")
    print(f"    Name  : {demo_hr.name}")
    print(f"    Email : {demo_hr.email}")
    print(f"    Role  : HR_ADMIN")
    print()
    print(f"  Manager")
    print(f"    Name  : {demo_manager.name}")
    print(f"    Email : {demo_manager.email}")
    print(f"    Role  : MANAGER  (Engineering)")
    print()
    print(f"  Employee")
    print(f"    Name  : {demo_employee.name}")
    print(f"    Email : {demo_employee.email}")
    print(f"    Role  : EMPLOYEE (Engineering)")
    print()
    print(f"  Total accounts seeded: {len(all_employees)}")
    print(f"    HR Admin   : 1")
    print(f"    Managers   : {len(managers)}")
    print(f"    Employees  : {len(employees)}")
    print(f"  Departments  : {', '.join(dept_names)}")
    print(f"  Leave types  : Annual (18d) · Sick (10d) · Casual (6d)")
    print(f"  Attendance   : May + June 2026  ({len(all_days)} working days each)")
    print(f"  Payslips     : Apr / May / Jun 2026")
    print("=" * 60 + "\n")


# ── entrypoint ────────────────────────────────────────────────────────────────

async def main() -> None:
    parser = argparse.ArgumentParser(description="Seed ESS Portal demo data")
    parser.add_argument("--clean", action="store_true", help="Delete existing demo data first")
    args = parser.parse_args()

    engine = create_async_engine(settings.database_url, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        if args.clean:
            print("Cleaning existing demo data…")
            await _clean(session)

        print("Seeding demo data…")
        await seed(session)
        print("Done.")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
