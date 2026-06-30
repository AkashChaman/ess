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
- [ ] 2.1 — Employee profile module (PROF-01 to PROF-05) — /employees/me, photo upload, admin CRUD, /profile, /admin/employees
- [ ] 2.2 — Leave management module (LEAV-01 to LEAV-06) — balance, apply/cancel, approvals, calendar, leave-type admin, /leave, /leave/approvals, /admin/leave-policy
- [ ] 2.3 — Attendance module (ATT-01 to ATT-05) — check-in/out, monthly summary, regularization, exceptions, status computation, /attendance, /attendance/exceptions

## Phase 3 — Payslips & Documents (Week 8-9)
- [ ] 3.1 — Payslip module (PAY-01 to PAY-04) — bulk upload + PDF gen, list, signed download, notifications, /payslips, /admin/payslips
- [ ] 3.2 — Document management module (DOC-01 to DOC-03) — upload, list, signed download, delete, /documents, /admin/documents
- [ ] 3.3 — Notifications — list/read/read-all endpoints, navbar bell + polling, wiring into Leave/Attendance/Payslip events

## Phase 4 — HR Admin Console (Week 9-10)
- [ ] 4.1 — Admin dashboard & audit log (ADM-01, ADM-04) — KPIs endpoint, AuditLog helper wired into prior sensitive actions, /admin/dashboard, /admin/audit-log
- [ ] 4.2 — Employee directory polish (ADM-02) — search/filter, CSV export, indexed query, 1k-record Faker seed + perf check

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
- [ ] Phase 2 checkpoint
- [ ] Phase 3 checkpoint
- [ ] Phase 4 checkpoint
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
