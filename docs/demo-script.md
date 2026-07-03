# ESS Portal — 10-Minute Demo Script

**Audience:** Project guide / academic reviewer  
**Duration:** ~10 minutes  
**Prerequisites:** Demo data seeded (`python scripts/seed_demo.py`), app running locally or deployed

**Demo accounts** (all use password `Demo@1234`):

| Role | Email |
|------|-------|
| Employee | `rahul.gupta@demo.ess` |
| Manager | `manager.eng@demo.ess` |
| HR Admin | `hradmin@demo.ess` |

---

## Segment 1 — Employee: Login & Dashboard (1 min)

**Talking points while navigating:**

1. Open the app. You are on the login page at `/login`. This is the only public route — all other pages redirect unauthenticated users here.

2. Enter `rahul.gupta@demo.ess` / `Demo@1234` → click **Sign in**.  
   > "The backend issues a short-lived JWT access token kept in memory — never in localStorage — and a httpOnly refresh cookie. The cookie automatically re-authenticates the user on page reload without re-entering credentials."

3. You land on `/dashboard`. Point out:
   - Leave balance widget ("Annual: 15 remaining")
   - Notification bell with unread badge (payslip and leave approval notifications from the seed data)
   - Sidebar navigation — only employee-facing modules are visible (no Admin section)

---

## Segment 2 — Employee: Apply for Leave (1.5 min)

1. Click **Leave** in the sidebar → **Apply** tab.

2. Select leave type **Casual Leave**, set dates two weeks from today, add reason `"Attending a family function"` → click **Submit**.  
   > "The backend validates: no date overlap with existing requests, days don't exceed remaining balance (6 days for Casual), and weekends + configured holidays are excluded from the count."

3. Switch to the **History** tab — the new request appears as **PENDING**.

4. Switch to the **Team Calendar** tab — approved leaves from colleagues are visible as colour blocks. Peer names are shown but reasons are hidden (privacy rule from the PRD).

---

## Segment 3 — Manager: Approve Leave (1.5 min)

1. Open a new browser tab / incognito window → log in as `manager.eng@demo.ess`.

2. The manager's sidebar includes **Leave Approvals**. Click it.  
   > "Managers see only requests from their direct reports. RBAC is enforced both at the route level and in the SQL query — a manager cannot fetch requests for employees outside their team."

3. Find Rahul Gupta's pending request → click **Approve**.  
   - Status badge flips to **APPROVED** instantly (optimistic UI update via React Query).

4. Switch back to the employee tab — the notification bell badge has incremented. Open it: "Your Casual Leave request … has been approved."

---

## Segment 4 — Employee: Attendance Check-In / Check-Out (1 min)

1. Back in the employee tab, click **Attendance**.

2. The large card shows today's date with **In: —  Out: —** and a green **Check In** button.  
   > "Check-in timestamps are recorded in server time, preventing clock-manipulation. A duplicate check-in on the same day is rejected with a clear error."

3. Click **Check In** → button becomes **Check Out**, time updates.

4. Scroll down to the monthly calendar grid — today's cell flips to PRESENT (green). Other days show the seeded PRESENT / LATE / ABSENT mix.

5. Click an ABSENT day from the seed data → the regularization form appears → type a reason → **Submit**.  
   > "The regularization request goes to the manager's Attendance Exceptions queue for approval."

---

## Segment 5 — Employee: View & Download a Payslip (1 min)

1. Click **Payslips** in the sidebar.

2. Three payslips are listed (April, May, June 2026) grouped by year, each showing pay period, gross, and net pay.

3. Click **Download** on any row.  
   > "The backend generates a short-lived (5-minute) presigned S3 URL at request time — the raw storage key is never exposed in the API response. An employee can only download their own payslips; cross-employee access returns 403."

4. The PDF opens — showing the payslip template with earnings, deductions, and net pay breakdown.

---

## Segment 6 — Employee: Documents (30 sec)

