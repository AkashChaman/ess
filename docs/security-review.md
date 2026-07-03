# Security Review — ESS Portal v1.0

**Date:** 2026-07-02  
**Scope:** backend FastAPI + frontend Next.js  
**Reviewer:** Task 5.2 automated review

---

## 1. Authentication & Session Management

### 1.1 Password hashing — PASS
`bcrypt` with per-call `bcrypt.gensalt()` is used in `app/core/security.py`. Work factor defaults to 12. Raw passwords are never logged or stored.

### 1.2 JWT token storage — PASS
Access tokens are held in a module-level in-memory variable (`frontend/lib/token-store.ts`). They never touch `localStorage`, `sessionStorage`, or cookies. A page refresh re-hydrates via `POST /auth/refresh` using the httpOnly refresh cookie. This eliminates the XSS token-theft vector.

### 1.3 Refresh token cookie — PASS
Set with `httponly=True`, `samesite="lax"`. `secure` flag is driven by `settings.cookie_secure` (should be `True` in production, configure in deployment env). SameSite=Lax blocks CSRF-triggered refreshes from cross-site form submits while allowing normal navigation.

### 1.4 Token secrets — PASS
`jwt_secret` and `jwt_refresh_secret` are loaded from environment variables via `pydantic-settings` (`app/core/config.py`). They have no defaults — the app refuses to start without them. Separate secrets for access and refresh tokens mean a leaked access-token signing key doesn't compromise refresh token verification.

### 1.5 Token type enforcement — PASS
`decode_token()` checks `payload["type"]` against the expected `TokenType` literal. An access token cannot be submitted as a refresh token to trigger a new session.

### 1.6 Token uniqueness — PASS
Every issued token carries a `jti` claim (`secrets.token_urlsafe(16)`) giving each token a unique identity even when two tokens are issued within the same second.

### 1.7 Account lockout — PASS
After `settings.failed_login_lockout_threshold` (default 5) consecutive failures the account is locked for `failed_login_lockout_minutes` (default 15). Counter resets on success and on password reset.

### 1.8 Password reset token security — PASS
`generate_password_reset_token()` returns a `secrets.token_urlsafe(32)` raw token; only its SHA-256 hash is persisted. A database dump does not yield usable reset tokens.

### 1.9 must_change_password gate — PASS
`get_current_active_employee` raises HTTP 403 if `must_change_password=True`. All business-logic routes depend on this (not the bare `get_current_employee`). The change-password endpoint itself uses the bare dependency so the gate can be cleared.

### 1.10 Email enumeration resistance — PASS
`POST /auth/forgot-password` always returns the same 200 response body regardless of whether the email is registered (`test_forgot_password_always_returns_200`).

---

## 2. Authorization

### 2.1 Role-gated endpoints — PASS
`require_role(*roles)` in `app/api/deps.py` wraps `get_current_active_employee` and raises HTTP 403 when the caller's role is not in the allowed set. All HR_ADMIN-only routes use `Depends(require_role(Role.HR_ADMIN))`; manager-visible routes use `Depends(require_role(Role.MANAGER, Role.HR_ADMIN))`.

### 2.2 Cross-employee data access — PASS
Every read/download/delete endpoint that touches a specific employee's record enforces ownership:
- Payslip download: 403 if `payslip.employee_id != caller.id` and caller is not HR_ADMIN.
- Document download: `_can_see()` guard — 403 (not 404) returned to avoid confirming existence to unauthorized callers.
- Leave request cancel: 403/404 if request does not belong to caller.
- Attendance regularization: own-only filter applied at query level.

### 2.3 Self-service field escalation — PASS (fixed in Task 5.1)
`PATCH /employees/me` checks the request body keys against `_EMPLOYMENT_FIELDS = {"designation", "department_id", "manager_id", "joining_date", "role", "status", "employee_code"}` before applying any update. Attempting to set `role` or `status` returns HTTP 403. Test: `test_profile_update_extra_fields_rejected`.

### 2.4 Sensitive fields excluded from responses — PASS
`EmployeeProfileRead` and `EmployeeListItem` schemas omit `password_hash`, `failed_login_attempts`, `locked_until`, `password_reset_token`, and `password_reset_expires_at`. The exclusion is explicit (field-by-field inclusion in the schema) rather than relying on `exclude` at serialization time.

---

## 3. Input Validation

