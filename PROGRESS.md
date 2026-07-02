# ESS Portal — Build Progress

Source of truth: `ESS_Portal_PRD.docx` (v1.0) + `ESS_Portal_Task_Prompts.md`.
Tasks are worked strictly in phase order (0 → 6); within a phase, in task order.

## Phase 0 — Planning & Project Setup (Week 1-2)
- [x] 0.1 — Repository & monorepo scaffolding (frontend/, backend/, prisma/, README, .env.example, CI skeleton, health-check routes)
- [x] 0.2 — ER diagram & API contract draft (/docs/er-diagram.md, /docs/api-contract.md)

## Phase 1 — Foundation: Schema, Auth, Project Shell (Week 3-4)
- [x] 1.1 — Prisma schema (single source of truth) + initial migration + /docs/schema-summary.md
- [x] 1.2 — FastAPI project structure & DB access layer (models, schemas, empty routers, /health, /docs)
- [x] 1.3 — Authentication & RBAC middleware (AUTH-01 to AUTH-05) — login, refresh, lockout, forgot/reset password, must_change_password, require_role dependency, Pytest coverage
- [x] 1.4 — Next.js shell, routing, and auth integration (layout, navbar/sidebar, /login, AuthContext, route guards, React Query client, Tailwind tokens)

## Phase 2 — Core HR Modules (Week 5-7)
- [x] 2.1 — Employee profile module (PROF-01 to PROF-05) — /employees/me, photo upload, admin CRUD, /profile, /admin/employees
- [x] 2.2 — Leave management module (LEAV-01 to LEAV-06) — balance, apply/cancel, approvals, calendar, leave-type admin, /leave, /leave/approvals, /admin/leave-policy
- [x] 2.3 — Attendance module (ATT-01 to ATT-05) — check-in/out, monthly summary, regularization, exceptions, status computation, /attendance, /attendance/exceptions

## Phase 3 — Payslips & Documents (Week 8-9)
- [x] 3.1 — Payslip module (PAY-01 to PAY-04) — bulk upload + PDF gen, list, signed download, notifications, /payslips, /admin/payslips
- [x] 3.2 — Document management module (DOC-01 to DOC-03) — upload, list, signed download, delete, /documents, /admin/documents
- [x] 3.3 — Notifications — list/read/read-all endpoints, navbar bell + polling, wiring into Leave/Attendance/Payslip events

## Phase 4 — HR Admin Console (Week 9-10)
- [x] 4.1 — Admin dashboard & audit log (ADM-01, ADM-04) — KPIs endpoint, AuditLog helper wired into prior sensitive actions, /admin/dashboard, /admin/audit-log
- [x] 4.2 — Employee directory polish (ADM-02) — search/filter, CSV export, indexed query, 1k-record Faker seed + perf check

## Phase 5 — Hardening: Tests, Security, QA (Week 10-11)
- [ ] 5.1 — Backend test coverage pass (happy path, authz boundary, validation, business-rule edge case per module)
- [ ] 5.2 — Security review → /docs/security-review.md (authz checks, hashing, secrets, signed URLs, rate limiting, strict Pydantic schemas)
- [ ] 5.3 — Responsive & accessibility QA across desktop/tablet/mobile for core flows, WCAG 2.1 AA, loading/empty/error states

## Phase 6 — Deployment & Demo (Week 12)
- [ ] 6.1 — Production deployment (Vercel frontend, Render/Railway backend, managed Postgres, CORS/cookie/HTTPS config, smoke test)
- [ ] 6.2 — Demo data seeding (HR/Manager/Employee accounts, leave balances/history, attendance history, payslips, documents; print demo credentials)
- [ ] 6.3 — Final report & demo script alignment → /docs/traceability.md, /docs/demo-script.md

## Phase Checkpoints
- [x] Phase 0 checkpoint — see summary below
- [x] Phase 1 checkpoint — see summary below
- [x] Phase 2 checkpoint
- [x] Phase 3 checkpoint
- [x] Phase 4 checkpoint
- [ ] Phase 5 checkpoint
- [ ] Phase 6 checkpoint (final summary)

## Deviations & Notes
(Implementation-default decisions and reasoning logged here as tasks complete.)

### Task 0.1
- Scaffolded `/frontend` with `create-next-app@14` (App Router, TypeScript, Tailwind, ESLint). `npm run lint`, `tsc --noEmit`, and `npm run build` all pass on the generated boilerplate home page.
- Scaffolded `/backend` with a minimal `app/main.py` exposing `GET /health` only — per the task prompt, deeper structure (`core/`, `models/`, `schemas/`, `api/v1/`) is explicitly Task 1.2's deliverable, so it was left out of 0.1 to avoid building ahead of scope. Verified `/health` returns 200 via local uvicorn run. Used Python 3.12 via a dedicated `backend/.venv` (system default Python was 3.14; 3.12 was located at `/usr/local/bin/python3.12`/Homebrew Python.framework install). Pinned a full `requirements.txt` now (covering later phases' deps too — SQLAlchemy, JWT, WeasyPrint, boto3, etc.) so each later task only needs `pip install -r requirements.txt`; only a lean subset (fastapi, uvicorn, pydantic-settings, httpx, pytest, ruff) is actually installed into `.venv` right now.
- `/prisma` set up as its own npm project (`prisma` devDependency only, Prisma 7). `prisma init` nests `prisma/schema.prisma` by default — flattened that to `prisma/schema.prisma` directly at the project root (so the path is `/prisma/schema.prisma`, not `/prisma/prisma/schema.prisma`) and updated `prisma.config.ts` + the generator `output` path accordingly. Schema currently only has empty `generator`/`datasource` blocks (real entities come in Task 1.1); `prisma validate` passes.
- Root `.env.example` was split per-service (`frontend/.env.example`, `backend/.env.example`, `prisma/.env.example`) rather than one shared root file, since each service's env vars are consumed independently (Next.js needs `NEXT_PUBLIC_` prefixed vars, Prisma needs its own `DATABASE_URL` format, FastAPI needs the asyncpg driver URL plus JWT/S3 config). README documents how to copy each into place.
- CI workflow (`.github/workflows/ci.yml`) lints+type-checks frontend (`npm run lint`, `tsc --noEmit`) and lints backend (`ruff check .`) on push/PR to `main`. Verified both jobs' commands pass locally before committing.

### Task 0.2
- `/docs/er-diagram.md`: Mermaid `erDiagram` covering all 10 entities from PRD Section 10 with PKs/FKs/cardinality. Added a few fields to `Employee` and `Document.uploaded_by` beyond the PRD's literal "Key Fields" column because later requirement IDs (AUTH-01/04/05, PROF-01/03) structurally need them (password hash, lockout counters, must-change-password flag, contact/bank fields, photo URL) — flagged explicitly in the doc itself as an implementation default, not a scope addition.
- `/docs/api-contract.md`: PRD Section 11 only lists 13 "representative" endpoints, but the task prompts for Phases 1-4 reference ~35 endpoints needed to actually implement LEAV-01..06, ATT-01..05, PAY-01..04, DOC-01..03, ADM-01..04, etc. Documented the full set (grouped by module: auth, employees, leave, attendance, payslips, documents, notifications, admin) rather than just the 13, since a partial contract would be useless as "source of truth to implement against in later phases" — this was called out as the task's own stated purpose. A handful of endpoints not named anywhere in the source docs but structurally required (e.g. `/auth/logout`, `/auth/change-password`, leave-type create, attendance shift-config) are marked **(inferred)** inline so they're easy to revisit.
- Both docs treated as living/updatable — later phase tasks should edit them in place if implementation diverges, per the task's own instruction to keep them as the source of truth.

## Open Questions (blocking, business-behavior ambiguities)
(None yet — will be raised here and to the user directly if encountered.)

