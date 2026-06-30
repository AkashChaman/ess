# Employee Self-Service (ESS) Portal — Task Breakdown & Build Prompts

**Companion document to:** `ESS_Portal_PRD.docx` (v1.0)
**Purpose:** Break the PRD into sequential, buildable tasks, each with a ready-to-use prompt for an AI coding assistant (e.g. Claude Code). Work through phases in order — each phase assumes the previous one is done.

**Stack:** Next.js 14 (TypeScript, App Router) · FastAPI (Python) · PostgreSQL · Prisma (schema/migrations) · JWT auth

**How to use this doc:** Copy the contents of a "Prompt" block as-is into your AI coding assistant inside the project repo. Each prompt assumes the assistant has access to the codebase and this PRD for context — paste/attach the PRD if it's a fresh session. Run prompts in order within a phase; don't skip ahead, since later tasks depend on schema and auth from earlier ones.

---

## Phase 0 — Planning & Project Setup (Week 1-2)

### Task 0.1 — Repository & monorepo scaffolding

**Deliverable:** A working monorepo with `frontend/` (Next.js) and `backend/` (FastAPI) directories, shared `.env.example`, README, and CI skeleton.

```
Set up a monorepo for a project called "ESS Portal" with this structure:
- /frontend — Next.js 14 app (App Router, TypeScript, Tailwind CSS)
- /backend — FastAPI app (Python 3.12, Poetry or pip+venv, Pydantic v2)
- /prisma — a standalone Prisma project (schema.prisma + migrations) that defines
  the canonical PostgreSQL schema, separate from the FastAPI app's own DB access layer
- Root-level README.md explaining the architecture and how to run frontend, backend,
  and Prisma migrations locally
- .env.example files for each service (DATABASE_URL, JWT_SECRET, JWT_REFRESH_SECRET,
  ACCESS_TOKEN_EXPIRE_MINUTES, FRONTEND_URL, S3_BUCKET, S3_ENDPOINT, etc.)
- A basic GitHub Actions workflow that lints and type-checks both frontend and backend
  on push

Initialize each app with a minimal "hello world" route to confirm the setup works
(Next.js home page, FastAPI /health endpoint). Don't add business logic yet.
```

### Task 0.2 — ER diagram & API contract draft

**Deliverable:** A documented entity-relationship diagram and a first-pass OpenAPI-style endpoint list, matching the PRD's Data Model (Section 10) and API Design (Section 11).

```
Using the Data Model Overview and API Design Overview sections of the attached ESS
Portal PRD, produce:
1. A Mermaid ER diagram (entities: Employee, Department, LeaveType, LeaveBalance,
   LeaveRequest, Attendance, RegularizationRequest, Payslip, Document, Notification,
   AuditLog) showing primary keys, foreign keys, and cardinality, saved as
   /docs/er-diagram.md
2. A markdown API contract draft at /docs/api-contract.md listing every endpoint from
   the PRD's Section 11 table, plus the request/response JSON shape for each
   (fields, types, required/optional), grouped by module (auth, employees, leave,
   attendance, payslips, documents, admin)

Keep both documents as the source of truth we'll implement against in later phases.
```

---

## Phase 1 — Foundation: Schema, Auth, Project Shell (Week 3-4)

### Task 1.1 — Prisma schema (single source of truth)

**Deliverable:** `prisma/schema.prisma` with every entity from PRD Section 10, plus a first migration.

