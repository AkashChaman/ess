# ESS Portal — Schema Summary

Generated from `prisma/schema.prisma` (migration `20260630070145_init`). This
is the reference for the FastAPI team building the SQLAlchemy models in
Task 1.2 — table names, column names (snake_case, via `@map`), types, and
constraints below must match exactly. **`prisma/schema.prisma` is the single
source of truth**; if SQLAlchemy ever needs to diverge, flag it explicitly
rather than letting the two drift.

All primary keys are `cuid()` strings. All tables have `created_at`
(`timestamptz`, default `now()`); most also have `updated_at` (`timestamptz`,
auto-updated on write) — `notifications` and `audit_logs` are append-only and
only carry a single timestamp.

## Enums

| Enum | Values |
|---|---|
| `Role` | `EMPLOYEE`, `MANAGER`, `HR_ADMIN` |
| `EmployeeStatus` | `ACTIVE`, `DEACTIVATED` |
| `RequestStatus` | `PENDING`, `APPROVED`, `REJECTED` (shared by `LeaveRequest` and `RegularizationRequest`) |
| `AttendanceStatus` | `PRESENT`, `ABSENT`, `LATE`, `HALF_DAY` |
| `DocumentVisibility` | `PRIVATE`, `ORG_WIDE` |

## `departments`

| Column | Type | Notes |
|---|---|---|
| `id` | string (cuid) | PK |
| `name` | string | unique |
| `head_id` | string? | FK → `employees.id`, unique (one head per department) |

Relations: has many `employees` (via `employees.department_id`).

## `employees`

| Column | Type | Notes |
|---|---|---|
| `id` | string (cuid) | PK |
| `employee_code` | string | unique |
| `name` | string | |
| `email` | string | unique, indexed |
| `password_hash` | string | bcrypt hash; never returned in API responses |
| `role` | `Role` | default `EMPLOYEE` |
| `department_id` | string? | FK → `departments.id`, indexed |
| `manager_id` | string? | FK → `employees.id` (self-relation), indexed |
| `designation` | string? | |
| `joining_date` | date? | |
| `status` | `EmployeeStatus` | default `ACTIVE` |
| `must_change_password` | boolean | default `true` (AUTH-05) |
| `failed_login_attempts` | int | default `0` (AUTH-01 lockout) |
| `locked_until` | timestamptz? | set after 5 consecutive failures |
| `password_reset_token` | string? | unique, single-use (AUTH-04) |
| `password_reset_expires` | timestamptz? | 30-minute expiry |
| `phone` | string? | editable by employee (PROF-02) |
| `address` | string? | editable by employee |
| `emergency_contact_name` | string? | editable by employee |
| `emergency_contact_phone` | string? | editable by employee |
| `photo_url` | string? | PROF-03 |
| `bank_account_no` | string? | read-only to employee, HR-managed |
| `bank_ifsc` | string? | read-only to employee, HR-managed |

Relations: belongs to `Department` (optional), self-relation `manager`/`directReports`,
has one `Department` as head (optional), has many `LeaveBalance`, `LeaveRequest`
(as owner and as approver — two relations), `Attendance`, `RegularizationRequest`
(as owner and as approver), `Payslip`, `Document` (as owner and as uploader),
`Notification`, `AuditLog` (as actor).

## `leave_types`

| Column | Type | Notes |
|---|---|---|
| `id` | string (cuid) | PK |
| `name` | string | unique |
| `annual_quota` | int | |
| `carry_forward_allowed` | boolean | default `false` |

## `leave_balances`

| Column | Type | Notes |
|---|---|---|
| `id` | string (cuid) | PK |
| `employee_id` | string | FK → `employees.id` |
| `leave_type_id` | string | FK → `leave_types.id` |
| `year` | int | |
| `allocated` | int | |
| `used` | int | default `0` |