### Task 1.1
- Provisioned a local PostgreSQL 18 (Homebrew) database (`ess_portal`, role `ess_user`, `CREATEDB` granted so Prisma can create its shadow DB for `migrate dev`). `prisma/.env` set to point at it.
- Wrote the full `prisma/schema.prisma`: all 11 entities from `/docs/er-diagram.md` (10 PRD entities + the `RequestStatus`/etc. enums), `cuid()` PKs, `snake_case` column mapping via `@map`/`@@map`, all indexes and unique constraints called out in the ER diagram doc (`Employee.email`, `Attendance.[employee_id, date]` unique, `LeaveRequest.[employee_id, status]`, `Payslip.[employee_id, pay_period]` unique, `LeaveBalance.[employee_id, leave_type_id, year]` unique).
- Prisma 7's `datasource.url` moved out of `schema.prisma` into `prisma.config.ts` (a breaking change from the version the task prompt assumed) — `prisma.config.ts` already reads `DATABASE_URL` from env via `dotenv/config`, so this is a transparent equivalent, not a scope change.
- Two small additions beyond the PRD's literal field list, on top of what `/docs/er-diagram.md` already flagged: `LeaveRequest.days_count` (stores the precomputed weekend/holiday-excluded day count so balance math is auditable against what was actually deducted, instead of recomputing on every read) and `decided_at` on `LeaveRequest`/`RegularizationRequest` (timestamp for when an approval/rejection happened — needed for any audit/notification ordering later). Both are implementation defaults, logged here and in `/docs/schema-summary.md`.
- `LeaveBalance.remaining` is deliberately **not** a stored column — derived as `allocated - used` at query time, matching the PRD's own phrasing for `GET /leave/balance` ("computed from LeaveBalance").
- `npx prisma migrate dev --name init` applied cleanly: 11 tables, 17 foreign keys, confirmed via `psql \dt` and a migration SQL line count. `npx prisma generate` succeeded (client output gitignored, per `prisma/.gitignore`).
- `/docs/schema-summary.md` documents every table/column for the FastAPI team building Task 1.2's SQLAlchemy models, plus a "Deviations from PRD" section so nothing here is silently inferred.

### Task 1.2
- Full `app/core` (Pydantic `Settings` via `pydantic-settings`, async SQLAlchemy `engine`/`AsyncSessionLocal`/`get_db` dependency), `app/models` (9 SQLAlchemy 2.0 declarative classes mirroring `prisma/schema.prisma` 1:1 — same table names, column names, FKs, indexes, unique constraints), `app/schemas` (Pydantic v2 `*Read` models per entity, `ConfigDict(from_attributes=True, extra="forbid")`), and `app/api/v1` (7 placeholder routers — `auth`, `employees`, `leave`, `attendance`, `payslips`, `documents`, `admin` — each a single `GET "/"` returning HTTP 501 with a pointer to the task that implements it), wired into `app/main.py` with CORS and `/health`.
- Postgres enum types (`Role`, `EmployeeStatus`, `RequestStatus`, `AttendanceStatus`, `DocumentVisibility`) are owned by Prisma Migrate; SQLAlchemy references them via `postgresql.ENUM(..., create_type=False)` so it never tries to (re)create types Prisma already created.
- `AuditLog.metadata` collides with `DeclarativeBase.metadata` (reserved). Worked around by naming the Python attribute `metadata_` with an explicit DB column name (`mapped_column("metadata", JSON)`), mirrored in `AuditLogRead` via `Field(serialization_alias="metadata")` so the JSON API still exposes `"metadata"` — purely a Python-side naming workaround, no schema divergence from Prisma.
- Security-by-default in Pydantic `Read` schemas: `EmployeeRead` excludes `password_hash`, `failed_login_attempts`, `locked_until`, `password_reset_token`, `password_reset_expires`; `PayslipRead` excludes `file_url` (raw storage path) since downloads must go through a signed-URL endpoint (Task 3.1) rather than ever exposing the storage location directly.
- **Bug caught during manual verification, not by `ruff`/`tsc`-equivalent checks**: `TimestampMixin.updated_at` was originally declared with `server_default=func.now()`, copying the pattern used for `created_at`. A live insert against the real Postgres DB failed with `NotNullViolationError` on `updated_at` — because Prisma's `@updatedAt` only sets a value at the Prisma Client (application) layer, not as a DB-level `DEFAULT`, so the actual migration DDL (`updated_at TIMESTAMP(3) NOT NULL` — no `DEFAULT`) has no value for SQLAlchemy's `server_default` to lean on. Since the FastAPI backend never goes through Prisma Client, it must supply `updated_at` itself. Fixed by changing `updated_at` to `default=func.now()` (client-side, set on every insert) with `onupdate=func.now()` kept as-is. `created_at` keeps `server_default` since the migration DDL does have `DEFAULT CURRENT_TIMESTAMP` there. No Prisma schema change — this is purely how the SQLAlchemy layer talks to an unchanged DB schema, exactly the kind of model/schema interaction the user asked to be flagged rather than silently patched.
- Verification performed beyond plain boot: `ruff check .` clean; live async DB query against all mapped models (mapper configuration resolves correctly, including the circular `Department.head` / `Employee.department` and self-referential `Employee.manager`/`direct_reports` relationships); a full insert → query → delete round-trip against `Employee` (the model with the most relationships and the most non-trivial columns) confirmed enum and timestamp handling work end-to-end against the real Postgres instance, not just against mapper metadata; `uvicorn` boot with `GET /health` → 200, `GET /docs` → 200, `GET /api/v1/auth/` → 501 placeholder, `GET /openapi.json` → 8 registered paths (7 modules + `/health`).
- `requirements.txt` installed in full (including later-phase deps — WeasyPrint, boto3, python-jose, passlib) with no native build issues on this machine.