```
In /prisma, write schema.prisma implementing every entity from the ER diagram at
/docs/er-diagram.md:
Employee, Department, LeaveType, LeaveBalance, LeaveRequest, Attendance,
RegularizationRequest, Payslip, Document, Notification, AuditLog.

Requirements:
- Employee.role is an enum: EMPLOYEE, MANAGER, HR_ADMIN
- Employee has a self-relation for manager_id → Employee
- LeaveRequest.status and RegularizationRequest.status are enums: PENDING, APPROVED, REJECTED
- Attendance.status is an enum: PRESENT, ABSENT, LATE, HALF_DAY
- Document.employee_id is nullable to support organization-wide documents; add a
  `visibility` enum: PRIVATE, ORG_WIDE
- Add appropriate @@index on frequently queried fields: Employee.email,
  Attendance.[employee_id, date], LeaveRequest.[employee_id, status],
  Payslip.[employee_id, pay_period]
- Add @@unique constraints where appropriate (e.g. one Attendance row per
  employee per date)
- Use cuid() or uuid() for all primary keys
- Generate the initial migration with Prisma Migrate and confirm it applies
  cleanly against a local PostgreSQL instance defined in DATABASE_URL

After generating the schema, also output a short markdown summary of every table
and its columns to /docs/schema-summary.md for reference by the FastAPI team.
```

### Task 1.2 — FastAPI project structure & DB access layer

**Deliverable:** A clean FastAPI app structure with SQLAlchemy models mirroring the Prisma schema, and a working DB connection.

```
In /backend, set up the FastAPI application structure:
- app/main.py — FastAPI app instance, CORS config (allow FRONTEND_URL), router includes
- app/core/config.py — Pydantic Settings class reading from .env
- app/core/database.py — async SQLAlchemy engine + session dependency, pointed at the
  same PostgreSQL database that Prisma manages
- app/models/ — SQLAlchemy ORM models that mirror every table defined in
  /docs/schema-summary.md (same table names, columns, enums, and relationships
  as the Prisma schema — these must stay in sync since Prisma owns migrations
  but FastAPI reads/writes through SQLAlchemy)
- app/schemas/ — Pydantic v2 schemas for request/response validation per entity
- app/api/v1/ — empty router files per module (auth, employees, leave, attendance,
  payslips, documents, admin) wired into main.py, each returning a placeholder
  "not implemented" response for now

Confirm the app boots, /health returns 200, and a SQLAlchemy session can connect to
the database and query the empty Employee table without errors. Also enable FastAPI's
auto-generated OpenAPI docs at /docs.
```

### Task 1.3 — Authentication & RBAC middleware (AUTH-01 to AUTH-05)

**Deliverable:** Working login, token refresh, password reset, and role-based route protection per PRD Section 6.1.

```
Implement authentication for the ESS Portal backend per PRD requirements AUTH-01
through AUTH-05:

1. POST /api/v1/auth/login — validate email/password (bcrypt hash comparison),
   issue a JWT access token (15 min expiry) and a JWT refresh token (httpOnly
   cookie, longer expiry, rotated on use). Return 401 with a generic error message
   on invalid credentials. Track failed attempts per account and temporarily lock
   the account after 5 consecutive failures (AUTH-01).
2. POST /api/v1/auth/refresh — validate the refresh token, rotate it, issue a new
   access token (AUTH-02).
3. A reusable FastAPI dependency `get_current_employee` that decodes the access
   token and loads the Employee, raising 401 if invalid/expired.
4. A `require_role(*roles)` dependency factory that raises 403 if the current
   employee's role isn't in the allowed list — apply this to all admin-only and
   manager-only routes going forward (AUTH-03).
5. POST /api/v1/auth/forgot-password and /auth/reset-password — generate a
   single-use, 30-minute-expiry reset token, emailed via a stubbed email service
   (log to console for now), and allow password reset via the token (AUTH-04).
6. A `must_change_password` boolean on Employee that, when true, blocks all
   non-auth API calls until the password is changed (AUTH-05).

Write Pytest tests covering: successful login, invalid credentials, account
lockout after 5 failures, access to a role-protected route with wrong role
returns 403, and token refresh rotation.
```

### Task 1.4 — Next.js shell, routing, and auth integration

**Deliverable:** App Router structure with protected routes, login page, and an auth context wired to the backend from Task 1.3.