1. Click **Documents**.

2. Point out two sections:
   - **Organization Documents** — HR-published policies visible to all staff (HR Policy 2026, Code of Conduct, Leave & Attendance Guide)
   - **My Documents** — personal vault; click **Upload** to show the drag-and-drop uploader (5MB limit, PDF/JPG/PNG only)

---

## Segment 7 — HR Admin: Admin Console (2 min)

1. Open another incognito tab → log in as `hradmin@demo.ess`.

2. The sidebar now shows the **Admin** section. Click **Admin Console**.

**Dashboard (`/admin`):**
- 5 KPI cards: Total Headcount (27), Active employees, Pending Leave approvals, Pending Regularizations, Today's Attendance %.
- Recent audit activity feed (last 10 entries).
- > "All data is computed server-side on each load and is accessible only to HR_ADMIN role."

3. Click **Employees** → `/admin/employees`.

**Employee Directory:**
- Search box: type `"rahul"` → table filters live.
- Status dropdown: select **Active** → only active employees shown.
- Click **Export CSV** → file downloads with current filter applied.
- Click **New Employee** → modal opens with labelled form fields, first field auto-focused.
  > "Duplicate email returns 409; assigning a non-existent department returns 422 — all validated server-side with Pydantic."

4. Click **Audit Log** → `/admin/audit-log`.

**Audit Log:**
- Filter by entity: **Employee** → shows all create/role-change/deactivate events.
- Set a date range → pagination updates.
- > "Every sensitive action is immutable and timestamped with the acting user's ID. An HR admin cannot alter or delete audit entries."

---

## Segment 8 — Architecture Recap (1 min)

> "Let me close with a one-minute architecture summary."

**Three-tier flow:**

```
Browser (Next.js 14, App Router, TypeScript, Tailwind CSS)
   ↓  HTTPS REST calls  (axios, React Query for caching + optimistic updates)
FastAPI (Python 3.12, Pydantic v2, SQLAlchemy async)
   ↓  asyncpg
PostgreSQL 16  (schema owned by Prisma Migrate)
   ↑
S3-compatible object storage  (payslip PDFs, profile photos, documents)
```

**Key engineering decisions to call out:**

| Decision | Why |
|----------|-----|
| Access token in memory, refresh token in httpOnly cookie | Eliminates XSS token theft while keeping sessions transparent to the user |
| Prisma owns migrations; SQLAlchemy owns runtime queries | Prisma's type-safe schema + migration versioning; SQLAlchemy's async query flexibility — best of both |
| Presigned S3 URLs (5-min expiry) | Files stay private; no permanent public links; ownership checked server-side before URL is generated |
| `require_role()` + row-level ownership checks | Defense-in-depth — no endpoint relies on frontend-only guards |
| React Query with `refetchInterval` on notifications | 60-second polling keeps the bell badge fresh without a WebSocket overhead |
| DB indexes on `name`, `email`, `designation`, `status` | Employee search returns in <1s for 1,000 records (verified in the test suite) |

**Deployment:**  
Frontend → Vercel (zero-config Next.js).  
Backend → Render (Dockerized FastAPI, `render.yaml` blueprint in the repo).  
Database → Render Managed PostgreSQL, migrations applied with `prisma migrate deploy`.

> "All 15 Must-priority requirements are implemented and demonstrated in this walkthrough. The full requirement traceability table is at `/docs/traceability.md`."

---

## Timing Reference

| Segment | Content | Time |
|---------|---------|------|
| 1 | Login & dashboard | 1:00 |
| 2 | Apply for leave | 1:30 |
| 3 | Manager approve leave | 1:30 |
| 4 | Attendance check-in / regularization | 1:00 |
| 5 | Download payslip | 1:00 |
| 6 | Documents | 0:30 |
| 7 | HR Admin console (dashboard, directory, audit log) | 2:00 |
| 8 | Architecture recap | 1:00 |
| **Total** | | **~9:30** |