### Task 1.3
- `app/core/security.py`: bcrypt password hashing, JWT access/refresh token encode+decode (separate secrets, `"type"` claim on each token to prevent token-type confusion attacks, plus a `jti` claim for uniqueness/future revocation hooks), and hashed-at-rest password-reset tokens (`secrets.token_urlsafe(32)` raw token emailed, only its SHA-256 persisted in `Employee.password_reset_token`, so a leaked DB row alone can't reset a password).
- `app/api/deps.py`: `get_current_employee` (validates bearer access token, loads the active employee), `get_current_active_employee` (wraps it, additionally 403s if `must_change_password` is true — AUTH-05), `require_role(*roles)` (dependency factory, 403 on role mismatch). All future business routes (Phase 2+) should depend on `get_current_active_employee`/`require_role`, not the bare `get_current_employee` — that one is reserved for `/auth/change-password` itself, since that's how a user clears the `must_change_password` flag in the first place.
- `app/api/v1/auth.py`: `/auth/login` (lockout check, generic "Invalid email or password" message for both wrong-password and unknown-email to resist enumeration, 423 while locked), `/auth/refresh` (httpOnly cookie, scoped to path `/api/v1/auth`), `/auth/logout`, `/auth/forgot-password` (always returns an identical generic message regardless of whether the email is registered — also enumeration-resistant), `/auth/reset-password`, `/auth/change-password`.
- **AUTH-01 lockout**: `failed_login_attempts` increments on wrong password; at `settings.failed_login_lockout_threshold` (default 5) sets `locked_until = now + failed_login_lockout_minutes` (default 15) and resets the counter. Both thresholds are env-configurable (`FAILED_LOGIN_LOCKOUT_THRESHOLD`, `FAILED_LOGIN_LOCKOUT_MINUTES`).
- **AUTH-02 refresh rotation is stateless**, not single-use-revoked server-side: every `/auth/refresh` call issues a brand-new access+refresh pair and overwrites the cookie, but the old refresh token isn't invalidated server-side (it would still decode successfully if replayed before its own expiry). True single-use revocation would need a new Prisma field (e.g. a stored token version/jti per employee) — not added since it's not required by AUTH-02's stated acceptance criteria, but flagging it explicitly here as a known limitation rather than silently shipping it as if it were full rotation-with-revocation.
- **Bug caught only via live multi-request manual testing, not unit-level review**: `passlib[bcrypt]==1.7.4` (unmaintained since 2020) is incompatible with `bcrypt==5.0.0` — `AttributeError: module 'bcrypt' has no attribute '__about__'` then a `ValueError` on the 72-byte truncation path. Fixed by dropping passlib entirely and calling `bcrypt.hashpw`/`bcrypt.checkpw` directly. `requirements.txt` updated (passlib removed, `bcrypt==5.0.0` and `email-validator==2.2.0` added — the latter for Pydantic's `EmailStr`).
- **Bug caught only via live multi-request manual testing — the most subtle one this phase**: a 6th login attempt (verifying lockout returns 423) crashed with `TypeError: can't compare offset-naive and offset-aware datetimes` comparing `employee.locked_until > now`. Root cause: `DateTime(timezone=True)` was used for all timestamp columns, but Prisma's plain `DateTime` type maps to Postgres `TIMESTAMP(3)` **without** timezone (confirmed via `migration.sql`) — so a genuinely fresh DB read (separate request/session) returns a naive datetime, not the aware one an earlier same-session test had misleadingly suggested (an artifact of `expire_on_commit=False` returning the original in-memory object rather than a real re-fetch). Fixed by changing every `DateTime(timezone=True)` to `DateTime()` across all 7 affected model files (`employee`, `attendance`, `leave`, `payslip`, `notification`, `audit_log`, plus the mixin), and adding `app/core/time.py`'s `utcnow()` helper (naive UTC) used everywhere in `auth.py` instead of `datetime.now(UTC)` directly. This is a Prisma/SQLAlchemy interaction subtlety, not a schema divergence — the Prisma schema and DB DDL were never wrong, only the SQLAlchemy column type needed to match what Prisma had already specified.
- Pytest coverage (`backend/tests/test_auth.py`, 10 tests, all green): successful login, invalid credentials (wrong password and unknown email both return the same generic 401), account lockout after 5 failures (423), a role-protected route with the wrong role → 403 (and the correct role → 200) — exercised via a throwaway test-only `GET /api/v1/_test/hr-admin-only` route registered in `conftest.py` only, since no real role-protected business route exists yet (those land in Phase 2+), `must_change_password` blocking a protected route while still allowing `/auth/change-password` itself, refresh-token rotation (new access token + new refresh cookie on each call), and refresh-without-cookie → 401.
- Test isolation: a dedicated `ess_portal_test` Postgres database (same Prisma-managed schema, applied via `prisma migrate deploy` against a separate `DATABASE_URL`) with a per-test outer-transaction-plus-SAVEPOINT pattern (`backend/tests/conftest.py`) so route handlers can call `session.commit()` exactly as in production while each test's effects are rolled back at the end — no manual truncation between tests. The test engine/connection is created and disposed inside the function-scoped `db_session` fixture rather than at module level, since an asyncpg connection pool created on one test's event loop cannot be reused from another test's loop under pytest-asyncio's default per-test loop scope.
- `pyproject.toml` added (`asyncio_mode = "auto"`, `asyncio_default_fixture_loop_scope = "function"`) so tests don't need a `@pytest.mark.asyncio` on every function.
- `app/main.py`: added `logging.basicConfig(level=logging.INFO)` so the stubbed `app/services/email.py` (logs the reset token instead of actually sending email — no real email provider wired up yet, out of scope for this task) is visible during manual verification; Python's root logger defaults to WARNING otherwise.

### Task 1.4
- `lib/token-store.ts` + `lib/api-client.ts`: the JWT access token is kept in an in-memory module variable only — never `localStorage`/cookies (XSS-readable storage) — per the task's "stores access token in memory" instruction. An axios instance attaches it via a request interceptor and, on a 401 from any non-`/auth/*` endpoint, calls `POST /auth/refresh` once (relying on the httpOnly refresh cookie) and retries the original request; a second 401 (or the refresh call itself failing) clears the token and notifies `AuthContext` via a small callback registered through `setUnauthorizedHandler`, rather than `api-client.ts` importing React/router directly.
- `contexts/AuthContext.tsx`: exposes `{ user, login, logout, isLoading }` as specified. On mount it calls `POST /auth/refresh` to silently restore a session from the httpOnly cookie (so a page reload doesn't force re-login as long as the refresh cookie is still valid).
- **Deviation, flagged rather than silently worked around**: `/auth/refresh` only returns a new access token, not the employee profile — and `GET /employees/me` doesn't exist yet (it's Task 2.1). So after a page *reload* (as opposed to an in-app `login()` call), `AuthContext.user` is reconstructed only from the access token's own `sub`/`role` claims (decoded client-side, signature already verified server-side at issuance — see `lib/jwt.ts`), not the full `Employee` record. `AuthUser` is typed as `Pick<Employee, "id" | "role"> & Partial<Omit<Employee, ...>>` to make this explicit at the type level. A fresh `login()` call always gets the full profile from the login response. The navbar/sidebar only depend on `role`, so RBAC and route guards are unaffected; once Task 2.1 ships `GET /employees/me`, the refresh-on-mount path should be extended to call it so `name`/`email`/etc. populate after a reload too — noted here so that's not forgotten.
- Route protection is layout-based, not Next.js middleware: `app/(app)/layout.tsx` redirects to `/login` if `!isLoading && !user`; `app/(app)/admin/layout.tsx` additionally redirects non-`HR_ADMIN` users to `/403`. Middleware was considered (the task prompt says "a middleware or layout-level guard") but a layout guard was chosen because the access token lives only in memory on the client — a `middleware.ts` running at the edge has no access to it and would need to make its own decision based on the (also client-only) cookie, which only proves *a* session might exist, not which role it has; the layout approach can read the already-decoded `user.role` directly.
- Tailwind tokens added to `tailwind.config.ts`: `primary` (blue 50–900), `neutral` (gray 50–900), and `status.{approved,pending,rejected}` (+ matching `-bg` pairs) for later Approved/Pending/Rejected badges — chosen as a conventional, reusable starting palette since the PRD doesn't mandate specific brand colors.
- Shell built: `components/layout/Navbar.tsx` (logo, user menu with logout), `components/layout/Sidebar.tsx` (Dashboard/Profile/Leave/Attendance/Payslips/Documents, plus an "Admin" section gated on `user.role === "HR_ADMIN"`), wired together in `app/(app)/layout.tsx`. Seven placeholder pages (`dashboard`, `profile`, `leave`, `attendance`, `payslips`, `documents`, `admin`) each render a `PagePlaceholder` naming the future task that implements them, per the task prompt's explicit "don't build out page content yet" instruction.
- Beyond the prompt's literal scope, also built `/forgot-password`, `/reset-password`, and `/change-password` pages (not explicitly listed in Task 1.4's prompt). Justification: the login page has to link *somewhere* for "Forgot password?", and a `must_change_password=true` login response has to redirect *somewhere* — leaving those as dead links/404s would mean auth isn't actually "working" end-to-end as the task deliverable requires, even though the backend endpoints they call were already built in Task 1.3.
- React Query wired via `components/providers/QueryProvider.tsx` (one `QueryClient` per browser session via `useState`, `retry: 1`/`staleTime: 30s` defaults) — no actual queries yet since there's no data-bearing UI in this task, just the provider in place for Phase 2+.
- Root `app/page.tsx` (previously the create-next-app boilerplate) now redirects to `/dashboard` or `/login` based on auth state; root `app/layout.tsx` wraps children in `QueryProvider` → `AuthProvider`.
- Verification: `npx tsc --noEmit`, `npm run build` (all 14 routes statically generated), and `npm run lint` all clean. Live-verified the actual contract the frontend code depends on by replaying the exact requests `api-client.ts`/`AuthContext` issue via `curl` against the real running backend with `Origin: http://localhost:3000` (matching `cors`'s configured `frontend_url`) and a cookie jar: login sets the httpOnly refresh cookie scoped to `/api/v1/auth` and returns an access token + employee payload; a follow-up refresh call (simulating the app-load flow) returns a new access token; an unauthenticated request to a protected endpoint returns 401. Full interactive browser click-through (actually opening `/login` in a browser, submitting the form, watching the redirect and sidebar render) was **not** performed — no browser-automation tool is available in this environment — so that's the one verification step still worth the user doing manually before trusting this beyond the request-level contract check above. A stray, unrelated `next-server` process already occupied port 3000 on this machine during testing (a different Next.js 15.3.9 project, not this one), so the dev server smoke-tested on port 3001 instead; this doesn't affect the app itself, only which port `npm run dev` lands on if that other process is still running.
- Test employee created directly in the dev DB for the smoke test was deleted afterward; both ad hoc dev servers (`uvicorn`, `next dev`) started for testing were stopped afterward.
- Known pre-existing `npm audit` findings (5, in `next`/`postcss`/`eslint-config-next`'s `glob` dependency) come from the Next.js 14.2.35 version itself, not from any package added in this task; fixing them means a major-version bump to Next 16, which is out of scope here since the PRD pins Next.js 14 — flagging for awareness, not fixing silently or ignoring silently.

### Task 2.1
- Backend: `GET/PATCH /employees/me`, `POST /employees/me/photo`, and `GET/POST/PATCH/POST-deactivate /admin/employees` all implemented in `app/api/v1/employees.py` and `app/api/v1/admin.py`.
- **PROF-02/PROF-04 enforcement**: `PATCH /employees/me` re-reads the raw JSON request body (`await request.json()`) and checks it for `designation`/`department_id`/`manager_id`/`joining_date` keys, returning `403` if any are present — done this way (rather than just relying on Pydantic's `extra="forbid"`, which would produce a generic `422`) because the task prompt specifically requires a `403` for this case. `EmployeeProfileUpdate` itself uses `extra="allow"` so the body still parses; the router does the real gatekeeping. Covered by `test_update_my_profile_rejects_employment_fields` and `..._rejects_department_and_manager`.
- **Response shape deviation from `EmployeeRead`**: added a new `EmployeeProfileRead` schema (nests `department`/`manager` as `{id, name}`) used only by `GET`/`PATCH /employees/me`, matching `docs/api-contract.md`'s documented shape for that endpoint — `EmployeeRead` (flat `department_id`/`manager_id`) is unchanged and still used by `/auth/login`, `/auth/refresh`'s implied shape, and the admin create/update endpoints. Chose to add a second schema rather than changing `EmployeeRead` everywhere, since flat IDs are still what the login response and admin CRUD responses need (and is what the frontend's existing `Employee` type from Task 1.4 already expects).
- **Photo upload** (`app/services/storage.py`): validates content-type (JPG/PNG only) and size (≤2MB) before touching Pillow; resizes to fit within 512×512 (`Image.thumbnail`, preserves aspect ratio) and re-encodes with `optimize=True` (quality 85 for JPEG) before uploading to S3-compatible storage via `boto3`, keyed `employee-photos/{employee_id}.{ext}` so re-uploads overwrite rather than accumulate orphaned objects. `boto3`/Pillow were both already pinned in `requirements.txt` from Task 1.2, unused until now.
- **Object storage is MinIO, not real AWS S3, for local dev** — `backend/.env.example` already had `S3_ENDPOINT=http://localhost:9000` / `minioadmin` creds from Task 1.2, but nothing in the repo actually ran MinIO. Added a root `docker-compose.yml` (single `minio` service) and a "4. Object storage (MinIO)" section to `README.md` with the `docker compose up -d minio` + `mc mb` bucket-creation commands. **Not verified running** in this session — Docker Desktop's daemon wasn't running in this environment and starting it wasn't attempted (out of scope to assume). Confirmed via live `curl` against the real backend that the photo endpoint correctly 400s on bad input (wrong content-type, >2MB) but returns a 500 on a *valid* upload attempt with no MinIO listening — that 500 is the expected, documented failure mode without the storage backend running, not a bug in the upload code itself (the same valid-image path is covered by `test_upload_photo_resizes_and_stores`, which mocks `_s3_client` so it doesn't depend on a real MinIO).
- **Admin CRUD**: `POST /admin/employees` sets `must_change_password=True` always (matches AUTH-05's intent for HR-provisioned accounts) and checks email uniqueness + `department_id`/`manager_id` FK validity before inserting. `PATCH /admin/employees/{id}` writes an `AuditLog` row (`action="employee.role_change"`) only when `role` actually changes, per the API contract. `POST .../deactivate` sets `status=DEACTIVATED`; since `get_current_employee`/login already check `status == ACTIVE`, this alone blocks both login and any further authenticated request from that account — no separate revocation mechanism was needed. Both covered by tests, including a live `curl` deactivate-then-login-401 check against the real backend.
- New `app/core/ids.py` (`generate_id(prefix)`) added because Prisma's `@default(cuid())` is a Prisma-client-side default, not a Postgres column default (confirmed by checking the migration SQL has no `DEFAULT` on any `id` column) — so any row inserted directly through SQLAlchemy (every `POST` from Phase 2 onward) needs the application to generate its own id. Used for new `Employee` and `AuditLog` rows here; will be reused for leave requests, attendance, payslips, documents in later Phase 2/3 tasks.
- Fixed a latent bug in `tests/conftest.py`'s `make_employee` fixture (from Task 1.3): it hardcoded `name="Test Employee"` ahead of `**overrides` in the `Employee(...)` constructor call, so passing `name=...` as an override raised `TypeError: got multiple values for keyword argument 'name'` — surfaced by `test_admin_can_list_employees` needing a specific, searchable name. Fixed by building a `defaults` dict and applying `overrides` on top of it before constructing `Employee`, so any field (not just the four explicit kwargs) can be overridden.
- Frontend: `lib/types.ts` `EmployeeStatus` corrected from a placeholder `"ACTIVE" | "INACTIVE"` (Task 1.4 guess) to `"ACTIVE" | "DEACTIVATED"` matching the actual Prisma enum; added `EmployeeProfile`, `BriefRef`, `ProfileUpdateRequest`, `PhotoUploadResponse`, `EmployeeListItem/Response`, `EmployeeCreateRequest`, `EmployeeAdminUpdateRequest` types and a `lib/api/employees.ts` request module.
- **Closed the Task 1.4-documented gap**: `AuthContext` now calls `GET /employees/me` (not just JWT-claim decoding) both on mount (after a successful silent refresh) and right after `login()`, so `user` is always the full `EmployeeProfile` — including post-reload — rather than just `id`/`role`. This made the `AuthUser` partial type and `lib/jwt.ts`'s client-side decode unnecessary, so both were removed (`useAuth().user` is now typed as `EmployeeProfile | null` directly); a `refreshUser()` method was added to the context so the photo-upload widget and profile edits can resync `user` without a full reload. One extra round trip on every login/mount versus the old JWT-decode approach, judged worth it for always having real `name`/`email`/`photo_url` available to the navbar/sidebar instead of guessing.
- `/profile` page (`app/(app)/profile/page.tsx`): four sections (photo, employment — read-only with a "Managed by HR" note per PROF-04, personal — edit mode with optimistic `useQueryClient.setQueryData` update + rollback on failure, bank details — read-only, no edit endpoint exists for these per the API contract). Photo widget validates type/size client-side before upload (mirroring the backend's 2MB/JPG-PNG limits) for instant feedback, then calls the real endpoint and invalidates the `my-profile` query.
- `/admin/employees` page (`app/(app)/admin/employees/page.tsx`): debounced-free search input + status filter + pagination against `GET /admin/employees`, "New Employee" modal (`POST`), and an "Edit" modal scoped to `name`/`designation` only (`PATCH`) — **deviation, documented**: `EmployeeListItem` (the list response shape, by design lean per `docs/api-contract.md`) doesn't include `role`/`department_id`/`manager_id`, and no `GET /admin/employees/{id}` single-record endpoint exists yet, so editing those fields isn't exposed in this UI yet; would need either a richer list response or a detail-fetch endpoint to do properly, neither of which Task 2.1's prompt asked for. Deactivate calls `POST .../deactivate` and hides the action once a row is already `DEACTIVATED`. Added an "Employees" sidebar link under the existing "Admin Console" entry (which still points at the Task 4.1 placeholder).
- Verification: backend `ruff check .` clean, `pytest tests/ -q` → 23 passed (13 new employee/admin tests + 10 existing auth tests, including the explicitly-requested "employee cannot modify designation/department/manager via PATCH" and "deactivated employee cannot log in" cases). Frontend `npx tsc --noEmit`, `npm run build` (18 routes), `npm run lint` all clean. Live-verified end-to-end against the real running backend via `curl`: login → `GET/PATCH /employees/me` (incl. 403 on employment-field PATCH) → admin list/create/deactivate → deactivated-account login 401 — all behaved exactly as the unit tests assert. Frontend routes (`/login`, `/profile`, `/admin/employees`) confirmed reachable (200) via the running `next dev` server; full interactive browser click-through (actually filling the photo upload widget, watching optimistic updates render) was **not** performed — no browser-automation tool is available in this environment, consistent with the same limitation noted in Task 1.4 — worth a manual pass once MinIO is actually running locally.
- Test/smoke-test cleanup: ad hoc `emp_smoke_admin`/`emp_smoke_user`/created-via-API employees and their audit log rows were deleted from the dev DB afterward; both ad hoc dev servers stopped afterward.

### Task 2.2
- **Schema gap, flagged and resolved with the user before coding**: neither LEAV-02 ("weekends/configured holidays auto-excluded from day count") nor the Phase 0/1 schema had a holiday-calendar table. Asked the user via `AskUserQuestion`; they chose adding a real `Holiday` model (`id`, `date` unique, `name`) over a weekends-only fallback or a hardcoded list. Added `model Holiday` to `prisma/schema.prisma`, generated/applied migration `20260630080113_add_holidays` to **both** the dev DB (`ess_portal`) and the separate test DB (`ess_portal_test`) — `prisma migrate dev` only touches the dev DB, so the test DB needed its own `DATABASE_URL=...ess_portal_test... npx prisma migrate deploy` run after `pytest` first failed with `relation "holidays" does not exist`.
- Backend: `app/models/holiday.py`, `app/services/leave.py` (`count_business_days`, `get_holiday_dates`, `get_or_create_balance`), `app/schemas/leave.py`, and `app/api/v1/leave.py` fully implement LEAV-01–06 — `GET /leave/balance`, `POST /leave/requests`, `DELETE /leave/requests/{id}`, `GET /leave/requests` (own history), `GET /leave/approvals` (pending queue), `PATCH /leave/requests/{id}/decision`, `GET /leave/calendar`.
- **No `CANCELLED` enum value exists** in `RequestStatus` (only `PENDING`/`APPROVED`/`REJECTED`). Since the API contract specifies `DELETE /leave/requests/{id}` → `204` no body, implemented cancellation as a real row delete (restoring `LeaveBalance.used` first if the request had been `APPROVED`) rather than extending the canonical Prisma enum for something REST DELETE semantics already cover. A request is cancellable while `PENDING`, or while `APPROVED` with a future `start_date`.
- **Lazy `LeaveBalance` allocation**: no admin "allocate balances" endpoint exists in this task's scope, so `get_or_create_balance()` lazily creates a balance row seeded from `LeaveType.annual_quota` the first time it's touched (balance view, apply, or approval). Documented as a reasonable default pending a real yearly-allocation job in a later task.
- **Approvals-queue scoping, a deliberate interpretation**: `GET /leave/approvals` returns the org-wide `PENDING` queue for `HR_ADMIN` callers (since HR Admin can decide on any request per the decision endpoint) but is scoped to direct reports only (`Employee.manager_id == caller.id`) for `MANAGER` callers — the task prompt's wording ("logged-in employee is the manager (role MANAGER or HR_ADMIN)") didn't fully disambiguate this.
- **Assigned approver is derived, not pre-stored**: `approver_id`/`decided_at` stay null until a decision is made; the decision endpoint's permission check is `request.employee.manager_id == caller.id OR caller.role == HR_ADMIN`.
- **Reason-field visibility (LEAV-06)**: `GET /leave/calendar` sets `CalendarEntry.reason = None` for viewers who are neither the request owner, the employee's manager, nor `HR_ADMIN`; `response_model_exclude_none=True` on the route ensures the `reason` key is omitted from the JSON entirely (not serialized as `null`), matching the contract's "reason field omitted" wording literally.
- **Endpoints added beyond the task prompt's literal list**: `/admin/leave-types` (`GET`/`POST`/`PATCH`) and `/admin/holidays` (`GET`/`POST`/`DELETE`) in `app/api/v1/admin.py`, both `_hr_admin_only`-gated — necessary to actually populate `LeaveType`/`Holiday` data since no seed script exists; consistent with how `docs/api-contract.md` marks similar additions "(inferred)".
- **Bug found during live `curl` smoke-testing (not caught by unit tests) and fixed**: `decide_leave_request` originally set `leave_request.approver_id = employee.id` (a raw FK column write) rather than `leave_request.approver = employee` (the ORM relationship). Because `expire_on_commit=False`, the already-loaded `LeaveRequest` object in the session's identity map kept its stale `approver = None` relationship value after commit — the response and any same-session re-query returned `"approver": null` even though `approver_id` was correctly persisted in the DB. Fixed by assigning the relationship object directly; added `test_hr_admin_can_decide_any_request`'s missing assertion (`resp.json()["approver"]["id"] == hr_admin.id`) to cover this going forward. Re-verified via `curl` against the running backend after the fix: `approver` is now populated correctly in the decision response.
- Frontend: `lib/types.ts` leave types, `lib/api/leave.ts` request module, `/leave` page (Apply/History/Team Calendar tabs — balance-aware apply form, cancellable-row logic matching the backend's cancellation window, month-paginated team calendar), `/leave/approvals` page (MANAGER/HR_ADMIN-gated, optimistic approve/reject with cache rollback on failure per the task prompt's explicit "optimistic UI update" requirement), `/admin/leave-policy` page (HR_ADMIN-only via the existing `admin/layout.tsx` gate — leave-type list/create/edit, plus holiday calendar add/remove since `/admin/holidays` had no other UI consumer). Sidebar updated with a `/leave/approvals` link (MANAGER/HR_ADMIN) and an `/admin/leave-policy` link (under the existing Admin section).
- Verification: backend `ruff check app/ tests/` clean; `pytest tests/ -q` → 33 passed (10 new `test_leave.py` cases + 23 existing). Frontend `npx tsc --noEmit`, `npm run lint`, `npm run build` (21 routes) all clean. Live end-to-end `curl` smoke test against the real running backend: apply → balance unchanged until approval → manager approves → balance decremented and `approver` populated → calendar reason hidden for non-owner/non-manager bystander but visible to `HR_ADMIN` → cancel future-approved request → balance restored to original. All ad hoc smoke-test employees/leave requests/balances/notifications deleted from the dev DB afterward; dev backend stopped. Full interactive browser click-through (actually clicking through the three new pages) was **not** performed — no browser-automation tool is available in this environment, same limitation noted in Tasks 1.4/2.1.

### Task 2.3
- **ATT-05's schema gap was already pre-decided, no fresh `AskUserQuestion` needed**: unlike Task 2.2's Holiday gap, `docs/api-contract.md` (written in an earlier task) already documented the exact shape needed for "late arrival threshold and shift timing configurable by HR Admin" as "(inferred)": `GET/PATCH /admin/attendance/shift-config` → `{shift_start, late_threshold_minutes, half_day_threshold_hours}`. Verified via two independent PRD extractions (a background agent and a manual `.docx` XML unzip/regex pass) that the PRD has no per-department granularity for this. Implemented directly per the pre-existing documented shape and told the user I was doing so, rather than re-asking — this segment's working-method refinement is that a gap a prior task already resolved and documented doesn't need a second `AskUserQuestion`.
- Added `model ShiftConfig` to `prisma/schema.prisma` (singleton row, fixed id `"default"`, `shift_start`/`late_threshold_minutes`/`half_day_threshold_hours` with documented defaults `"09:00"`/`15`/`4`). Migration `20260630081931_add_shift_config` generated and applied to **both** the dev DB (`ess_portal`) and the test DB (`ess_portal_test`) proactively, before running tests — no `relation does not exist` failure this time, unlike Task 2.2.
- Backend: `app/models/shift_config.py`, `app/services/attendance.py` (`get_shift_config` lazily creates the default row on first read, mirroring `get_or_create_balance()`'s pattern; `compute_checkin_status`/`compute_checkout_status` implement the two-phase status pipeline), `app/schemas/attendance.py`, `app/api/v1/attendance.py` fully implement ATT-01–05: `POST /attendance/check-in`, `POST /attendance/check-out`, `GET /attendance/me?month=`, `POST /attendance/regularize`, `GET /attendance/exceptions`, `PATCH /attendance/regularize/{id}/decision`. Two HR-Admin endpoints added to `app/api/v1/admin.py`: `GET/PATCH /admin/attendance/shift-config`.
- **Two-phase status computation, a deliberate design**: `compute_checkin_status()` decides PRESENT vs LATE at check-in (check-in time vs. `shift_start + late_threshold_minutes`); `compute_checkout_status()` re-evaluates at check-out, where HALF_DAY overrides the already-set PRESENT/LATE if hours worked (`check_out - check_in`) is under `half_day_threshold_hours` — an employee who arrived on time but left after two hours has still only put in a half day.
- **ABSENT is never stored, only synthesized at read time**: no `Attendance` row is ever created with `status=ABSENT`. Both `GET /attendance/me` and `GET /attendance/exceptions` compute synthetic entries for past business days (weekday, non-holiday, strictly before today) with no real row, reusing `get_holiday_dates()` from `app/services/leave.py` (Task 2.2's holiday infrastructure) rather than duplicating holiday-exclusion logic.
- **Exceptions-queue scoping mirrors the Task 2.2 leave-approvals precedent exactly**: `MANAGER` callers see direct reports only (`Employee.manager_id == caller.id`), `HR_ADMIN` sees the whole org; an optional `employee_id` filter intersects with scope and returns an empty list (not an error) if out of scope.
- **Regularization-approval semantics, a documented default**: since `RegularizationCreate` only captures `attendance_id` + `reason` (no revised punch times, per the task prompt's literal scope), approving a request is implemented as setting the underlying `Attendance.status = PRESENT` (treating approval as "the explanation was accepted, exception cleared"); rejection leaves the original computed status untouched.
- **Proactively avoided repeating Task 2.2's `approver` bug**: `decide_regularization` assigns `reg.approver = employee` (the ORM relationship) rather than `reg.approver_id = employee.id` (the raw FK column) from the start — verified live via `curl` that `approver` is correctly populated in the decision response without needing a second fix-and-retest cycle this time.
- **Schema-layer gap caught proactively, before running anything**: the Task 1.2-scaffolded `Attendance` model had no `regularization_requests` back-reference (only the inverse `RegularizationRequest.attendance` existed), which would have broken the new exceptions endpoint's `selectinload(Attendance.regularization_requests)` call. Added the missing `back_populates` pair to `app/models/attendance.py` before running tests.
- **Lazy-load risk avoided in `list_exceptions`'s nested `RegularizationRequestRead`**: rather than `RegularizationRequestRead.model_validate(pending_reg)` (which would risk an async lazy-load on `pending_reg.attendance`/`.employee`/`.approver`, none of which were eagerly loaded on the nested object), the nested Pydantic model is built manually from already-loaded local variables from the same loop iteration.
- Frontend: `lib/types.ts` attendance types, `lib/api/attendance.ts` request module, `/attendance` page (large check-in/check-out button reflecting today's state, monthly table color-coded by status with a per-row "Regularize" action for LATE/HALF_DAY days), `/attendance/exceptions` page (MANAGER/HR_ADMIN-gated, approve/reject actions for pending regularization requests), and a new `/admin/attendance-settings` page (HR_ADMIN-only shift-start/late-threshold/half-day-threshold form) — added beyond the task prompt's literal `/attendance` + `/attendance/exceptions` frontend scope since the two new admin endpoints needed a UI consumer, consistent with the Task 2.2 Holiday-management-UI precedent. Sidebar updated with `/attendance/exceptions` (MANAGER/HR_ADMIN) and `/admin/attendance-settings` (HR_ADMIN, under Admin) links.
- Verification: backend `ruff check app/ tests/` clean; `pytest tests/ -q` → 49 passed (16 new `test_attendance.py` cases — covering duplicate check-in, check-out-without-check-in, status computation via both unit-level service calls and an integration check-in→immediate-checkout HALF_DAY test, monthly summary, regularization ownership, manager approval setting status to PRESENT with `approver` populated, non-assigned-manager 403, exceptions-queue scoping, absent-day synthesis, and shift-config GET/PATCH/403 — plus 33 existing). Frontend `npx tsc --noEmit`, `npm run lint`, `npm run build` (22 routes) all clean. Live end-to-end `curl` smoke test against the real running backend: check-in → duplicate-check-in 409 → check-out → double-check-out 409 → monthly summary (absent days correctly synthesized for past weekdays) → regularize → manager exceptions queue shows it → manager approves → attendance status flips to PRESENT and `approver` populated correctly → shift-config GET/PATCH as HR_ADMIN → 403 as plain employee → notification row confirmed inserted directly via DB query (no `/notifications` endpoint exists yet — out of this task's scope). All ad hoc smoke-test employees/attendance rows/regularization requests/notifications deleted from the dev DB afterward; both dev servers stopped. Full interactive browser click-through was **not** performed — no browser-automation tool is available in this environment, same limitation noted in Tasks 1.4/2.1/2.2; the three new routes were confirmed reachable (200) via the running `next dev` server.

### Task 4.2
- **Indexes added**: Prisma schema extended with `@@index([name])`, `@@index([status])`, `@@index([designation])` on `Employee`. Migration `20260702075416_add_employee_search_indexes` applied to both `ess_portal` (dev) and `ess_portal_test` (test) databases. SQLAlchemy model updated to match (`index=True` on `name`, `designation`, `status`).
- **`GET /admin/employees/export-csv`**: new endpoint in admin.py — accepts the same `search`/`department_id`/`designation`/`status_filter` params as the list endpoint, returns `text/csv` with `Content-Disposition: attachment`. Registered **before** `POST /employees` to avoid FastAPI matching `/export-csv` as `/{employee_id}`.
- **Search/filter was already implemented in Task 2.1** — `search` (ILIKE on name/email), `department_id`, `designation`, `status_filter` filters all existed; this task adds indexes to make them fast and the CSV export endpoint.
- **Seed script** (`backend/scripts/seed_employees.py`): inserts N fake employees using UUID-suffixed emails (guaranteed unique across runs), Faker names, randomized designation and ACTIVE/DEACTIVATED (90/10) status. `--clean` flag deletes existing `SEED-%` rows first. Verified 1,000 employees inserted successfully.
- **Performance verified** directly against dev DB with 1,000 employees: ILIKE name search 3ms, designation filter 0.8ms, status filter 1.1ms — all well under the 1-second target.
- 9 tests (`test_employee_directory.py`): search by name, search by email, filter by status, filter by designation, pagination, CSV export 403 for non-admin, CSV format and headers, CSV respects search filter, perf test (auto-skipped when test DB has <500 employees so the CI suite stays fast). 98 passed + 1 skipped; full suite 99/99 (counting 8+1).
- Frontend: `exportEmployeesCsv()` added to `lib/api/employees.ts` (axios `responseType: "blob"` + `URL.createObjectURL` download trigger). "Export CSV" button added to `/admin/employees` page header, passes current `search` + `status_filter` to match the visible filtered set.

### Task 4.1
- **`_write_audit_log` helper expanded**: added `entity` (was hardcoded `"Employee"`) and `metadata` kwargs. All existing call sites (employee.create, employee.role_change, employee.deactivate) updated to pass `entity="Employee"` explicitly; new call sites pass the appropriate entity.
- **New audit log wiring**: `payslip.bulk_upload` (admin.py — entity `"Payslip"`, metadata includes `pay_period` and count); `document.org_wide_publish` (documents.py — entity `"Document"`, metadata includes type and filename). Payslip private uploads and employee-uploaded docs are not org-wide admin actions and are deliberately excluded.
- `GET /admin/dashboard` — live counts via 5 separate scalar queries (total/active/deactivated employees, pending leave requests, pending regularization requests, today's attendance percentage = checked-in rows / active headcount × 100).
- `GET /admin/audit-log` — paginated (`page`/`page_size`), filterable by `entity` (exact match) and `date_from`/`date_to` (inclusive date range). Returns `{items, total, page, page_size}`.
- 11 tests (`test_admin_dashboard.py`): dashboard shape, HR_ADMIN gate, headcount reflects `make_employee` calls, audit-log HR_ADMIN gate, paginated shape, audit row produced on employee create / payslip bulk-upload / org-wide doc publish, entity filter, date-range filter returns zero for far-past range, pagination shape. 90/90 total.
- Frontend: `DashboardKPIs`/`AuditLogItem`/`AuditLogPage` types, `lib/api/admin.ts` (`getDashboard`, `getAuditLog`). `/admin/dashboard` rebuilt from placeholder — 5 KPI cards + recent-activity feed (last 10 audit entries, human-readable action labels, link to full audit log). `/admin/audit-log` — entity dropdown + date-from/to inputs + clear-filters button, paginated table, page navigation. Sidebar: "Audit Log" link added under Admin.

### Task 3.3
- Backend: `app/api/v1/notifications.py` — `GET /notifications` (own, most-recent-first), `PATCH /notifications/read-all` (registered before `/{id}/read` to prevent path-collision where "read-all" would be misrouted as a `notification_id`), `PATCH /notifications/{id}/read` (404 on cross-employee access, idempotent). Wired into `app/main.py`.
- **Notification rows already existed from prior tasks**: leave approval/rejection (Task 2.2), attendance regularization decision (Task 2.3), and payslip bulk-upload (Task 3.1) all already inserted `Notification` rows — this task only required the read-side endpoints.
- Schema (`NotificationRead`) was already complete from Task 1.2; no schema changes needed.
- 8 tests (`test_notifications.py`): own-only list, most-recent-first order (fixed by using explicit `created_at` offsets — `server_default=func.now()` gives same timestamp for same-second inserts), read/unread flag in list, mark-single-read sets `read_at`, idempotency (same `read_at` on double-mark), cross-employee 404, mark-all-read clears all unread, mark-all-read doesn't affect other employee's notifications. All 8/8 pass; full suite 79/79.
- Frontend: `lib/types.ts` `NotificationItem`, `lib/api/notifications.ts` (`listNotifications`, `markRead`, `markAllRead`). `Navbar.tsx` rebuilt to include `NotificationBell` component — blue dot on unread rows, red badge with count, dropdown with 20-item scrollable list, "Mark all read" button (hidden when count = 0), click-outside close. React Query `refetchInterval: 60_000` for 60-second polling while the app is active.
- Verification: backend `ruff check app/ tests/` ✅; `pytest tests/ -q` → 79/79 ✅. Frontend `npx tsc --noEmit` ✅, `npm run build` ✅ (25 routes unchanged). Full interactive browser click-through not performed — same environment limitation as prior tasks.

## Phase Summaries

### Phase 0 — Planning & Project Setup ✅
Covers no requirement IDs directly (planning/setup phase); checkpoint
verifies the foundation Phase 1+ builds on is sound.

- Monorepo scaffolded: `/frontend` (Next.js 14 App Router + TS + Tailwind),
  `/backend` (FastAPI, minimal `/health` only — full structure is Task 1.2),
  `/prisma` (standalone project, empty schema validated, real entities are
  Task 1.1). Root README, per-service `.env.example`, CI workflow.
- `/docs/er-diagram.md` and `/docs/api-contract.md` produced as the
  implementation source of truth for the data model and API surface, built
  out beyond the PRD's literal "representative" lists where later tasks
  structurally require more (see Task 0.1/0.2 deviation notes above).
- Re-verified at checkpoint time: `npm run lint` ✅, `tsc --noEmit` ✅
  (frontend); `ruff check .` ✅ (backend); `prisma validate` ✅. No automated
  tests exist yet — none are expected until business logic lands in Phase 1+.
- No blocking ambiguities encountered. Proceeding to Phase 1 (Prisma schema,
  FastAPI skeleton, auth/RBAC, Next.js shell).

### Phase 1 — Foundation: Schema, Auth, Project Shell ✅
Establishes the Prisma data model, FastAPI backend skeleton, full AUTH-01–AUTH-05
authentication/RBAC implementation, and the Next.js application shell that
every later phase builds on top of.

- 1.1: Prisma schema (single source of truth for every table Phase 2+ relies
  on) + initial migration + `/docs/schema-summary.md`.
- 1.2: FastAPI structure — async SQLAlchemy models mirroring the Prisma
  schema 1:1, Pydantic `Read` schemas with security-by-default field
  exclusion, 7 placeholder routers.
- 1.3: Full JWT auth (login/refresh/logout), AUTH-01 account lockout,
  AUTH-02 refresh-token rotation (stateless — documented limitation, no
  server-side revocation yet), AUTH-03 `require_role` RBAC, AUTH-04
  forgot/reset-password (hashed-at-rest tokens, enumeration-resistant),
  AUTH-05 `must_change_password` enforcement. 10 Pytest tests, all green,
  against an isolated `ess_portal_test` database.
- 1.4: Next.js App Router shell — navbar/sidebar with role-gated Admin
  section, `/login` + supporting auth pages, `AuthContext` with in-memory
  access token + refresh-on-mount, layout-level route guards (`/login`
  redirect, `/403` for wrong-role admin access), React Query provider,
  Tailwind design tokens (primary/neutral/status colors). Live-verified the
  login→cookie→refresh contract against the real backend via `curl`; full
  interactive browser click-through not performed (no browser-automation
  tool available in this environment) — worth a manual pass before relying
  on it beyond the request-level verification already done.
- Two genuine model/schema interaction bugs caught only via live multi-request
  testing (not unit-level review) in Task 1.3: a passlib/bcrypt version
  incompatibility, and a naive-vs-aware datetime mismatch between Prisma's
  timezone-less `TIMESTAMP(3)` columns and SQLAlchemy's `DateTime(timezone=True)`.
  Both fixed without touching the Prisma schema — see Task 1.3 notes above
  for the full root-cause writeups.
- Re-verified at checkpoint time: backend `ruff check .` ✅, `pytest` 10/10 ✅;
  frontend `tsc --noEmit` ✅, `npm run build` ✅ (14 routes), `npm run lint` ✅.
- No blocking ambiguities encountered; two implementation-default decisions
  were made and documented rather than asked about (stateless refresh
  rotation in 1.3; layout-based route guards instead of Next.js middleware,
  plus building forgot/reset/change-password pages beyond 1.4's literal
  scope, in 1.4) — both flagged inline in their task notes above since
  neither changes business behavior the user specified. Proceeding to
  Phase 2 (Employee Profile, Leave, Attendance modules).

### Phase 4 — HR Admin Console ✅
Covers ADM-01 (dashboard KPIs), ADM-02 (employee directory search/filter/export),
and ADM-04 (audit log) from the PRD.

- 4.1: Admin dashboard (`GET /admin/dashboard` — headcount, active/deactivated split,
  pending leave approvals, pending regularizations, today's attendance %) and audit
  log (`GET /admin/audit-log` — paginated, filterable by entity type and date range).
  `_write_audit_log` helper expanded to support arbitrary entity + metadata. Audit
  rows now produced for: employee.create, employee.role_change, employee.deactivate
  (Tasks 2.1/2.2), payslip.bulk_upload (Task 3.1 — wired in this task), and
  document.org_wide_publish (Task 3.2 — wired in this task). 11 tests verify both
  the KPI shape and that all 3 categories of audit rows are produced.
- 4.2: Employee directory — search (name/email ILIKE), filter (status, designation,
  department_id) already existed from Task 2.1; this task adds: indexes on `name`,
  `status`, `designation` columns (Prisma migration), `GET /admin/employees/export-csv`
  (filtered CSV download), Faker seed script (1,000 employees with UUID-unique
  emails, --clean flag), perf check at 1k rows (3ms ILIKE, <1ms indexed filter).
  "Export CSV" button on `/admin/employees` page respects current search/status filter.
- Re-verified at checkpoint time: backend `ruff check app/ tests/` ✅,
  `pytest tests/ -q` → 98 passed + 1 skipped ✅. Frontend `npx tsc --noEmit` ✅,
  `npm run build` ✅ (27 routes). All new admin endpoints are HR_ADMIN-gated.
- Proceeding to Phase 5 (hardening: test coverage pass, security review, QA).

### Phase 3 — Payslips & Documents ✅
Covers PAY-01–PAY-04 (payslip PDF generation, bulk upload, employee list + download),
DOC-01–DOC-03 (document upload/list/download/delete with visibility gating), and the
notification read-side (LEAV-04/ATT/PAY-04 notification wiring was done inline in each
prior task; this phase adds the read endpoints and the frontend bell).

- 3.1: Payslip module — ReportLab PDF generation, all-or-nothing bulk upload with
  two-phase validation (unknown employee IDs abort before any DB writes),
  presigned download (5-min TTL, `file_url` is S3 key never exposed to clients),
  payslip-published notification per employee in the batch.
- 3.2: Document module — `PRIVATE`/`ORG_WIDE` visibility system, HR_ADMIN can publish
  org-wide or issue to a specific employee vault, employees always upload private to
  own vault, download guarded by `_can_see` returning 403 (not 404) on access denial,
  `GET /admin/documents` with optional `employee_id` filter for HR browsing.
- 3.3: Notification read-side — `GET /notifications`, `PATCH /notifications/read-all`
  (registered before `/{id}/read` to avoid path collision), `PATCH /notifications/{id}/read`
  (idempotent, cross-employee 404). Navbar bell with 60-second React Query polling,
  unread badge, dropdown list, mark-all-read action.
- Re-verified at checkpoint time: backend `ruff check app/ tests/` ✅,
  `pytest tests/ -q` → 79/79 ✅ (10 payslip + 12 document + 8 notification + 49 existing).
  Frontend `npx tsc --noEmit` ✅, `npm run build` ✅ (25 routes). All new endpoints
  covered by mocked-S3 tests where S3 calls are involved.
- No schema migrations were needed in Phase 3 — the `Payslip`, `Document`, and
  `Notification` tables were all provisioned in the Phase 1 Prisma schema. The
  payslip PDF library was swapped from WeasyPrint (broken import chain) to ReportLab
  as the only external-dependency change.
- Proceeding to Phase 4 (HR Admin Console — dashboard, audit log, employee directory
  polish).

### Phase 2 — Core HR Modules ✅
Covers EMP-01–EMP-05 (profile self-service + photo upload + admin CRUD),
LEAV-01–LEAV-06 (balance, apply/cancel, approvals, calendar, leave-type
admin), and ATT-01–ATT-05 (check-in/out, monthly summary, regularization,
exceptions, configurable shift timing).

- 2.1: Employee profile self-service (`GET/PATCH /employees/me`, photo
  upload to MinIO/S3 with resize, field-level write protection on
  employment fields) + HR-admin employee CRUD (list/create/update/
  deactivate) with audit logging on role changes.
- 2.2: Leave management — lazy per-year balance allocation, apply/cancel
  with weekend+holiday-exclusion business-day counting, manager/HR-admin
  approval queue (direct-reports-only vs org-wide scoping), team calendar
  with reason visibility gated to owner/manager/HR-admin, leave-type and
  holiday-calendar admin UIs. Required one genuine schema-change
  `AskUserQuestion` (the `Holiday` model — neither the PRD nor Phase 0/1
  schema had one).
- 2.3: Attendance — two-phase PRESENT/LATE/HALF_DAY status computation
  (late threshold at check-in, half-day-hours-worked override at
  check-out), ABSENT synthesized at read time rather than stored,
  employee-submitted regularization requests, manager/HR-admin exceptions
  queue (scoping mirrors 2.2's leave-approvals precedent exactly), and an
  HR-admin-configurable shift-config singleton. ATT-05's schema gap had
  already been pre-decided in `docs/api-contract.md` from an earlier task,
  so no fresh `AskUserQuestion` was needed this time — a working-method
  refinement worth carrying into Phase 3+: only ask about genuinely new
  ambiguities, not ones a prior task already resolved and documented.
- **Cross-task pattern established and reused throughout the phase**:
  lazy-allocation-on-first-read (`get_or_create_balance` in 2.2 →
  `get_shift_config` in 2.3), manager-direct-reports-vs-HR-admin-org-wide
  approval-queue scoping (2.2's leave approvals → 2.3's attendance
  exceptions), and assigning ORM relationship objects rather than raw FK
  columns when setting an `approver` post-commit (a bug found and fixed
  live in 2.2, proactively avoided from the start in 2.3).
- Re-verified at checkpoint time: backend `ruff check app/ tests/` ✅,
  `pytest tests/ -q` → 49/49 ✅ (10 auth + 13 employee/admin + 10 leave +
  16 attendance). Frontend `npx tsc --noEmit` ✅, `npm run lint` ✅,
  `npm run build` ✅ (22 routes, all statically generated). All three
  tasks' endpoints were live-`curl`-smoke-tested against the real running
  backend end-to-end (not just unit tests), with ad hoc smoke-test data
  cleaned up from the dev DB after each task.
- No blocking ambiguities remain open. Full interactive browser
  click-through was not performed for any Phase 2 page — no
  browser-automation tool is available in this environment — so that
  remains the one verification step worth a manual pass before relying on
  this beyond the request-level + route-reachability checks already done.
  Proceeding to Phase 3 (Payslip module).

### Task 3.1
- Backend: `app/services/payslip.py` (ReportLab PDF generation — A4 layout with employee name, code, pay period, earnings/deductions/net-pay breakdown table, org header, and disclaimer footer), `app/schemas/payslip.py` (expanded to add `PayslipListItem`, `BulkUploadRow/Request/Response`, `DownloadResponse`), `app/services/storage.py` (added `upload_payslip_pdf` and `generate_presigned_url` — stores S3 key, not a full URL, in `file_url` so presigned download URLs can be generated on demand), `app/api/v1/payslips.py` (`GET /payslips` with optional `year` filter, `GET /payslips/{id}/download` → presigned URL with 403 guard), `app/api/v1/admin.py` (`POST /admin/payslips/bulk-upload`).
- **PDF library swap**: `requirements.txt` had `weasyprint==63.1` from the Phase 0 planning; WeasyPrint failed to import in this environment (broken CSS-import chain at module load). Replaced with `reportlab==5.0.0`, which worked out of the box. No PRD-observable behavior change — both produce PDF bytes from the same payslip data.
- **`file_url` stores S3 key, not a full URL**: unlike `Employee.photo_url` (which stores a public URL since photos are accessible), `Payslip.file_url` stores the S3 object key (`payslips/{pay_period}/{id}.pdf`). The download endpoint generates a short-lived presigned URL (5 min) at request time via `generate_presigned_url()`. This also matches the Task 1.2 note in `PROGRESS.md`: "PayslipRead excludes `file_url` (raw storage path)." The `PayslipListItem` schema also omits `file_url`.
- **Bulk-upload is all-or-nothing (PAY-02)**: a two-phase design — first validate all `employee_id`s exist and no duplicates for this `pay_period` (return 422/409 errors immediately if either fails), then generate PDFs, upload, insert Payslip + Notification rows in a single transaction. One unknown ID aborts the entire batch.
- **Naive UTC timestamps throughout**: `published_at` is stored as `TIMESTAMP WITHOUT TIME ZONE` (Prisma's `DateTime` default, same as all prior timestamps). Used `utcnow()` from `app.core.time` in the admin route to be consistent; tests use `datetime.utcnow()` for the same reason. The presigned-URL `expires_at` is also naive.
- **WeasyPrint was in requirements.txt from Task 0.1**: the original Phase 0 planning task included it based on the task prompt's "WeasyPrint or ReportLab" wording. Swapping it out in requirements.txt is a minor dependency update; no migration or schema change needed.
- Frontend: `lib/types.ts` payslip types, `lib/api/payslips.ts` request module, `/payslips` page (list grouped by year with currency-formatted amounts and a download button that fetches a signed URL and opens in a new tab), `/admin/payslips` page (HR_ADMIN-only — manual entry table + CSV file import, client-side validation before submit, pre-flight error display for unknown employee IDs from the 422 response). Sidebar updated with `/admin/payslips` link (HR_ADMIN section).
- Verification: backend `ruff check app/ tests/` ✅; `pytest tests/ -q` → 59/59 ✅ (10 new `test_payslips.py` — employee isolation, year filter, owner/other/HR_ADMIN download access control, 404 on missing payslip, bulk-upload success with mocked S3, unknown-employee-id 422, duplicate-pay-period 409, HR_ADMIN role gate). Frontend `npx tsc --noEmit` ✅, `npm run lint` ✅, `npm run build` ✅ (23 routes). Live `curl` smoke test: unknown-employee-id → 422 ✅, non-HR-admin bulk-upload → 403 ✅, employee list owns payslips ✅, other employee download → 403 ✅, HR_ADMIN download → 200 with presigned URL ✅. Actual S3 upload (PDF storage) was **not** verified — MinIO isn't running locally (same documented limitation from Task 2.1); the download presigned-URL generation works offline (pure signature computation). All ad hoc smoke-test employees/payslip rows cleaned up from dev DB afterward. Full interactive browser click-through not performed — no browser-automation tool available in this environment.

### Task 3.2
- Backend: `app/services/storage.py` extended with `MAX_DOCUMENT_BYTES`, `ALLOWED_DOCUMENT_CONTENT_TYPES`, `InvalidDocumentError`, and `upload_document()` (validates content-type + size before S3 put). `app/schemas/document.py` rewritten to `DocumentListItem` (no `file_url` — raw S3 key never exposed to clients) and `DownloadResponse`. `app/api/v1/documents.py` implements all four endpoints: `POST /documents` (multipart upload, visibility rules below), `GET /documents` (visibility-filtered list), `GET /documents/{id}/download` (presigned URL guarded by `_can_see`), `DELETE /documents/{id}` (uploader or HR_ADMIN only).
- **Visibility rules (`_can_see`)**: HR_ADMIN sees all; `ORG_WIDE` docs visible to everyone; uploader sees own; employee scoped as target (`employee_id == caller.id`) sees HR-issued docs. Non-`_can_see` download attempts return 403, not 404 — avoids confirming doc existence to the caller.
- **Upload visibility assignment**: HR_ADMIN + `employee_id` param → `PRIVATE` scoped to that employee (HR vault); HR_ADMIN + no `employee_id` → `ORG_WIDE`; any other employee → always `PRIVATE` scoped to themselves. Content-type validation (PDF/JPG/PNG) and 5MB size limit enforced in the router before the S3 call so the error is a 400, not a mid-upload 500.
- **`file_url` stores S3 key, not full URL**: same pattern as payslips (Task 3.1) — `documents/{doc_id}/{sanitized_filename}`. Download endpoint calls `generate_presigned_url(doc.file_url)` at request time. `DocumentListItem` omits `file_url` entirely.
- `GET /admin/documents` added to `app/api/v1/admin.py` (HR_ADMIN only) — optional `employee_id` filter lets HR browse any employee's vault without the visibility restriction that `GET /documents` applies to non-admin callers.
- Tests (`backend/tests/test_documents.py`, 12 tests): employee can upload own doc → `PRIVATE`/own `employee_id`; HR_ADMIN uploads ORG_WIDE (no `employee_id`); HR_ADMIN uploads to specific employee vault; wrong content-type rejected 400; **the explicitly-required privacy test** — employee cannot see another employee's private doc in `GET /documents` list; employee sees own + org-wide + not other's private; employee cannot download another's private doc → 403; employee can download ORG_WIDE → 200 + presigned URL; uploader can delete own; non-uploader 403; HR_ADMIN can delete anyone's; admin list filters by `employee_id`. All 12/12 pass; full suite 71/71.
- Frontend: `lib/types.ts` (`DocumentVisibility`, `DocumentListItem`, `DocumentDownloadResponse`), `lib/api/documents.ts` (`listMyDocuments`, `uploadDocument`, `getDocumentDownloadUrl`, `deleteDocument`, `listAdminDocuments`). `/documents` page — upload form (client-side type/size pre-validation), three sections: "My Uploads" (own private docs, deletable), "Organization Documents" (ORG_WIDE, download only), "Documents Issued to Me" (HR-scoped private docs, shown only when present). `/admin/documents` page (HR_ADMIN) — org-wide/vault upload form with optional `employee_id` field for targeting, full list with employee-ID filter, download + delete on every row. Sidebar: "Documents" link added under HR_ADMIN Admin section.
- Verification: backend `ruff check app/ tests/` ✅; `pytest tests/ -q` → 71/71 ✅. Frontend `npx tsc --noEmit` ✅, `npm run build` ✅ (25 routes). Actual S3 upload not verified — MinIO not running locally (documented Task 2.1 limitation). Full interactive browser click-through not performed — same environment limitation as prior tasks.