```
In /frontend, build the application shell:
- App Router layout with a top navbar (logo, user menu, logout) and a left sidebar
  (Dashboard, Profile, Leave, Attendance, Payslips, Documents — plus "Admin" section
  visible only when role is HR_ADMIN)
- /login page — email/password form, calls POST /api/v1/auth/login, stores access
  token in memory (React context) and relies on the httpOnly refresh cookie set by
  the backend
- An AuthContext/Provider that exposes { user, login, logout, isLoading } and
  automatically attempts a token refresh on app load via /api/v1/auth/refresh
- Route protection: a middleware or layout-level guard that redirects unauthenticated
  users to /login, and redirects employees away from any /admin/* route to a 403 page
- Set up React Query (TanStack Query) with a configured API client (axios or fetch
  wrapper) that attaches the access token to every request and retries once on 401
  via the refresh flow
- Use Tailwind CSS with a small design token set (primary color, neutral grays,
  status colors for Approved/Pending/Rejected) that later screens will reuse

Don't build out the actual Dashboard/Profile/etc. page content yet — just the shell,
empty page placeholders, navigation, and working auth.
```

---

## Phase 2 — Core HR Modules (Week 5-7)

### Task 2.1 — Employee profile module (PROF-01 to PROF-05)

```
Implement the Employee Profile module end-to-end per PRD requirements PROF-01
through PROF-05.

Backend (FastAPI):
- GET /api/v1/employees/me — return the logged-in employee's full profile
- PATCH /api/v1/employees/me — allow updating only: phone, address, emergency
  contact fields. Employment fields (designation, department, manager, joining_date)
  must be rejected with a 403 if present in the request body from a non-HR_ADMIN role
- POST /api/v1/employees/me/photo — accept a JPG/PNG up to 2MB, resize/optimize,
  store in object storage, save the URL on Employee
- GET /api/v1/admin/employees, POST /api/v1/admin/employees,
  PATCH /api/v1/admin/employees/{id}, POST /api/v1/admin/employees/{id}/deactivate
  — full CRUD for HR_ADMIN role only, with deactivated employees blocked from login

Frontend (Next.js):
- /profile page — display personal, employment, and bank detail sections (employment
  fields rendered read-only with a "Managed by HR" note); edit mode for personal fields
  with optimistic update via React Query
- Profile photo upload widget with preview and 2MB validation
- /admin/employees page (HR_ADMIN only) — searchable/filterable employee directory
  table with create/edit/deactivate actions

Write tests confirming an employee cannot modify their own designation/department/
manager via the PATCH endpoint, and that a deactivated employee cannot log in.
```

### Task 2.2 — Leave management module (LEAV-01 to LEAV-06)

```
Implement the Leave Management module end-to-end per PRD requirements LEAV-01
through LEAV-06.

Backend (FastAPI):
- GET /api/v1/leave/balance — return balance per LeaveType for the logged-in
  employee, computed from LeaveBalance (allocated - used = remaining)
- POST /api/v1/leave/requests — create a leave request; validate: no overlap with
  existing PENDING/APPROVED requests for the same employee, requested days don't
  exceed remaining balance, weekends/configured holidays are excluded from the
  day count
- DELETE /api/v1/leave/requests/{id} — allow cancellation of a PENDING or
  future-dated APPROVED request by its owner; restore balance on cancellation
- GET /api/v1/leave/requests — list the logged-in employee's leave history
- GET /api/v1/leave/approvals — list pending requests where the logged-in employee
  is the manager (role MANAGER or HR_ADMIN)
- PATCH /api/v1/leave/requests/{id}/decision — approve or reject; only the assigned
  approver or an HR_ADMIN may act; update LeaveBalance.used on approval; notify the
  employee (insert a Notification row)
- GET /api/v1/leave/calendar — team-wide approved leave for a date range, excluding
  the "reason" field for non-owner/non-manager viewers
- Admin: GET/PATCH /api/v1/admin/leave-types — configure annual_quota and
  carry_forward_allowed per LeaveType

Frontend (Next.js):
- /leave page with three tabs: Apply (form with date range picker, leave type
  dropdown, reason field, live balance check), History (status-badged table),
  Team Calendar (month view of approved leave across the team)
- /leave/approvals page (MANAGER/HR_ADMIN only) — approval queue with
  approve/reject actions and optimistic UI update
- /admin/leave-policy page (HR_ADMIN only) — manage leave types and quotas

Write tests for: overlapping leave request rejection, balance-exceeded rejection,
balance restoration on cancellation, and that only the correct approver can
approve/reject a given request.
```

