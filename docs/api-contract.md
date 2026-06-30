# ESS Portal — API Contract (Draft)

All endpoints are versioned under `/api/v1`. Source: PRD Section 11 (API
Design Overview) plus the per-module endpoint lists in
`ESS_Portal_Task_Prompts.md` (Phases 1-4), since PRD Section 11 itself only
lists a representative subset. This document is the implementation source of
truth for those endpoints going forward — deviations should update this file.

**Conventions used below:**
- `Auth` column: `Public`, `Employee` (any authenticated role), `Manager/HR`,
  or `HR Admin`.
- All authenticated requests send `Authorization: Bearer <access_token>`.
- All timestamps are ISO 8601 UTC. Dates are `YYYY-MM-DD`.
- Standard error shape unless noted otherwise:
  ```json
  { "detail": "Human-readable error message" }
  ```
- `id` fields are strings (cuid/uuid per Task 1.1).
- Endpoints marked **(inferred)** are not explicitly named in the PRD/task
  docs but are structurally required by a requirement ID — implementation
  defaults, not business-behavior decisions.

---

## Auth

| Method & Path | Auth | Description |
|---|---|---|
| `POST /api/v1/auth/login` | Public | Authenticate, issue access + refresh tokens |
| `POST /api/v1/auth/refresh` | Refresh token (cookie) | Rotate refresh token, issue new access token |
| `POST /api/v1/auth/logout` **(inferred)** | Employee | Invalidate the current refresh token/cookie |
| `POST /api/v1/auth/forgot-password` | Public | Request a password reset email |
| `POST /api/v1/auth/reset-password` | Public (token in body) | Reset password using a valid reset token |
| `POST /api/v1/auth/change-password` **(inferred)** | Employee | Change password; required first call when `must_change_password=true` |

### POST /api/v1/auth/login
Request:
```json
{ "email": "string", "password": "string" }
```
Response `200`:
```json
{
  "access_token": "string",
  "token_type": "bearer",
  "expires_in": 900,
  "must_change_password": false,
  "employee": { "id": "string", "name": "string", "email": "string", "role": "EMPLOYEE" }
}
```
Sets an `httpOnly`, `Secure`, `SameSite=Lax` `refresh_token` cookie.
Errors: `401` invalid credentials (generic message); `423` account locked.

### POST /api/v1/auth/refresh
Request: none (refresh token read from cookie).
Response `200`: same shape as login's token fields. Rotates the refresh cookie.
Errors: `401` invalid/expired refresh token.

### POST /api/v1/auth/logout
Response `204`. Clears the refresh cookie.

### POST /api/v1/auth/forgot-password
Request:
```json
{ "email": "string" }
```
Response `200` (always, to avoid email enumeration):
```json
{ "message": "If that email exists, a reset link has been sent." }
```

### POST /api/v1/auth/reset-password
Request:
```json
{ "token": "string", "new_password": "string" }
```
Response `200`:
```json
{ "message": "Password updated successfully." }
```
Errors: `400` invalid/expired/used token.

### POST /api/v1/auth/change-password
Request:
```json
{ "current_password": "string", "new_password": "string" }
```
Response `200`:
```json
{ "message": "Password updated successfully." }
```
Errors: `400` new password equals default/current password; `401` wrong current password.

---

## Employees

| Method & Path | Auth | Description |
|---|---|---|
| `GET /api/v1/employees/me` | Employee | Fetch own profile |
| `PATCH /api/v1/employees/me` | Employee | Update own editable personal fields |
| `POST /api/v1/employees/me/photo` | Employee | Upload/replace profile photo |
| `GET /api/v1/admin/employees` | HR Admin | List/search/filter employees |
| `GET /api/v1/admin/employees/export` | HR Admin | CSV export of filtered employee list (ADM-02) |
| `POST /api/v1/admin/employees` | HR Admin | Create an employee record |
| `PATCH /api/v1/admin/employees/{id}` | HR Admin | Update any employee field, incl. employment fields |
| `POST /api/v1/admin/employees/{id}/deactivate` | HR Admin | Deactivate an employee (blocks login) |

