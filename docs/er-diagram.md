# ESS Portal — Entity-Relationship Diagram

Source: PRD Section 10 (Data Model Overview). This is the source of truth for
`prisma/schema.prisma` (Task 1.1) — entity names, keys, and relationships
below must match the implemented schema exactly.

## Notes on fields beyond the PRD's "Key Fields" column

The PRD's Section 10 table lists representative key fields per entity. A few
fields are added below because later tasks structurally require them even
though Section 10 doesn't spell them out:

- **Employee**: `password_hash`, `must_change_password` (AUTH-05),
  `failed_login_attempts` + `locked_until` (AUTH-01 lockout), `phone`,
  `address`, `emergency_contact_name`, `emergency_contact_phone`,
  `photo_url` (PROF-01/02/03), `bank_account_no` + `bank_ifsc` (PROF-01
  "bank details").
- **Document**: `uploaded_by` is a foreign key to `Employee` (the actor who
  uploaded it), distinct from `employee_id` (who the document is *about* —
  nullable for org-wide docs).

These are implementation defaults, not business-behavior changes — flagged
here per the working agreement rather than left implicit.

## Diagram

```mermaid
erDiagram
    DEPARTMENT ||--o{ EMPLOYEE : "employs"
    DEPARTMENT |o--o| EMPLOYEE : "headed by (head_id)"
    EMPLOYEE ||--o{ EMPLOYEE : "manages (manager_id)"
    EMPLOYEE ||--o{ LEAVE_BALANCE : "has"
    LEAVE_TYPE ||--o{ LEAVE_BALANCE : "tracked by"
    EMPLOYEE ||--o{ LEAVE_REQUEST : "submits"
    LEAVE_TYPE ||--o{ LEAVE_REQUEST : "is type of"
    EMPLOYEE ||--o{ LEAVE_REQUEST : "approves (approver_id)"
    EMPLOYEE ||--o{ ATTENDANCE : "has"
    ATTENDANCE ||--o{ REGULARIZATION_REQUEST : "raised for"
    EMPLOYEE ||--o{ REGULARIZATION_REQUEST : "submits"
    EMPLOYEE ||--o{ REGULARIZATION_REQUEST : "approves (approver_id)"
    EMPLOYEE ||--o{ PAYSLIP : "has"
    EMPLOYEE |o--o{ DOCUMENT : "is about (nullable, org-wide if null)"
    EMPLOYEE ||--o{ DOCUMENT : "uploaded by"
    EMPLOYEE ||--o{ NOTIFICATION : "receives"
    EMPLOYEE ||--o{ AUDIT_LOG : "acted as (actor_id)"

    DEPARTMENT {
        string id PK
        string name
        string head_id FK "nullable, -> Employee"
    }

    EMPLOYEE {
        string id PK
        string employee_code UK
        string name
        string email UK
        string password_hash
        enum role "EMPLOYEE | MANAGER | HR_ADMIN"
        string department_id FK
        string manager_id FK "nullable, self-relation"
        string designation
        date joining_date
        enum status "ACTIVE | DEACTIVATED"
        boolean must_change_password
        int failed_login_attempts
        datetime locked_until "nullable"
        string phone "nullable"
        string address "nullable"
        string emergency_contact_name "nullable"
        string emergency_contact_phone "nullable"
        string photo_url "nullable"
        string bank_account_no "nullable"
        string bank_ifsc "nullable"
    }

    LEAVE_TYPE {
        string id PK
        string name UK
        int annual_quota
        boolean carry_forward_allowed
    }

    LEAVE_BALANCE {
        string id PK
        string employee_id FK
        string leave_type_id FK
        int year
        int allocated
        int used
        int remaining "derived: allocated - used"
    }

    LEAVE_REQUEST {
        string id PK
        string employee_id FK
        string leave_type_id FK
        date start_date
        date end_date
        enum status "PENDING | APPROVED | REJECTED"
        string reason
        string approver_id FK "nullable until decided"
    }

    ATTENDANCE {
        string id PK
        string employee_id FK
        date date
        datetime check_in "nullable"
        datetime check_out "nullable"
        enum status "PRESENT | ABSENT | LATE | HALF_DAY"
        string source "e.g. WEB"
    }

    REGULARIZATION_REQUEST {
        string id PK
        string attendance_id FK
        string employee_id FK
        string reason
        enum status "PENDING | APPROVED | REJECTED"
        string approver_id FK "nullable until decided"
    }

    PAYSLIP {
        string id PK
        string employee_id FK
        string pay_period "e.g. 2026-06"
        decimal gross
        decimal deductions
        decimal net_pay
        string file_url
        datetime published_at "nullable until published"
    }

    DOCUMENT {
        string id PK
        string employee_id FK "nullable for org-wide"
        string type
        string file_url
        string uploaded_by FK
        enum visibility "PRIVATE | ORG_WIDE"
    }

    NOTIFICATION {
        string id PK
        string employee_id FK
        string type
        string message
        datetime read_at "nullable"
        datetime created_at
    }

    AUDIT_LOG {
        string id PK
        string actor_id FK
        string action
        string entity
        string entity_id
        datetime timestamp
        json metadata
    }
```

## Cardinality summary

| Relationship | Cardinality |
|---|---|
| Department → Employee | 1-to-many |
| Department → Employee (head_id) | 1-to-1 (optional) |
| Employee → Employee (manager_id) | 1-to-many (self), optional |
| Employee → LeaveBalance | 1-to-many |
| LeaveType → LeaveBalance | 1-to-many |
| Employee → LeaveRequest (owner) | 1-to-many |
| LeaveType → LeaveRequest | 1-to-many |
| Employee → LeaveRequest (approver_id) | 1-to-many, optional |
| Employee → Attendance | 1-to-many |
| Attendance → RegularizationRequest | 1-to-many |
| Employee → RegularizationRequest (owner) | 1-to-many |
| Employee → RegularizationRequest (approver_id) | 1-to-many, optional |
| Employee → Payslip | 1-to-many |
| Employee → Document (employee_id) | 1-to-many, optional (null = org-wide) |
| Employee → Document (uploaded_by) | 1-to-many |
| Employee → Notification | 1-to-many |
| Employee → AuditLog (actor_id) | 1-to-many |

## Unique / index constraints carried into Task 1.1

- `Employee.email` — unique, indexed
- `Employee.employee_code` — unique
- `Attendance.[employee_id, date]` — unique (one row per employee per day), indexed
- `LeaveRequest.[employee_id, status]` — indexed
- `Payslip.[employee_id, pay_period]` — indexed; unique per employee per period
- `LeaveBalance.[employee_id, leave_type_id, year]` — unique