### Task 2.3 — Attendance module (ATT-01 to ATT-05)

```
Implement the Attendance module end-to-end per PRD requirements ATT-01 through
ATT-05.

Backend (FastAPI):
- POST /api/v1/attendance/check-in — record check_in timestamp for today;
  reject if already checked in today
- POST /api/v1/attendance/check-out — record check_out timestamp for today;
  reject if no check-in exists
- GET /api/v1/attendance/me?month=YYYY-MM — daily records plus a monthly summary
  (present/absent/late/half-day counts)
- POST /api/v1/attendance/regularize — submit a RegularizationRequest for a given
  Attendance row with a reason; status defaults to PENDING
- GET /api/v1/attendance/exceptions — for MANAGER/HR_ADMIN: list late, absent, and
  pending-regularization records for their team, filterable by date range and employee
- PATCH /api/v1/attendance/regularize/{id}/decision — approve/reject a
  regularization request (manager/HR_ADMIN only)
- Status computation logic: derive PRESENT/LATE/HALF_DAY/ABSENT automatically based
  on check_in time vs. a configurable shift-start time and threshold (store shift
  config at the organization or department level)

Frontend (Next.js):
- /attendance page — large check-in/check-out button reflecting current day's
  state, monthly calendar grid color-coded by status, regularization request form
  for any flagged day
- /attendance/exceptions page (MANAGER/HR_ADMIN only) — filterable exceptions table
  with approve/reject actions for regularization requests

Write tests for: duplicate check-in prevention, check-out without check-in
rejection, and correct automatic status computation given different check-in times
relative to the configured shift start.
```

---

## Phase 3 — Payslips & Documents (Week 8-9)

### Task 3.1 — Payslip module (PAY-01 to PAY-04)

```
Implement the Payslip module end-to-end per PRD requirements PAY-01 through PAY-04.

Backend (FastAPI):
- POST /api/v1/admin/payslips/bulk-upload — HR_ADMIN only; accept a CSV or
  structured payload mapping employee_id to pay_period, gross, deductions, net_pay;
  validate every employee_id exists before committing any row (all-or-nothing);
  generate a PDF per payslip using WeasyPrint or ReportLab from a defined template
  (earnings/deductions/net pay breakdown with org branding placeholders), store the
  PDF in object storage, save file_url on Payslip, set published_at
- GET /api/v1/payslips — list the logged-in employee's own payslips only
- GET /api/v1/payslips/{id}/download — return a short-lived signed URL; 403 if the
  payslip doesn't belong to the requesting employee (unless HR_ADMIN)
- On publish, insert a Notification row per affected employee (PAY-04)

Frontend (Next.js):
- /payslips page — list grouped by year, each row showing pay period and net pay,
  with a download button that fetches the signed URL and opens/downloads the PDF
- /admin/payslips page (HR_ADMIN only) — bulk upload form (CSV or manual entry
  table) with pre-submit validation feedback showing which employee_ids matched/
  failed before confirming the publish

Write tests confirming an employee cannot access another employee's payslip by
guessing/incrementing the payslip ID in the download endpoint.
```

### Task 3.2 — Document management module (DOC-01 to DOC-03)

```
Implement the Document Management module end-to-end per PRD requirements DOC-01
through DOC-03.

Backend (FastAPI):
- POST /api/v1/documents — upload a document (PDF/JPG/PNG, max 5MB); if uploaded
  by HR_ADMIN with employee_id set, it's scoped to that employee; if employee_id is
  null, set visibility=ORG_WIDE and require HR_ADMIN role
- GET /api/v1/documents — return documents visible to the logged-in employee: their
  own uploads, HR-issued documents scoped to them, and all ORG_WIDE documents
- GET /api/v1/documents/{id}/download — signed URL, scoped/authorized same as
  payslips
- DELETE /api/v1/documents/{id} — allow only the uploader or HR_ADMIN to delete

Frontend (Next.js):
- /documents page — two sections: "My Documents" (personal vault, employee can
  upload their own ID proof/certificates) and "Organization Documents" (HR-issued,
  read-only, includes org-wide policy docs)
- /admin/documents page (HR_ADMIN only) — publish org-wide documents, view/manage
  any employee's document vault

Write a test confirming an employee cannot list or download another employee's
private (non-org-wide) document.
```