### GET /api/v1/employees/me
Response `200`:
```json
{
  "id": "string", "employee_code": "string", "name": "string", "email": "string",
  "role": "EMPLOYEE", "department": { "id": "string", "name": "string" },
  "manager": { "id": "string", "name": "string" },
  "designation": "string", "joining_date": "2024-01-15", "status": "ACTIVE",
  "phone": "string", "address": "string",
  "emergency_contact_name": "string", "emergency_contact_phone": "string",
  "photo_url": "string", "bank_account_no": "string", "bank_ifsc": "string"
}
```

### PATCH /api/v1/employees/me
Request (only these fields accepted; any others → `403`):
```json
{ "phone": "string", "address": "string", "emergency_contact_name": "string", "emergency_contact_phone": "string" }
```
Response `200`: updated profile (same shape as GET).
Errors: `403` if request body includes `designation`, `department_id`, `manager_id`, or `joining_date`.

### POST /api/v1/employees/me/photo
Request: `multipart/form-data`, field `file` (JPG/PNG, ≤2MB).
Response `200`:
```json
{ "photo_url": "string" }
```
Errors: `400` wrong file type or over size limit.

### GET /api/v1/admin/employees
Query params: `search`, `department_id`, `designation`, `status`, `page`, `page_size`.
Response `200`:
```json
{ "items": [ { "id": "string", "name": "string", "email": "string", "department": "string", "designation": "string", "status": "ACTIVE" } ], "total": 0, "page": 1, "page_size": 20 }
```

### GET /api/v1/admin/employees/export
Same query params as list. Response `200`: `text/csv` file stream.

### POST /api/v1/admin/employees
Request:
```json
{ "employee_code": "string", "name": "string", "email": "string", "role": "EMPLOYEE", "department_id": "string", "manager_id": "string", "designation": "string", "joining_date": "2026-06-30", "temporary_password": "string" }
```
Response `201`: created employee (sets `must_change_password=true`).

### PATCH /api/v1/admin/employees/{id}
Request: any subset of employee fields (incl. `role`, `department_id`, `manager_id`, `designation`, `joining_date`).
Response `200`: updated employee. Writes an `AuditLog` entry if `role` changes.

### POST /api/v1/admin/employees/{id}/deactivate
Response `200`:
```json
{ "id": "string", "status": "DEACTIVATED" }
```
Writes an `AuditLog` entry.

---

## Leave

| Method & Path | Auth | Description |
|---|---|---|
| `GET /api/v1/leave/balance` | Employee | Balance per leave type for the logged-in employee |
| `POST /api/v1/leave/requests` | Employee | Apply for leave |
| `DELETE /api/v1/leave/requests/{id}` | Employee (owner) | Cancel a pending/future-approved request |
| `GET /api/v1/leave/requests` | Employee | Own leave history |
| `GET /api/v1/leave/approvals` | Manager/HR | Pending requests where caller is the approver |
| `PATCH /api/v1/leave/requests/{id}/decision` | Manager/HR | Approve/reject a request |
| `GET /api/v1/leave/calendar` | Employee | Team-wide approved leave for a date range |
| `GET /api/v1/admin/leave-types` | HR Admin | List leave types and policy |
| `POST /api/v1/admin/leave-types` **(inferred)** | HR Admin | Create a leave type |
| `PATCH /api/v1/admin/leave-types/{id}` | HR Admin | Update `annual_quota` / `carry_forward_allowed` |

### GET /api/v1/leave/balance
Response `200`:
```json
[ { "leave_type": { "id": "string", "name": "Casual" }, "year": 2026, "allocated": 12, "used": 3, "remaining": 9 } ]
```

### POST /api/v1/leave/requests
Request:
```json
{ "leave_type_id": "string", "start_date": "2026-07-10", "end_date": "2026-07-12", "reason": "string" }
```
Response `201`:
```json
{ "id": "string", "status": "PENDING", "days_count": 3, "start_date": "2026-07-10", "end_date": "2026-07-12", "leave_type": { "id": "string", "name": "Casual" } }
```
Errors: `409` overlapping request; `422` requested days exceed remaining balance.

### DELETE /api/v1/leave/requests/{id}
Response `204`. Restores balance if request was `APPROVED`.
Errors: `403` not the owner; `409` request already started/past and not cancellable.

### GET /api/v1/leave/requests
Query params: `status`, `year`, `page`, `page_size`.
Response `200`: paginated list, same item shape as POST response plus `reason`, `approver`.

### GET /api/v1/leave/approvals
Response `200`: paginated list of `PENDING` requests for direct reports, including `employee` summary.

