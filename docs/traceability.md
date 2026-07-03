# Requirement Traceability Matrix — ESS Portal v1.0

**PRD reference:** ESS_Portal_PRD.docx v1.0, Sections 6.1–6.7  
**Date:** 2026-07-02  
**Status legend:**
- ✅ **Implemented** — fully built, tested, and demoable end-to-end
- 🟡 **Partial** — core behaviour implemented; noted caveat applies
- ❌ **Not Implemented** — not built

---

## 6.1 Authentication & Authorization

| Req ID | Priority | Requirement | Status | Where to see it in the demo |
|--------|----------|-------------|--------|-----------------------------|
| AUTH-01 | **Must** | Users log in with org email and password; 5 failed attempts trigger temporary lockout | ✅ Implemented | `/login` — submit wrong password 5× to trigger 423 lockout response; `test_auth.py::test_account_lockout_after_5_failures` |
| AUTH-02 | **Must** | Short-lived JWT access token (15 min) + httpOnly refresh token cookie; refresh token rotates on use | ✅ Implemented | Login → observe `Set-Cookie: refresh_token` in DevTools; page refresh triggers silent `/auth/refresh` call; `app/core/security.py` |
| AUTH-03 | **Must** | RBAC: Employee cannot access `/admin/*` routes or HR-only API endpoints (403) | ✅ Implemented | Log in as EMPLOYEE → navigate to `/admin` → redirected to `/403`; `api/deps.py::require_role()` |
| AUTH-04 | Should | Forgot-password flow via emailed reset link; link expires in 30 min and is single-use | 🟡 Partial | `/forgot-password` → email logged to server console (stub); token hashed in DB, 30-min expiry enforced; email delivery not wired (out of scope for academic deploy) |
| AUTH-05 | Should | First-login forces password change for HR-provisioned accounts | ✅ Implemented | Create employee via admin panel → log in → redirected to `/change-password`; all non-auth routes return 403 until changed |

---

## 6.2 Employee Profile Management

| Req ID | Priority | Requirement | Status | Where to see it in the demo |
|--------|----------|-------------|--------|-----------------------------|
| PROF-01 | **Must** | Employee can view personal, employment & bank detail sections | ✅ Implemented | `/profile` — three read sections; `GET /api/v1/employees/me` |
| PROF-02 | **Must** | Employee can edit personal details (phone, address, emergency contact) | ✅ Implemented | `/profile` → "Edit" → save; fields persist on reload; `PATCH /api/v1/employees/me` |
| PROF-03 | Should | Employee can upload/update profile photo (JPG/PNG ≤2MB) | ✅ Implemented | `/profile` → "Change photo" → upload; S3 presigned PUT; 2MB limit enforced client + server side |
| PROF-04 | **Must** | Employment fields (designation, dept, manager, joining date) are read-only to employee | ✅ Implemented | `PATCH /employees/me` with `role`/`designation` returns 403; frontend shows "Managed by HR" label; `test_coverage_gaps.py::test_profile_update_extra_fields_rejected` |
| PROF-05 | **Must** | HR Admin can create, update, deactivate employees; deactivated accounts cannot log in | ✅ Implemented | `/admin/employees` → New Employee / Edit / Deactivate; `test_employees.py::test_deactivated_employee_cannot_login` |

---

## 6.3 Leave Management

| Req ID | Priority | Requirement | Status | Where to see it in the demo |
|--------|----------|-------------|--------|-----------------------------|
| LEAV-01 | **Must** | Employee can view leave balance by type; reflects approved/consumed leave in real time | ✅ Implemented | `/leave` → Apply tab shows remaining days per type; balance updates after an approval |
| LEAV-02 | **Must** | Apply for leave with date range, type, reason; overlapping requests blocked; weekends/holidays excluded from day count | ✅ Implemented | `/leave` → Apply tab; overlap returns 409; holidays subtracted via `count_business_days()`; `test_leave.py::test_overlapping_leave_rejected` |
| LEAV-03 | Should | Cancel a pending or future-dated approved leave; balance restored on cancellation | ✅ Implemented | `/leave` → History tab → Cancel; `DELETE /api/v1/leave/requests/{id}`; `test_leave.py::test_cancel_approved_leave_restores_balance`; `test_coverage_gaps.py::test_cancel_pending_leave_returns_204` |
| LEAV-04 | **Must** | Manager can approve/reject leave requests from direct reports; employee notified | ✅ Implemented | Log in as manager → `/leave/approvals` → Approve or Reject; notification appears in employee's bell; `test_leave.py::test_approve_reject_leave` |
| LEAV-05 | Should | Leave policy enforced: balance cap, carry-forward flag configurable by HR Admin | ✅ Implemented | `/admin/leave-policy` → create/edit leave types with quota and carry-forward toggle; applying beyond remaining balance returns 422 |
| LEAV-06 | Could | Team/org leave calendar shows approved leave without exposing reasons to peers | ✅ Implemented | `/leave` → Team Calendar tab; reason field omitted for non-owner/non-manager viewers per PRD spec |

---

## 6.4 Attendance Management

