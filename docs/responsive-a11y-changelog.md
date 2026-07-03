# Responsive & Accessibility QA — Changelog

**Date:** 2026-07-02  
**Task:** 5.3 — Responsive & Accessibility QA  
**Breakpoints audited:** 375px (mobile), 768px (tablet), 1280px (desktop)

---

## Fixes

### 1. Mobile navigation — no nav at 375px (CRITICAL)
**Before:** `Sidebar` had `hidden sm:block` with no mobile alternative. At 375px users had zero navigation after landing on a page.  
**Fix:** Added `MobileDrawer` component to `Sidebar.tsx` — a full-height slide-over panel with a backdrop overlay that renders only on `< sm`. App layout now manages `drawerOpen` state and passes a toggle to `Navbar`. Drawer closes on link click, Escape key, or backdrop tap.

**Files changed:**
- [components/layout/Sidebar.tsx](../frontend/components/layout/Sidebar.tsx) — extracted `NavLinks`, added `MobileDrawer`
- [app/(app)/layout.tsx](../frontend/app/(app)/layout.tsx) — `drawerOpen` state, wires `MobileDrawer`, passes `onMenuToggle` to Navbar; `main` padding drops to `p-4` on mobile, `p-6` on sm+; added `overflow-x-hidden` to prevent child tables from blowing out the scroll width

### 2. Hamburger button in Navbar (CRITICAL, companion to fix 1)
**Before:** No way to open the drawer.  
**Fix:** Added hamburger button (`sm:hidden`) to the left of the logo in `Navbar`. Accepts `onMenuToggle` prop.

**Files changed:**
- [components/layout/Navbar.tsx](../frontend/components/layout/Navbar.tsx)

### 3. All table wrappers clip instead of scroll (HIGH)
**Before:** 12 pages had `overflow-hidden rounded-lg` wrapping `<table className="w-full">`. At 375px any table with 4+ columns overflowed the viewport, creating horizontal scroll on the body (layout shift + broken sticky positioning).  
**Fix:** Changed all 12 wrappers to `overflow-x-auto` and inner tables to `min-w-full` so the table can be wider than its container and scrolls within the card.

**Pages fixed:**
- `attendance/page.tsx`
- `attendance/exceptions/page.tsx`
- `payslips/page.tsx`
- `documents/page.tsx`
- `leave/page.tsx`
- `leave/approvals/page.tsx`
- `admin/page.tsx`
- `admin/audit-log/page.tsx`
- `admin/employees/page.tsx`
- `admin/payslips/page.tsx`
- `admin/leave-policy/page.tsx`
- `admin/documents/page.tsx`

### 4. `aria-expanded` and Escape key on dropdowns (MEDIUM)
**Before:** The notification bell and user account menu buttons had no `aria-expanded` attribute. Keyboard users had no way to close the dropdown with Escape.  
**Fix:**  
- Bell: added `aria-expanded={open}`, `aria-haspopup="true"`, Escape key handler  
- User menu: added `aria-expanded={menuOpen}`, `aria-haspopup="menu"`, `role="menu"` on the dropdown, `role="menuitem"` on Logout, Escape key + click-outside handler (reusing `menuRef`)

**Files changed:**
- [components/layout/Navbar.tsx](../frontend/components/layout/Navbar.tsx)

### 5. Modal accessibility — `role="dialog"`, `aria-modal`, `aria-labelledby`, label associations (MEDIUM)
**Before:** Both modals in `admin/employees/page.tsx` were plain `<div>` overlays with no ARIA semantics. Inputs were placeholder-only with no `<label>` elements, so screen readers couldn't identify fields. Errors had no `role="alert"`.  
**Fix:**
- Added `role="dialog"`, `aria-modal="true"`, `aria-labelledby` pointing at the modal `<h2>` (given explicit `id`)
- Each input now has a visible `<label>` with matching `htmlFor`/`id`
- Added `autoFocus` on the first input so keyboard focus moves into the modal on open
- Added `role="alert"` on inline error paragraphs so screen readers announce validation errors immediately
- Temporary password input type changed from text to `type="password"`

**Files changed:**
- [app/(app)/admin/employees/page.tsx](../frontend/app/(app)/admin/employees/page.tsx)

### 6. Fixed-width filter inputs overflow at 375px (LOW)
**Before:** `w-64` (256px) search inputs and filter rows used `flex gap-3` (no wrap) — overflowed the 375px content area.  
**Fix:** Changed to `w-full sm:w-64` and filter rows to `flex flex-wrap gap-3`. Header action rows changed to `flex flex-wrap ... gap-2`.

**Files changed:**
- [app/(app)/admin/employees/page.tsx](../frontend/app/(app)/admin/employees/page.tsx)
- [app/(app)/admin/documents/page.tsx](../frontend/app/(app)/admin/documents/page.tsx)

---

## Known Remaining Issues (Accepted Risk)

| # | Issue | Why accepted |
|---|-------|-------------|
| R1 | No skip-to-content link | Architectural change; keyboard users can still reach nav via Tab. Low-priority for an internal HR tool. |
| R2 | No full focus trap in modals | `autoFocus` covers the common case; Tab can escape the modal overlay. Full trap requires a library (e.g. `focus-trap-react`) — deferred to a future hardening pass. |
| R3 | Notification dropdown not keyboard-navigable with arrow keys | Dropdown items are `<button>` elements naturally reachable by Tab; arrow-key nav is a ARIA pattern enhancement, not a WCAG blocker. |
| R4 | Color contrast not formally measured | Status badge colors (`#16a34a`, `#d97706`, `#dc2626` on light backgrounds) were visually verified; formal WCAG AA measurement deferred. |