### PATCH /api/v1/leave/requests/{id}/decision
Request:
```json
{ "decision": "APPROVED", "comment": "string" }
```
Response `200`: updated request. Inserts a `Notification` for the employee.
Errors: `403` caller is not the assigned approver/HR Admin.

### GET /api/v1/leave/calendar
Query params: `from`, `to`.
Response `200`:
```json
[ { "employee": { "id": "string", "name": "string" }, "start_date": "2026-07-10", "end_date": "2026-07-12", "leave_type": "Casual" } ]
```
`reason` field omitted unless caller is the owner or their manager/HR Admin.

### GET /api/v1/admin/leave-types
Response `200`:
```json
[ { "id": "string", "name": "Casual", "annual_quota": 12, "carry_forward_allowed": false } ]
```

### POST /api/v1/admin/leave-types
Request: `{ "name": "string", "annual_quota": 12, "carry_forward_allowed": false }`.
Response `201`: created leave type.

### PATCH /api/v1/admin/leave-types/{id}
Request: subset of `{ "annual_quota": 12, "carry_forward_allowed": false }`.
Response `200`: updated leave type. Applies to future calculations only (ADM-03).

---

## Attendance

| Method & Path | Auth | Description |
|---|---|---|
| `POST /api/v1/attendance/check-in` | Employee | Record today's check-in |
| `POST /api/v1/attendance/check-out` | Employee | Record today's check-out |
| `GET /api/v1/attendance/me` | Employee | Daily records + monthly summary |
| `POST /api/v1/attendance/regularize` | Employee | Submit a regularization request |
| `GET /api/v1/attendance/exceptions` | Manager/HR | Team late/absent/pending-regularization records |
| `PATCH /api/v1/attendance/regularize/{id}/decision` | Manager/HR | Approve/reject regularization |
| `GET /api/v1/admin/attendance/shift-config` **(inferred)** | HR Admin | Read configured shift start time + late threshold |
| `PATCH /api/v1/admin/attendance/shift-config` **(inferred)** | HR Admin | Update shift start time + late threshold (ATT-05) |

### POST /api/v1/attendance/check-in
Response `201`:
```json
{ "id": "string", "date": "2026-06-30", "check_in": "2026-06-30T09:02:00Z", "status": "PRESENT" }
```
Errors: `409` already checked in today.

### POST /api/v1/attendance/check-out
Response `200`:
```json
{ "id": "string", "date": "2026-06-30", "check_in": "2026-06-30T09:02:00Z", "check_out": "2026-06-30T18:05:00Z", "status": "PRESENT" }
```
Errors: `409` no check-in recorded for today.

### GET /api/v1/attendance/me
Query params: `month` (`YYYY-MM`).
Response `200`:
```json
{ "days": [ { "date": "2026-06-01", "check_in": "...", "check_out": "...", "status": "PRESENT" } ], "summary": { "present": 20, "absent": 1, "late": 2, "half_day": 0 } }
```

### POST /api/v1/attendance/regularize
Request:
```json
{ "attendance_id": "string", "reason": "string" }
```
Response `201`:
```json
{ "id": "string", "attendance_id": "string", "status": "PENDING", "reason": "string" }
```

### GET /api/v1/attendance/exceptions
Query params: `from`, `to`, `employee_id`.
Response `200`: list of `{ attendance/regularization records with employee summary }`.

### PATCH /api/v1/attendance/regularize/{id}/decision
Request:
```json
{ "decision": "APPROVED", "comment": "string" }
```
Response `200`: updated regularization request. Inserts a `Notification`.

### GET / PATCH /api/v1/admin/attendance/shift-config
Response/Request body:
```json
{ "shift_start": "09:00", "late_threshold_minutes": 15, "half_day_threshold_hours": 4 }
```

---

## Payslips

| Method & Path | Auth | Description |
|---|---|---|
| `POST /api/v1/admin/payslips/bulk-upload` | HR Admin | Bulk-create payslips for a pay period, generate PDFs |
| `GET /api/v1/payslips` | Employee | Own payslip list |
| `GET /api/v1/payslips/{id}/download` | Employee (owner) / HR Admin | Signed, short-lived download URL |