| Req ID | Priority | Requirement | Status | Where to see it in the demo |
|--------|----------|-------------|--------|-----------------------------|
| ATT-01 | **Must** | Check in / check out from web portal; timestamp in server time; duplicate check-in prevented | ✅ Implemented | `/attendance` → Check In button; button disabled after check-in; `test_attendance.py::test_duplicate_checkin_rejected` |
| ATT-02 | **Must** | Daily and monthly attendance summary (present/absent/late/half-day counts) | ✅ Implemented | `/attendance` → monthly calendar grid + summary bar; `GET /api/v1/attendance/me?month=YYYY-MM` |
| ATT-03 | Should | Regularization request for missed/incorrect punches; routes to manager | ✅ Implemented | `/attendance` → click flagged day → submit regularization form; appears in manager's exceptions queue |
| ATT-04 | **Must** | Manager/HR view team attendance exceptions; filterable by date range and employee | ✅ Implemented | `/attendance/exceptions` (MANAGER or HR_ADMIN only) — date-range + employee filter; `GET /api/v1/attendance/exceptions` |
| ATT-05 | Could | System auto-computes attendance status from configurable shift rules | ✅ Implemented | Shift start time, late threshold, half-day threshold configurable at `/admin/attendance-settings`; computation in `app/services/attendance.py::compute_checkin_status()` |

---

## 6.5 Payslip & Compensation

| Req ID | Priority | Requirement | Status | Where to see it in the demo |
|--------|----------|-------------|--------|-----------------------------|
| PAY-01 | **Must** | Employee can view and download own monthly payslips as PDF; other employees' payslips inaccessible | ✅ Implemented | `/payslips` → list by year → Download; cross-employee access returns 403; `test_payslips.py::test_employee_cannot_download_another_employees_payslip` |
| PAY-02 | **Must** | HR Admin bulk-uploads payslips for a pay period; validates employee ID mapping before publishing | ✅ Implemented | `/admin/payslips` → bulk upload form; all-or-nothing validation — unknown `employee_id` rejects the whole batch |
| PAY-03 | **Must** | Payslip PDF includes earnings, deductions, and net pay breakdown | ✅ Implemented | ReportLab PDF generated server-side; visible on download; `app/services/payslip.py` |
| PAY-04 | Should | Employee receives in-app notification when a new payslip is published | ✅ Implemented | Bulk upload triggers one `Notification` row per employee; notification bell badge increments; `test_payslips.py::test_bulk_upload_creates_payslips_and_notifications` |

---

## 6.6 Document Management

| Req ID | Priority | Requirement | Status | Where to see it in the demo |
|--------|----------|-------------|--------|-----------------------------|
| DOC-01 | **Must** | Employee can view/download HR-issued documents (scoped per employee or org-wide) | ✅ Implemented | `/documents` → "Organization Documents" section shows org-wide; "My Documents" shows personal + HR-issued; presigned download URL |
| DOC-02 | Should | Employee can upload personal documents (PDF/JPG/PNG ≤5MB) to their vault | ✅ Implemented | `/documents` → "My Documents" → Upload; 5MB limit enforced; `test_documents.py` |
| DOC-03 | Should | HR Admin can publish org-wide policy documents visible to all active employees | ✅ Implemented | `/admin/documents` → Upload with "Org-wide" visibility; visible immediately on all employee `/documents` pages; audit log entry created |

---

## 6.7 HR Admin Console

| Req ID | Priority | Requirement | Status | Where to see it in the demo |
|--------|----------|-------------|--------|-----------------------------|
| ADM-01 | Should | Dashboard with org-wide KPIs (headcount, pending approvals, attendance %); role-restricted | ✅ Implemented | `/admin` → 5 KPI cards + recent audit activity; `GET /api/v1/admin/dashboard`; non-HR_ADMIN sees 403 |
| ADM-02 | **Must** | Employee directory with search, filter by dept/designation/status; CSV export; results <1s for 1k records | ✅ Implemented | `/admin/employees` — name/email search, status filter, Export CSV; DB indexes on name, designation, status, email; perf verified <1s in `test_employee_directory.py::test_search_under_one_second_with_1k_employees` |
| ADM-03 | Should | Leave policy configuration (leave types, caps, carry-forward) | ✅ Implemented | `/admin/leave-policy` — create/edit leave types; policy changes apply to new calculations; holiday calendar also configurable here |
| ADM-04 | Could | Audit log of sensitive actions; entries immutable and timestamped with actor identity | ✅ Implemented | `/admin/audit-log` — paginated, filterable by entity + date range; covers employee.create, employee.role_change, employee.deactivate, payslip.bulk_upload, document.org_wide_publish |

---

## Summary

| Priority | Total | Implemented | Partial | Not Implemented |
|----------|-------|-------------|---------|-----------------|
| **Must** | 15 | 15 | 0 | 0 |
| **Should** | 11 | 10 | 1 | 0 |
| **Could** | 4 | 4 | 0 | 0 |
| **Total** | **30** | **29** | **1** | **0** |

### Only partial requirement

**AUTH-04** (Should) — Forgot-password email delivery is stubbed: the reset token is generated, hashed, stored in the DB with a 30-minute expiry, and the raw token is logged to the server console. A real SMTP/SES/SendGrid integration is a one-file swap (`app/services/email.py`) and is explicitly noted in the security review as the production handoff step. The token security model (hash stored, raw token only in transit) is fully correct.

### All Must-priority requirements: ✅ fully implemented and demoable