### 3.1 Pydantic validation on all inputs — PASS
All request bodies are typed Pydantic models. FastAPI's `RequestValidationError` handler returns HTTP 422 with field-level errors. Tested by: `test_create_employee_missing_required_fields_returns_422`, `test_apply_leave_missing_required_fields_returns_422`, `test_bulk_upload_missing_required_fields_returns_422`.

### 3.2 Extra fields on request schemas — PARTIAL / ACCEPTED-RISK
`EmployeeProfileUpdate` has `model_config = {"extra": "allow"}` but the route explicitly whitelists which fields it applies via `body.model_dump(include={...})`. Extra keys in the request are silently dropped at the DB-update level. The employment-field guard fires first for the sensitive keys. This is safe but slightly misleading — the schema comment says `extra="forbid"` is what blocks those keys, but it's actually the guard in the route handler.  
**Recommendation:** Change `extra` to `"forbid"` and move `role`, `status`, `employee_code` into a custom `model_validator` that raises `ValueError` to get a clean 422. The current guard returning 403 for those fields is intentional per the PRD (it signals a policy boundary, not a validation error), so retain the guard in the route for employment fields, and use `extra="forbid"` for truly unknown keys.

### 3.3 SQL injection — PASS
All database queries use SQLAlchemy ORM or parameterized `select()` / `update()` expressions. No raw SQL string interpolation found in any API handler or service.

### 3.4 File upload — PASS
Document upload enforces a 5 MB limit (`test_upload_oversized_file_returns_400`). File content is streamed directly to S3 without execution. Content-type is taken from the upload metadata but not trusted for access-control decisions.

---

## 4. Secrets & Sensitive Data in Transit

### 4.1 S3 object keys never exposed in list responses — PASS
`DocumentListItem` and `PayslipListItem` schemas omit the raw S3 key (`file_url`). Download endpoints call `generate_presigned_url(key)` at request time and return the time-limited URL in the response body.

### 4.2 Presigned URL lifetime — PASS
Both payslip and document presigned URLs expire after 300 seconds (5 minutes) via `PAYSLIP_PRESIGN_SECONDS`. The `expires_at` timestamp is returned to the client so it can request a fresh URL rather than caching indefinitely.

### 4.3 S3 objects are private — PASS
`put_object` calls in `upload_payslip_pdf` and the document upload service do not set a public ACL. Objects are readable only via presigned URLs generated server-side after authorization is verified.

---

## 5. CORS

### 5.1 Origin whitelist — PASS
`CORSMiddleware` is configured with `allow_origins=[settings.frontend_url]` (a single origin from env). Wildcard origins are not used. `allow_credentials=True` is safe here because the origin is explicitly whitelisted.

---

## 6. Rate Limiting

### 6.1 No network-layer rate limiting — ACCEPTED-RISK
There is no per-IP or per-user rate limiter on the FastAPI application itself (e.g. `slowapi`). Brute-force protection at the application level is provided by the account lockout mechanism (finding 1.7). In production this should be supplemented by a reverse-proxy or API gateway rate limit (e.g. nginx `limit_req`, AWS API Gateway throttling) to prevent lockout-cycling and enumeration of valid accounts via timing differences in the pre-lockout path.

---

## 7. Audit Logging

### 7.1 HR admin actions are audited — PASS
Employee create/update/deactivate, payslip bulk-upload, and org-wide document publishes write rows to `AuditLog` with actor, entity type, entity ID, action, and optional metadata JSON. The audit log is append-only (no delete endpoint exists).

---

## 8. Findings Summary

| # | Area | Status | Severity | Action |
|---|------|--------|----------|--------|
| F1 | `cookie_secure=False` default | Accepted-risk | Medium | Set `COOKIE_SECURE=true` in production deployment config. Already gated by `settings.cookie_secure`. |
| F2 | `EmployeeProfileUpdate` `extra="allow"` | Accepted-risk | Low | Extra keys are silently dropped by the route's explicit field whitelist. No security impact today. Consider tightening to `extra="forbid"` in a follow-up. |
| F3 | No network-layer rate limiting | Accepted-risk | Medium | Deploy behind a reverse proxy with per-IP rate limiting on `/api/v1/auth/login` and `/api/v1/auth/forgot-password`. Application-level lockout is the current backstop. |
| F4 | Role escalation via `PATCH /employees/me` | Fixed (Task 5.1) | High | `role`, `status`, `employee_code` added to `_EMPLOYMENT_FIELDS` guard. Returns HTTP 403. |