### POST /api/v1/admin/payslips/bulk-upload
Request: `multipart/form-data` CSV upload, or JSON:
```json
{ "pay_period": "2026-06", "rows": [ { "employee_id": "string", "gross": 50000, "deductions": 5000, "net_pay": 45000 } ] }
```
Response `201`:
```json
{ "pay_period": "2026-06", "created_count": 25, "payslip_ids": ["string"] }
```
Errors: `422` with per-row validation detail if any `employee_id` doesn't resolve — no rows committed (all-or-nothing).

### GET /api/v1/payslips
Query params: `year`.
Response `200`:
```json
[ { "id": "string", "pay_period": "2026-06", "net_pay": 45000, "published_at": "2026-07-01T00:00:00Z" } ]
```

### GET /api/v1/payslips/{id}/download
Response `200`:
```json
{ "url": "string", "expires_at": "2026-06-30T13:00:00Z" }
```
Errors: `403` payslip belongs to a different employee (unless caller is HR Admin).

---

## Documents

| Method & Path | Auth | Description |
|---|---|---|
| `POST /api/v1/documents` | Employee / HR Admin | Upload a document |
| `GET /api/v1/documents` | Employee | List documents visible to the caller |
| `GET /api/v1/documents/{id}/download` | Employee (owner/visible) / HR Admin | Signed download URL |
| `DELETE /api/v1/documents/{id}` | Uploader / HR Admin | Delete a document |

### POST /api/v1/documents
Request: `multipart/form-data` — `file` (PDF/JPG/PNG, ≤5MB), `type` (string), `employee_id` (optional, HR Admin only; omit ⇒ `ORG_WIDE`, requires HR Admin role).
Response `201`:
```json
{ "id": "string", "type": "string", "file_url": "string", "visibility": "PRIVATE", "uploaded_by": "string" }
```
Errors: `400` wrong file type/size; `403` non-HR-Admin attempting org-wide upload.

### GET /api/v1/documents
Response `200`: own uploads + HR-issued docs scoped to caller + all `ORG_WIDE` docs.

### GET /api/v1/documents/{id}/download
Response `200`: `{ "url": "string", "expires_at": "..." }`.
Errors: `403` private document not visible to caller.

### DELETE /api/v1/documents/{id}
Response `204`. Errors: `403` caller is neither uploader nor HR Admin.

---

## Notifications

| Method & Path | Auth | Description |
|---|---|---|
| `GET /api/v1/notifications` | Employee | List own notifications, most recent first |
| `PATCH /api/v1/notifications/{id}/read` | Employee (owner) | Mark one as read |
| `PATCH /api/v1/notifications/read-all` | Employee | Mark all as read |

### GET /api/v1/notifications
Response `200`:
```json
[ { "id": "string", "type": "LEAVE_DECISION", "message": "string", "read_at": null, "created_at": "..." } ]
```

### PATCH /api/v1/notifications/{id}/read
Response `200`: updated notification.

### PATCH /api/v1/notifications/read-all
Response `200`: `{ "updated_count": 5 }`.

---

## Admin

| Method & Path | Auth | Description |
|---|---|---|
| `GET /api/v1/admin/dashboard` | HR Admin | Org-wide KPIs |
| `GET /api/v1/admin/audit-log` | HR Admin | Paginated, filterable audit log |

### GET /api/v1/admin/dashboard
Response `200`:
```json
{ "total_headcount": 30, "active_count": 28, "deactivated_count": 2, "pending_leave_approvals": 4, "pending_regularizations": 2, "todays_attendance_percent": 92.5 }
```

### GET /api/v1/admin/audit-log
Query params: `entity`, `from`, `to`, `page`, `page_size`.
Response `200`:
```json
{ "items": [ { "id": "string", "actor": { "id": "string", "name": "string" }, "action": "string", "entity": "string", "entity_id": "string", "timestamp": "...", "metadata": {} } ], "total": 0, "page": 1, "page_size": 20 }
```

---

## Cross-cutting error shapes

| Status | Meaning | Used by |
|---|---|---|
| `401` | Missing/invalid/expired access token | All authenticated endpoints |
| `403` | Authenticated but role/ownership check fails | Role- and ownership-scoped endpoints |
| `404` | Resource not found (or hidden for privacy — see Documents/Payslips) | Any `{id}` endpoint |
| `409` | Conflict with current state (duplicate check-in, overlapping leave) | Leave, Attendance |
| `422` | Pydantic validation failure (also used for business-rule violations like balance-exceeded) | All write endpoints |
| `423` | Account locked | `/auth/login` |
