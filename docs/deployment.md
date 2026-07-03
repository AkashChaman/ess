# ESS Portal — Production Deployment Runbook

> **Stack:** Next.js 14 (Vercel) · FastAPI (Render) · PostgreSQL (Render managed) · AWS S3 (or compatible)

---

## 1. Prerequisites

| Tool | Version |
|------|---------|
| Node.js | 20+ |
| Python | 3.12 |
| Prisma CLI | `npx prisma` (via project devDeps) |
| Git | any recent |
| Vercel CLI (optional) | `npm i -g vercel` |

---

## 2. Database — Provision & Migrate

### 2a. Provision (Render Managed PostgreSQL)
1. In the Render dashboard → **New → PostgreSQL**
2. Name: `ess-portal-db`, region: **Oregon** (same as the API service)
3. Copy the **Internal Database URL** (starts with `postgresql://`) — you'll use this as `DATABASE_URL` for the API service. For Prisma it needs the `postgresql://` scheme (not `+asyncpg`).

### 2b. Run migrations
Run from the repository root. Use the same `DATABASE_URL` but with the standard `postgresql://` scheme (Prisma uses `pg` driver, not asyncpg):

```bash
# From repo root
DATABASE_URL="postgresql://user:pass@host:5432/ess_portal" \
  npx prisma migrate deploy --schema=prisma/schema.prisma
```

This applies all versioned migrations in `prisma/migrations/` without running `migrate dev` (which would prompt interactively).

> **Production rule:** Never run `prisma migrate dev` against production — it can generate and apply new migrations interactively. Always use `prisma migrate deploy`.

### 2c. FastAPI DATABASE_URL (asyncpg scheme)
The FastAPI backend uses asyncpg, which requires the `postgresql+asyncpg://` scheme. When setting `DATABASE_URL` on Render, replace `postgresql://` with `postgresql+asyncpg://` in the API service's env vars.

---

## 3. Object Storage — AWS S3 Setup

1. Create an S3 bucket (e.g. `ess-portal-files-prod`). **Disable public access** on the bucket — all files are served via presigned URLs.
2. Create an IAM user with the policy below. Save the access key ID and secret.
3. Set bucket CORS to allow `PUT`/`GET` from your backend's domain.

**Minimal IAM policy:**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:PutObject", "s3:GetObject", "s3:DeleteObject"],
      "Resource": "arn:aws:s3:::ess-portal-files-prod/*"
    }
  ]
}
```

> **Alternative:** Cloudflare R2 is S3-compatible and has no egress fees. Set `S3_ENDPOINT` to your R2 endpoint URL and `S3_REGION` to `auto`.

---

## 4. Backend — Deploy to Render

The `render.yaml` at the repo root is a [Render Blueprint](https://render.com/docs/blueprint-spec). It provisions the API service automatically.

### 4a. Connect repo
1. Render dashboard → **Blueprints → New Blueprint Instance**
2. Connect the GitHub/GitLab repo
3. Render reads `render.yaml` and creates `ess-portal-api`

### 4b. Set secret env vars (not in render.yaml)
In the Render service dashboard → **Environment**, set these manually:

| Key | Value |
|-----|-------|
| `DATABASE_URL` | `postgresql+asyncpg://user:pass@host:5432/ess_portal` (Internal URL, asyncpg scheme) |
| `JWT_SECRET` | `python -c "import secrets; print(secrets.token_hex(64))"` |
| `JWT_REFRESH_SECRET` | separate token, same command |
| `FRONTEND_URL` | `https://your-project.vercel.app` (Vercel URL) |
| `S3_BUCKET` | `ess-portal-files-prod` |
| `S3_ENDPOINT` | leave empty for AWS; R2 endpoint for Cloudflare |
| `S3_ACCESS_KEY_ID` | IAM access key |
| `S3_SECRET_ACCESS_KEY` | IAM secret |

`COOKIE_SECURE=true` is already set in `render.yaml`.

### 4c. Verify
After deploy, hit `https://<render-url>/health` — should return `{"status": "ok"}`.

---

## 5. Frontend — Deploy to Vercel

Next.js on Vercel is zero-config. `frontend/vercel.json` adds security response headers.

### 5a. Import project
1. [vercel.com/new](https://vercel.com/new) → Import Git repository
2. Set **Root Directory** to `frontend`
3. Framework preset: **Next.js** (auto-detected)

### 5b. Set environment variable
| Key | Value |
|-----|-------|
| `NEXT_PUBLIC_API_BASE_URL` | `https://<render-url>/api/v1` |

Set it for **Production**, **Preview**, and **Development** scopes (use `http://localhost:8000/api/v1` for Development).

### 5c. Deploy
Click **Deploy**. Vercel builds and deploys automatically.

---

## 6. CORS & Cookie Wiring

After both services are live:

1. **Update `FRONTEND_URL`** on the Render service to the exact Vercel URL (including scheme, no trailing slash). This is what CORSMiddleware uses for `allow_origins`.
2. **Redeploy the API** after changing `FRONTEND_URL` — Render does not hot-reload env vars.
3. Verify the cookie flow:
   - Log in from the Vercel URL → browser receives `Set-Cookie: refresh_token=...; HttpOnly; Secure; SameSite=Lax`
   - On page reload the frontend calls `POST /api/v1/auth/refresh` — if the cookie is sent cross-origin, CORS and `withCredentials=true` on the axios client must both be correct.

> **Domain note:** Vercel preview deployments get unique URLs (e.g. `ess-portal-git-pr-123.vercel.app`). The cookie's `SameSite=Lax` policy means the refresh cookie won't be sent from a different subdomain. For previews, set `NEXT_PUBLIC_API_BASE_URL` per-preview or accept that auth won't work in preview branches.

---

## 7. Smoke Tests — Post-Deploy Checklist

Run these against the live deployment after every production deploy:

- [ ] `GET https://<api>/health` → `{"status":"ok"}` and HTTP 200
- [ ] Login as an employee → redirect to `/dashboard`, access token in memory
- [ ] Page refresh → silent re-auth via refresh cookie (no redirect to /login)
- [ ] Apply a leave request → appears in leave history with PENDING status
- [ ] Log in as manager → approve leave → employee sees APPROVED in history
- [ ] Check in/out → attendance record created for today
- [ ] Download a payslip (HR_ADMIN bulk-uploads one first) → presigned URL opens PDF
- [ ] Visit `/admin` as a non-HR_ADMIN user → redirected to `/403`
- [ ] HR_ADMIN: create an employee → employee can log in
- [ ] HR_ADMIN: audit log shows the create action
- [ ] Upload a document → download link works within 5 minutes; link expires after

---

## 8. Rollback

Render keeps the previous deploy. If a deploy is bad:
1. Render dashboard → **Deploys** → select previous successful deploy → **Redeploy**

For database schema issues:
- Prisma does not auto-rollback migrations. For a bad migration, write a compensating migration (`prisma migrate dev --name rollback_xxx`) and deploy it.
- Never drop columns in a zero-downtime deploy without first making the application code tolerant of the old schema.

---

## 9. Generating Production Secrets

```bash
# JWT secrets — run twice, use different values for jwt_secret and jwt_refresh_secret
python3 -c "import secrets; print(secrets.token_hex(64))"
```

Never reuse dev secrets in production. Never commit secrets to the repository.