`remaining` is **not stored** — it's derived as `allocated - used` at query
time (per the PRD's "computed from LeaveBalance" wording for `GET
/leave/balance`).

Constraints: `@@unique([employee_id, leave_type_id, year])`.

## `leave_requests`

| Column | Type | Notes |
|---|---|---|
| `id` | string (cuid) | PK |
| `employee_id` | string | FK → `employees.id` |
| `leave_type_id` | string | FK → `leave_types.id` |
| `start_date` | date | |
| `end_date` | date | |
| `days_count` | int | precomputed (weekends/holidays excluded), avoids recomputation on every read |
| `status` | `RequestStatus` | default `PENDING` |
| `reason` | string | |
| `approver_id` | string? | FK → `employees.id`, null until decided |
| `decided_at` | timestamptz? | set on approve/reject |

Constraints: `@@index([employee_id, status])`.

`days_count` is an addition beyond the PRD's literal Section 10 field list —
storing it avoids recomputing the weekend/holiday-excluded day count on every
read and keeps the balance math auditable against what was actually
deducted.

## `attendance`

| Column | Type | Notes |
|---|---|---|
| `id` | string (cuid) | PK |
| `employee_id` | string | FK → `employees.id` |
| `date` | date | |
| `check_in` | timestamptz? | |
| `check_out` | timestamptz? | |
| `status` | `AttendanceStatus` | |
| `source` | string | default `"WEB"` |

Constraints: `@@unique([employee_id, date])` (one row per employee per day),
`@@index([employee_id, date])`.

## `regularization_requests`

| Column | Type | Notes |
|---|---|---|
| `id` | string (cuid) | PK |
| `attendance_id` | string | FK → `attendance.id` |
| `employee_id` | string | FK → `employees.id` |
| `reason` | string | |
| `status` | `RequestStatus` | default `PENDING` |
| `approver_id` | string? | FK → `employees.id`, null until decided |
| `decided_at` | timestamptz? | set on approve/reject |

Constraints: `@@index([employee_id, status])`.

## `payslips`

| Column | Type | Notes |
|---|---|---|
| `id` | string (cuid) | PK |
| `employee_id` | string | FK → `employees.id` |
| `pay_period` | string | e.g. `"2026-06"` |
| `gross` | decimal(12,2) | |
| `deductions` | decimal(12,2) | |
| `net_pay` | decimal(12,2) | |
| `file_url` | string | object storage key/URL |
| `published_at` | timestamptz? | null until HR publishes |

Constraints: `@@unique([employee_id, pay_period])` (one payslip per employee
per period), `@@index([employee_id, pay_period])`.

## `documents`

| Column | Type | Notes |
|---|---|---|
| `id` | string (cuid) | PK |
| `employee_id` | string? | FK → `employees.id`, **nullable** — null means org-wide |
| `type` | string | e.g. `"OFFER_LETTER"`, `"ID_PROOF"`, `"POLICY"` |
| `file_url` | string | object storage key/URL |
| `uploaded_by` | string | FK → `employees.id`, the actor who uploaded it |
| `visibility` | `DocumentVisibility` | default `PRIVATE` |

Constraints: `@@index([employee_id])`.

## `notifications`

| Column | Type | Notes |
|---|---|---|
| `id` | string (cuid) | PK |
| `employee_id` | string | FK → `employees.id` |
| `type` | string | e.g. `"LEAVE_DECISION"`, `"PAYSLIP_PUBLISHED"` |
| `message` | string | |
| `read_at` | timestamptz? | null = unread |
| `created_at` | timestamptz | |

Constraints: `@@index([employee_id, read_at])`. No `updated_at` — notifications
are append-only and only ever get one mutation (`read_at` set).

## `audit_logs`

| Column | Type | Notes |
|---|---|---|
| `id` | string (cuid) | PK |
| `actor_id` | string | FK → `employees.id` |
| `action` | string | e.g. `"EMPLOYEE_DEACTIVATED"`, `"PAYSLIP_PUBLISHED"` |
| `entity` | string | e.g. `"Employee"`, `"Payslip"` |
| `entity_id` | string | id of the affected row |
| `timestamp` | timestamptz | default `now()` |
| `metadata` | json? | free-form context (e.g. old/new values) |

Constraints: `@@index([entity, entity_id])`, `@@index([timestamp])`. Append-only,
no `updated_at` (ADM-04 requires immutability).

## Deviations from the PRD's literal Section 10 field list

These were added because later requirement IDs structurally need them, not as
scope additions — see `/docs/er-diagram.md` and the Task 1.1 entry in
`PROGRESS.md` for the full reasoning:

- `employees`: `password_hash`, `must_change_password`,
  `failed_login_attempts`, `locked_until`, `password_reset_token`,
  `password_reset_expires`, `phone`, `address`, `emergency_contact_name`,
  `emergency_contact_phone`, `photo_url`, `bank_account_no`, `bank_ifsc`.
- `leave_requests` / `regularization_requests`: `decided_at`.
- `leave_requests`: `days_count`.
- `documents`: `uploaded_by` as a distinct FK from `employee_id`.