### Task 3.3 — Notifications

```
Implement a lightweight notification system used by Leave (LEAV-04), Attendance
(regularization decisions), and Payslip (PAY-04) modules.

Backend (FastAPI):
- GET /api/v1/notifications — list the logged-in employee's notifications, most
  recent first, with a read/unread flag
- PATCH /api/v1/notifications/{id}/read — mark as read
- PATCH /api/v1/notifications/read-all — mark all as read
- Confirm existing Leave/Attendance/Payslip endpoints from prior tasks correctly
  insert Notification rows on the relevant state changes (approve/reject leave,
  approve/reject regularization, publish payslip)

Frontend (Next.js):
- A notification bell icon in the navbar with an unread-count badge, dropdown
  list of recent notifications, and "mark all as read" action
- Poll GET /api/v1/notifications every 60 seconds via React Query while the app
  is active
```

---

## Phase 4 — HR Admin Console (Week 9-10)

### Task 4.1 — Admin dashboard & audit log (ADM-01, ADM-04)

```
Implement the HR Admin dashboard and audit logging per PRD requirements ADM-01
and ADM-04.

Backend (FastAPI):
- GET /api/v1/admin/dashboard — HR_ADMIN only; return KPIs: total headcount,
  active vs. deactivated count, pending leave approvals count, pending
  regularization count, today's attendance percentage
- Implement an AuditLog insert helper used by every sensitive action already built
  in prior tasks: role changes, employee deactivation, payslip publish, document
  org-wide publish. Each entry records actor_id, action, entity, entity_id,
  timestamp, and a metadata JSON blob
- GET /api/v1/admin/audit-log — HR_ADMIN only; paginated, filterable by entity
  type and date range

Frontend (Next.js):
- /admin/dashboard page — KPI cards plus a recent-activity feed pulling from the
  audit log endpoint
- /admin/audit-log page — filterable, paginated table of all logged actions

Confirm (via tests or manual check) that every state-changing admin action from
Phases 2-3 now produces a corresponding AuditLog row.
```

### Task 4.2 — Employee directory polish (ADM-02)

```
Polish the /admin/employees directory built in Task 2.1 to satisfy ADM-02:
- Add search by name/email, filter by department/designation/status
- Add CSV export of the current filtered result set
- Ensure the search/filter query against the database is indexed and returns
  results in under 1 second for up to 1,000 employee records (add a seed script
  generating 1,000 fake employees via Faker to test this)
```

---

## Phase 5 — Hardening: Tests, Security, QA (Week 10-11)

### Task 5.1 — Backend test coverage pass

```
Review the FastAPI backend across all modules (auth, employees, leave, attendance,
payslips, documents, admin) and identify gaps in Pytest coverage. For each module,
ensure tests exist for:
- Happy path (successful request, correct response shape)
- Authorization boundary (wrong role gets 403, accessing another employee's data
  gets 403/404)
- Validation failure (malformed/missing required fields return 422 with clear errors)
- At least one business-rule edge case specific to that module (e.g. overlapping
  leave, duplicate check-in, payslip download by non-owner)

Write any missing tests and report a summary of coverage by module.
```

### Task 5.2 — Security review

