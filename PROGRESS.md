# ESS Portal — Build Progress

Source of truth: `ESS_Portal_PRD.docx` (v1.0) + `ESS_Portal_Task_Prompts.md`.
Tasks are worked strictly in phase order (0 → 6); within a phase, in task order.

## Phase 0 — Planning & Project Setup (Week 1-2)
- [x] 0.1 — Repository & monorepo scaffolding (frontend/, backend/, prisma/, README, .env.example, CI skeleton, health-check routes)
- [x] 0.2 — ER diagram & API contract draft (/docs/er-diagram.md, /docs/api-contract.md)

## Phase 1 — Foundation: Schema, Auth, Project Shell (Week 3-4)
- [x] 1.1 — Prisma schema (single source of truth) + initial migration + /docs/schema-summary.md
- [x] 1.2 — FastAPI project structure & DB access layer (models, schemas, empty routers, /health, /docs)
- [ ] 1.3 — Authentication & RBAC middleware (AUTH-01 to AUTH-05) — login, refresh, lockout, forgot/reset password, must_change_password, require_role dependency, Pytest coverage
- [ ] 1.4 — Next.js shell, routing, and auth integration (layout, navbar/sidebar, /login, AuthContext, route guards, React Query client, Tailwind tokens)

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
- [ ] Phase 1 checkpoint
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
