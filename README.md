# ESS Portal

Employee Self-Service Portal — a web-based core HR platform for profile,
leave, attendance, payslip, and document self-service.

Source of truth for requirements: [`ESS_Portal_PRD.docx`](ESS_Portal_PRD.docx).
Build is tracked task-by-task in [`PROGRESS.md`](PROGRESS.md).

## Architecture

Three-tier monorepo:

- **`/frontend`** — Next.js 14 (App Router, TypeScript, Tailwind CSS). Renders
  the UI and talks to the backend over `/api/v1/*` REST endpoints.
- **`/backend`** — FastAPI (Python 3.12). Owns all business logic, auth, and
  validation. Reads/writes PostgreSQL through SQLAlchemy models that mirror
  the Prisma schema.
- **`/prisma`** — Standalone Prisma project. `schema.prisma` is the single
  source of truth for the PostgreSQL data model; Prisma Migrate generates
  versioned SQL migrations applied to the same database the FastAPI backend
  connects to.

```
Client (Browser)
   -> Next.js App Router (frontend/)
   -> FastAPI REST API (backend/)
   -> PostgreSQL (schema owned by prisma/schema.prisma)
```

## Prerequisites

- Node.js 20+ and npm
- Python 3.12
- A running PostgreSQL 16 instance

## Running locally

### 1. Database schema (Prisma)

```bash
cd prisma
cp .env.example .env   # set DATABASE_URL to your local Postgres instance
npm install
npx prisma migrate dev
```

### 2. Backend (FastAPI)

```bash
cd backend
cp .env.example .env   # set DATABASE_URL, JWT secrets, etc.
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Backend runs at http://localhost:8000. Health check: `GET /health`.
Auto-generated API docs: http://localhost:8000/docs.

### 3. Frontend (Next.js)

```bash
cd frontend
cp .env.example .env.local   # set NEXT_PUBLIC_API_BASE_URL
npm install
npm run dev
```

Frontend runs at http://localhost:3000.

### 4. Object storage (MinIO, for profile photos / documents / payslip PDFs)

```bash
docker compose up -d minio
docker run --rm --network host --entrypoint sh minio/mc -c \
  "mc alias set local http://localhost:9000 minioadmin minioadmin && mc mb -p local/ess-portal-files"
```

The backend's `.env.example` already points at `http://localhost:9000` with
the default `minioadmin`/`minioadmin` credentials. Without this running,
any endpoint that uploads a file (e.g. `POST /employees/me/photo`) returns
a 500 — everything else works without it.

## Project status

See [`PROGRESS.md`](PROGRESS.md) for the phase-by-phase task checklist and
build log.