```
Perform a security review of the ESS Portal backend and report findings as a
markdown checklist at /docs/security-review.md, covering:
- Confirm every non-public endpoint has an explicit role/ownership check (no
  endpoint relies only on frontend route guards)
- Confirm passwords are hashed with bcrypt/argon2 and never logged or returned
  in any API response
- Confirm JWT secrets, DB credentials, and S3 keys are read from environment
  variables only, never hardcoded
- Confirm payslip/document download URLs are signed and time-limited, not
  permanent public links
- Confirm rate limiting exists on /auth/login and /auth/forgot-password
- Confirm Pydantic schemas reject unexpected/extra fields on all write endpoints
- List any findings as Fix/Accepted-risk with justification, and fix anything
  marked "Fix" before deployment
```

### Task 5.3 — Responsive & accessibility QA

```
Audit the Next.js frontend across desktop (1280px+), tablet (768px), and mobile
(375px) breakpoints for these core flows: login, dashboard, apply leave, check-in/
check-out, view payslip, admin employee directory.

For each flow and breakpoint, check and fix:
- No horizontal overflow or broken layout
- Tap targets on mobile are at least 44px
- Color contrast meets WCAG 2.1 AA for text and status badges
- All interactive elements are keyboard-reachable and have visible focus states
- Loading, empty, and error states are present (not blank screens) on every
  data-driven page

Report fixes made as a short changelog.
```

---

## Phase 6 — Deployment & Demo (Week 12)

### Task 6.1 — Production deployment

```
Prepare and execute production deployment of the ESS Portal:
- Frontend: deploy /frontend to Vercel, set production environment variables
  (API base URL, etc.)
- Backend: deploy /backend (FastAPI) to Render or Railway, set production
  environment variables (DATABASE_URL, JWT secrets, S3 credentials, FRONTEND_URL
  for CORS)
- Database: provision a managed PostgreSQL instance, run Prisma migrations
  against it (`prisma migrate deploy`)
- Confirm CORS, cookie domain/secure settings, and HTTPS are correctly configured
  end-to-end between the deployed frontend and backend
- Smoke-test all core flows against the live deployment: login, apply leave,
  approve leave, check-in/out, download a payslip, admin employee directory
```

### Task 6.2 — Demo data seeding

```
Write a seed script (Python or Prisma seed) that populates the production or a
dedicated demo database with realistic sample data for presentation purposes:
- 1 HR_ADMIN account, 3-4 MANAGER accounts, ~25 EMPLOYEE accounts across 3-4
  departments, with realistic names, designations, and joining dates
- Leave balances pre-allocated per employee across 3 leave types, with a mix of
  PENDING, APPROVED, and REJECTED leave requests in history
- 1-2 months of attendance history per employee with a realistic mix of present/
  late/absent days, including a few pending regularization requests
- 2-3 published payslips per employee
- A couple of org-wide documents and a few personal documents per employee

Provide login credentials for one account of each role for the demo, printed at
the end of the seed script run.
```

### Task 6.3 — Final report & demo script alignment

```
Cross-check the deployed application against every "Must" and "Should" priority
requirement in the ESS Portal PRD (Sections 6.1-6.7) and produce a requirement
traceability table at /docs/traceability.md with columns: Requirement ID,
Requirement, Status (Implemented/Partial/Not Implemented), Where to see it in
the demo (page/flow). Flag any Must-priority requirement not fully implemented
so it can be prioritized before submission.

Then draft a 10-minute demo script at /docs/demo-script.md walking through:
login as employee → apply leave → login as manager → approve leave → login as
employee → check in/out → view payslip → login as HR_ADMIN → admin dashboard →
employee directory → audit log, ending with a 1-minute architecture recap
referencing the PRD's system architecture diagram.
```

---

## Quick Reference: Phase Summary

| Phase | Focus | Weeks |
|---|---|---|
| 0 | Planning, repo setup, ER diagram, API contract | 1-2 |
| 1 | Prisma schema, FastAPI skeleton, auth/RBAC, Next.js shell | 3-4 |
| 2 | Profile, Leave, Attendance modules | 5-7 |
| 3 | Payslips, Documents, Notifications | 8-9 |
| 4 | HR Admin console, audit log | 9-10 |
| 5 | Test coverage, security review, responsive/a11y QA | 10-11 |
| 6 | Deployment, demo data, traceability & demo script | 12 |
