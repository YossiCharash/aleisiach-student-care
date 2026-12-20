# CLAUDE.md — Cloud Student Care System ("Aleisiach")

> This file is the project's source of truth for Claude Code and for every developer.
> It holds: the project vision, the technology stack, and every rule that must be kept
> throughout development.
> **The stack in §2 is LOCKED** (confirmed with the user). Changing it requires an explicit
> decision recorded here.

Design source: Claude Design — file `Student Care System.dc.html`.




## 1. Technology Stack — **LOCKED**

> Confirmed with the user. Tuned for: a cloud app, Hebrew RTL, role-based access, sensitive data,
> and PDF export. Two separate apps: a **Vite React SPA** frontend and a **FastAPI** backend.

### Frontend — **Vite React SPA**
- **Build/framework:** **Vite** + **React 18** + **TypeScript** (pure single-page app; no SSR,
  no Node server — talks to the FastAPI backend over HTTP).
- **Styling:** Tailwind CSS + RTL support (`dir="rtl"`, logical properties / `tailwindcss-rtl`).
- **Component library:** shadcn/ui / Radix.
- **State / data fetching:** TanStack Query (React Query).
- **Forms:** React Hook Form + Zod (validation).
- **Typography:** aleisiach.org uses **Tubic** (commercial Hebrew font, Fontef). Free fallback
  **Heebo** (OFL, already loaded by the site, similar geometric Hebrew sans). Final choice for
  UI + PDF embedding is deferred (see §6).
- **Brand colors:** primary **green** `#3F8420` (deep, white-text-safe; light-lime `#85C441`
  kept as the positive/secondary accent), neutrals black/white + grays `#333333` / `#5C5C5C`.
  Use these as the Tailwind theme tokens — not generic defaults. (Changed 2026-08-30 per user
  decision: green is now the primary color, replacing the original raspberry/magenta `#CC3366`.)

### Backend / Data — **Python (FastAPI)**
- **Language:** Python 3.12+ , fully **OOP**, following **SOLID** and appropriate **design patterns**
  (Repository, Service, Dependency Injection, Strategy where it fits).
- **Framework:** **FastAPI** — async, Pydantic-native, first-class DI, maps cleanly to the layered
  structure below.
- **Validation / models:** **Pydantic v2** for all schemas and DTOs; **pydantic-settings** for
  configuration. Everything that crosses a boundary is a typed Pydantic model — no loose dicts.
- **ORM:** SQLAlchemy 2.0 (typed, class-based models).
- **Migrations:** Alembic.
- **Database:** PostgreSQL.
- **Files (scans/documents):** object storage (S3-compatible) — not in the DB.
- **Layering (mandatory):** top level = `routes · service · client · schema · models ·
  configuration · errors · utils`. Each of the **latter** layers (`schema`, `models`,
  `configuration`, `errors`, `utils`) is split internally by the consuming layer —
  `routes / service / client`. See `ARCHITECTURE.md` §2.

### Additional capabilities
- **PDF export / print:** **server-side in Python (WeasyPrint)** for every document — consistent,
  RTL-correct Hebrew output. **All PDFs share one branded template** (`DocumentShell`, ADR-032):
  green header band with the עלי שיח logo + title + institution, a metadata card (student name ·
  content date when present · issue date · "הופק על ידי" = the exporting user) and a per-page footer
  with page numbers. Each file downloads as **`<שם התלמיד> - <שם הטופס>.pdf`**. Restyle the whole
  system by editing that one file — never add a per-document layout. (Hebrew font choice: §6.)
- **Auth:** see section 3 — **username + password** for all users, manager-provisioned via email
  invitation, with password change and forgot-password reset. Requires an email-sending service.
- **Error handling & alerting:** central typed-error handling with a consistent Hebrew
  `ErrorResponse` envelope; every **unexpected** error is logged with a `reference` id and pushes a
  **WhatsApp alert** (metadata only, no PII) via a pluggable `WhatsAppNotifier` (`console` default /
  `webhook` prod). See §4 rules 22–25 and `ARCHITECTURE.md`.

### Tooling
- **Frontend package manager:** **pnpm**.
- **Python deps/env:** **uv**.
- **Lint / format:** Frontend — ESLint + Prettier · Backend — Ruff + Black + mypy (type checking).
- **Testing:** Backend — **unit tests for every new component** (pytest runner, which also runs
  `unittest.TestCase` classes); Frontend — Vitest + React Testing Library; Playwright for E2E.
- **CI/CD:** **GitHub Actions is the single source of truth for checks** — every push and PR runs
  the full suite for **both** backend (ruff · black · mypy · pytest) and frontend (lint · typecheck ·
  Vitest · build · Playwright E2E); a red suite blocks merge. **No local git hooks** — checks run in
  CI, not on developer machines.
- **Hosting:** frontend — static host (Vercel/Netlify/any static/CDN); backend — **containerized
  FastAPI** (Railway / Fly.io / any container host); PostgreSQL — managed instance.

---

## 3. Auth & Roles Model — **password-based (decided)**

### Multi-tenancy — the system serves several institutions (decided 2026-09-02)

One deployment serves many **institutions**. Every institution-owned row carries an
`institution_id`, and a signed-in user sees **only their own institution** — students, classes,
staff, taxonomy, settings and audit log alike. Cross-institution access answers **404**, never 403.

A fourth role, **`super_admin`**, is the only account without an institution. It manages the list
of institutions (create · rename · deactivate · reactivate) and invites each institution's first
manager. It has **no access to any institution's data** — not students, not meetings, not the
social-worker note, in any institution.

Isolation is enforced server-side in three layers and must stay that way: the session carries the
bound institution, a global ORM filter applies it to every read and stamps every write, and
composite foreign keys make a cross-institution link impossible in the database. See ADR-018.

**Network managers** (ADR-049, 2026-12-15): the super admin may grant a `manager` access to
any number of other institutions: from the **"מנהלי רשת"** dialog on the institutions console, pick
a manager from the list of all active managers and tick the institutions. The manager then picks the
**active institution** from the sidebar and works there as a **full manager**, one institution at
a time — there is no combined view. In a granted institution the network manager is listed as a
member (marked "מנהל רשת", not editable by the local managers) and may be chosen as a signer or
responsible user. Access is re-checked on every request.

Usernames are unique platform-wide (so the login screen needs no institution field); e-mail is
unique **within** an institution.

The original username + national-ID flow is **dropped**. **National ID (ת"ז) is not an auth
factor** — it remains only as a Tab 4 student data field. Login is **username + password** for all
users.

**Provisioning (manager only):** Settings → **Users area** — the manager adds/removes users. When
adding, the manager provides, per user, **full name · email · role · class** (class only for
instructors) and can add several at once (a list). Each added user is emailed an **invitation
link**.

**Invitation acceptance:** the link opens a page where the user sets a **username + password
(+ confirm)** — this becomes their login credential and activates the account.

**Login:** username + password.

**Change password:** self-service, in the **"my account"** tab on the Settings page (reachable by
every role; the management tabs stay manager-only).

**Forgot password:** on the login page → enter email → **if it exists**, a password-reset email is
sent. The UI shows the **same neutral message either way** (no email-enumeration leak).

**Security requirements (mandatory):**
- Passwords hashed with **bcrypt/argon2** — never stored or logged in plaintext.
- Invitation and reset links use **single-use, time-expiring tokens** (store only a token hash).
- **Rate-limiting + lockout** on login and on forgot-password.
- Reasonable session length/expiry; log out invalidates the session.

### Permission matrix
**Exactly three roles** (decided): `manager`, `instructor`, `professional_teacher`. There is
**no separate social-worker role** — the social-worker note (Tab 3) is written by managers (the
manager *is* the social worker; every manager may write it).

All rows below are scoped to the acting user's institution. The `super_admin` column is absent
on purpose: it has no access to any of these.

| Capability | Manager | Instructor | Professional teacher |
|---|---|---|---|
| Student list | All in the institution | Own class only | All in the institution |
| Tab 1 — Program | Read/Write | Read/Write (own class) | Read |
| Tab 2 — Team meetings | Read/Write | Read/Write | Read |
| Tab 3 — Social-worker note | Read/Write | **Blocked** | **Blocked** |
| Tab 5 — Functional report (Form 33) | Read/Write | **Blocked** | **Blocked** |
| Medical information summary | Read/Write | **Blocked** | **Blocked** |
| Reception report (Form 39) | Read/Write | **Blocked** | **Blocked** |
| Incident report (Form 35) | Read/Write · archive | Read/Write (own class) | Read |
| Risk management | Read/Write · archive | Read/Write (own class) | Read |
| Health-professions documentation | Read/Write · archive | Read/Write (own class) | **Read/Write** (all students) |
| Tab 4 — identity · diagnoses · communication/preferences | All | Own class | Read |
| Tab 4 — guardianship & legal status (sensitive) | All | Own class | **Blocked** |
| Settings — management (users · classes · taxonomy · diagnoses · risk domains · health domains · Tab 4 headings) | ✔ | ✘ | ✘ |
| Settings — "my account" tab (change own password) | ✔ | ✔ | ✔ |
| Institutions console | ✘ | ✘ | ✘ |

> **Professional teacher = read-only everywhere** (decided) — **one exception: the
> health-professions documentation tab, which every role writes** (ADR-041, 2026-11-10): sees all students, reads Tabs 1, 2
> and the non-sensitive part of Tab 4; blocked from Tab 3, Tab 5 and from the guardianship/legal-status
> section of Tab 4; no write anywhere; no management Settings (may still open the Settings page
> to reach the **"my account"** tab and change their own password).

---

## 4. Working Rules — binding for Claude Code

1. **Do not add or change any feature/field/screen without asking first.** If something is
   undefined — stop and ask. This is the most important rule, straight from the brief.
2. **Do not invent missing information.** When a data source, field structure, or permission
   rule is missing — ask, don't assume.
3. **Hebrew and RTL everywhere.** All UI, error messages, and content in clear, correct Hebrew.
4. **Desktop only** — don't invest in mobile responsiveness unless asked.
5. **Match Aleisiach branding** — colors/font per aleisiach.org, not generic defaults.
6. **Dynamic taxonomy** — never hard-code labels/skills/solutions. They come from the DB and
   are managed on the Settings page.
7. **Sensitive-data security** — never log national IDs/diagnoses/guardianship details; never
   expose data beyond the user's permission; enforce permissions server-side too (not only in UI).
   **Never let data cross institutions** — a new table that belongs to an institution carries
   `institution_id` and inherits `TenantScoped`; a new query that does not go through the ORM
   entity filter (a raw aggregate, a column-only select) filters by institution explicitly.
   **Deletion is archive-only by default** (soft-delete, manager only). The **one exception**
   (added 2026-09-23, ADR-031) is a deliberate **permanent hard delete**: a **manager** may
   permanently delete a **student in their own institution** with all its history, and a
   **super_admin** may permanently delete an **institution** with all its data. Each is
   irreversible, gated behind **re-entering the acting user's own password** (verified server-side),
   and never cascades across institutions. **Audit log records every change**
   (create/update/archive/**delete** of student/details/meeting/taxonomy/permission) — actor + what
   changed + when; reads are not logged, and raw sensitive values are never written to the log. (A
   student purge writes a final `delete` audit entry; an institution purge removes that
   institution's audit log along with the rest of its data.)
8. **Demo data only** during the prototype phase; do not enter real student data.
9. **Consistent terminology** — the end-user term is **"student" (תלמיד)** (not ward/patient).
10. **Ask before irreversible actions** (deletion, destructive migrations, permission changes).

### Engineering & workflow rules (backend)
11. **OOP + SOLID + design patterns.** Backend is written in classes, single-responsibility,
    dependency-inverted (inject dependencies, don't `new` them inside services). Prefer known
    patterns (Repository, Service, Factory, Strategy) over ad-hoc code.
12. **Pydantic at every boundary.** Requests, responses, config, and inter-layer DTOs are typed
    Pydantic models — never raw dicts.
13. **Layered structure is mandatory.** Code lives in `routes / service / client / schema /
    models / configuration / errors / utils`, each further split by domain. A layer only depends
    downward (routes → service → client/models); no upward or sideways imports.
14. **Branch per session/topic.** Each work session starts on a **new branch** named by its
    topic: `feature/<topic>` for new work, `bug/<topic>` (or `fix/<topic>`) for fixes. Never
    commit directly to the main branch.
15. **Every new component ships with a unit test**, created together with the code. No new
    service/route/util without its test.
16. **Tests must pass in CI on every upload.** GitHub Actions runs the full suite on every push and
    PR; a failing suite blocks the merge. CI is the enforcement point — there are no local git hooks,
    so run the relevant checks yourself before pushing when you want fast feedback.
17. **Clean, readable code is a top priority.** Express intent through clear names and small
    functions — **no comments except where there is no other choice** (e.g. a non-obvious
    workaround). No commented-out code, no narrating comments.
18. **Full typing, always.** Every function argument is typed, every variable has a defined type,
    and **every function declares an explicit return type**. `mypy` must pass.
19. **DTO for repeated value groups.** Any group of **3+ values used together more than once**
    becomes a dedicated **Pydantic DTO** (in `schema/`), not passed around as loose args/dicts.
20. **One class / one model per file.** Each class lives in its own file; each model type has its
    own separate file.
21. **Configuration-first, minimal hard-coding.** Every configurable setting lives under
    `configuration/`, organized into folders by area. Avoid hard-coded values in the code —
    the only exception is a value that should **never** change (a true constant). Anything that
    could vary by environment, deployment, or business decision is configuration.

### Error handling & alerting rules (binding)
22. **Typed exceptions only — never bare `Exception`/`raise ValueError` across a boundary.** Every
    expected failure is a dedicated subclass of `AppError` (in `errors/service/`, one class per
    file) carrying a stable machine `code`, an HTTP `status_code`, and a clear **Hebrew** end-user
    `message`. Services raise these; routes never build error responses by hand.
23. **Every error crosses the HTTP boundary as the `ErrorResponse` envelope** (`schema/routes/`):
    `{ code, message, reference?, fields? }`. All error responses go through the central handlers
    in `errors/routes/error_handlers.py` — `AppError`, `RequestValidationError` (→ `fields`),
    `HTTPException`, and a catch-all `Exception`. No route returns an ad-hoc error dict.
24. **Unexpected errors are safe, traceable, and never leak internals.** The catch-all handler
    returns HTTP 500 with a generic Hebrew message **plus a short `reference` id**; the full
    exception + traceback is logged server-side under that id. Never expose stack traces, SQL,
    internal messages, or sensitive values (national IDs / diagnoses / guardianship) in a response
    **or** in an alert — see rule 7. Business errors (`AppError`, 4xx) are expected and are **not**
    alerted; only unexpected 500s are.
25. **Every unexpected error fires a WhatsApp alert** via `ErrorAlertService` → the
    `WhatsAppNotifier` abstraction (`client/whatsapp/`, Strategy: `console` default /
    `webhook` prod, selected in `Bootstrap`, configured under `configuration/notifications/`).
    The alert carries **metadata only** (reference · error type · method · path · environment ·
    timestamp) — never the exception's free-text message, request bodies, or PII; the full
    exception + traceback stays in server-side logs, retrievable by `reference`. **Alerting must
    never mask the original error:** notifier failures are caught and logged, not propagated.

---

## 5. Screen Map (for tracking)

- **Login screen** — username + password + a "forgot password" link. (2–3 design variations.)
- **Institutions console** (`super_admin` only) — the list of institutions with their user and
  student counts and contact person; create an institution (name · first manager's name
  and e-mail · optional contact), edit name and contact, re-send a pending manager invitation,
  manage **network managers** (pick a manager, tick any number of institutions — ADR-049),
  deactivate and reactivate, and **permanently delete an institution with all its data**
  (password-confirmed, irreversible — ADR-031). Shows no institution content beyond the managers'
  names and e-mails in the network-managers dialog.
- **Invitation-acceptance screen** — reached from the email link; set username + password (+ confirm).
- **Forgot-password screen** — enter email; neutral confirmation message either way.
- **Main screen** — top-right: worker name + list of students assigned to their class, grouped by
  workshop, with a **search box** that filters the list by student name; clicking a student →
  student screen.
- **Student screen (tabs).** The tabs are numbered below by their logical identity (matching the
  §3 permission matrix). The UI display order (decided 2026-09-08; reception report inserted
  2026-09-15, ADR-026; supported-employment appended 2026-09-15, ADR-027; medical summary inserted
  2026-11-10, ADR-038) is: **details · medical information summary (managers only) ·
  reception report (managers only) · program · team meetings · social-worker note ·
  functional-report summary · incident report · risk management · health-professions documentation · supported employment (managers only)**, and **details is the
  default tab**.
  - **Medical information summary** (סיכום מידע רפואי — "מידע ונתונים בריאותיים"): a
    **manager-only** tab (read + write manager-only; instructors and professional teachers are
    blocked, so the tab is hidden and the API answers 403), placed **second, right after details**.
    A **dated, versioned series** (ADR-040): a **"סיכום מידע רפואי חדש"** button opens the form
    **prefilled from the latest summary** with a **date picker** (defaults to today); saving appends a
    new dated summary to the **history** (newest first). A manager may **edit** a summary (date/author
    stay) and **delete** one — **archive-only**. **PDF per summary** and a **combined report across all
    dates**. (Changed 2026-11-10 — superseded one record updated in place.) Identity (שם · ת"ז · תאריך לידה · כתובת)
    is **auto-filled** from the student + Tab 4 details; phone and "מתגורר ב" are typed. Option rows
    (ניידות, הבנה, דיבור, ראייה, שמיעה, אכילה, דיאטה, שליטה על סוגרים …) are **multi-select
    checkboxes**; yes/no questions (אפילפסיה, תחלואה כפולה, גסטרוסטום, ביטוח נוסף) are כן/לא; plus
    free-text medical history, "חשוב לדעת" and contacts/caregivers. The filler is the manager who
    saves; the PDF has an empty signature line. Server-side **WeasyPrint PDF** through the shared
    `DocumentShell`. (Added 2026-11-10, ADR-038.)
  - **Reception report** (דוח קבלה — טופס 39): a **manager-only** tab (read + write manager-only;
    instructors and professional teachers are blocked, so the tab is hidden and the API answers
    403), placed **right after details**. **One stored report per student, updated in place**,
    modeled on the client's Form 39 ("עדכון קליטת מקבל שירות"). A **פרטי קליטה** block —
    identity (שם · ת"ז · תאריך לידה) **auto-filled** from the student + Tab 4 details, plus
    תאריך ועדת קבלה · משתתפי ועדת קבלה · תאריך קליטה · סיכום ועדת קבלה · המלצות הוועדה · סמל
    מסגרת · סמל תעריף — and a **בקרת תהליך** checklist of five items, each **בוצע/לא בוצע + הערה**.
    Issuer ("נכתב על ידי") and date are auto-captured from the manager who saves. Server-side
    **WeasyPrint PDF** export in the app's own layout (no ISO logos / fixed org headers). (Added
    2026-09-15, ADR-026.)
  - Tab 1 — **Program** (תוכנית קידום): split into **two sub-tabs** with **two separate stored
    documents** (**managers write any student; instructors write students in their own workshop**;
    professional teachers read only). (Changed 2026-09-10, ADR-025 — Tab 1 write opened to
    instructors, scoped to their workshop; the workshop scope is enforced server-side, so an
    instructor writing another workshop's student answers 404.)
    - **Sub-tab A — foci** (מוקדי כוח ומוקדים לחיזוק): one current **rating-only** document per
      student. Created/edited via a **"יצירת/עריכת מוקדים"** button opening the accordion (label →
      sub-label → skill) where each skill is rated by **checking one of three rows** — top = green
      (strength), middle = yellow, bottom = red → area to strengthen. Each row shows the skill's
      **own rating description** (authored per skill in Settings — ADR-023 — replacing the fixed
      עצמאי/בהשגחה/בתלות labels).
      **No solutions here** — the sub-tab shows only strengths and areas to strengthen, with no
      solution text. (Uses program-only rating components — the meeting form of Tab 2 is unchanged.)
      **PDF export** (download + print) of the current foci — strengths list + areas to strengthen
      with their rating (server-side WeasyPrint, shared `DocumentShell`; added 2026-11-04).
    - **Sub-tab B — personal plan** (תוכנית אישית): a **dated, versioned series**. Shows the latest
      plan or "אין תוכנית" + a **"יצירת תוכנית"** button. Creating a plan pulls the **latest foci's
      areas to strengthen** and lets the manager pick the **solution paths** (sourced from Settings,
      **scoped to each area's rating** — yellow shows yellow solutions, red shows red — ADR-023)
      per area; it saves as a new version **stamped with its date**, pushing the previous plan into
      **history** (a **"היסטוריה"** button reveals past versions). A plan snapshots **only the areas
      to strengthen + their chosen solutions** (green strengths live only in sub-tab A). **PDF
      export** per version and a **combined report across all dates** (server-side WeasyPrint).
    (Changed 2026-09-09, ADR-021 — superseded the single dateless program document of ADR-019:
    solutions moved out of the foci into versioned, dated plans with history and reports; team
    meetings still do not feed Tab 1.)
  - Tab 2 — **Team meetings** (organized **by date**): a **"ישיבת צוות חדשה"** button opens a form
    that shows the student's **current areas-to-strengthen and personal plan read-only** (a frozen
    snapshot taken at that moment), a **participants** (משתתפים) field, and a large **summary**
    (סיכום) free-text field, plus a **date picker** (defaults to today). **Participants** is stored
    as a single string; on the form a **manager** may tick names in a **staff dropdown** (the
    institution's active managers and instructors — 2026-11-24) to add or remove them, or type any
    names freely, while an instructor sees the free-text field only. On
    screen the snapshot shows **only תוכנית אישית — both מוקדי כוח and מוקדים לחיזוק are hidden**
    (both still stored in the snapshot, but the PDF now prints **only תוכנית אישית** too — ADR-034).
    The form also shows the
    **previous meeting for reference** (its summary, read-only, plus a **link** that opens that
    meeting's תוכנית אישית in a floating dialog — the plan is not shown inline; 2026-11-04), when
    one exists.
    Saving stores the meeting with its dated snapshot; the history is a grid of **date tiles** —
    clicking a tile opens a **floating dialog** showing that meeting's participants, plan and
    summary, with an **edit** action (participants + summary; the snapshot stays frozen) and a
    **per-meeting PDF** export. (Changed 2026-09-09, ADR-022 — replaced the earlier accordion rating
    form + solutions; team meetings still do not feed Tab 1, they read from it. On-screen strengths
    hidden + previous-meeting reference added 2026-09-22, ADR-028; on-screen narrowed to the plan
    only 2026-09-22, ADR-030. Participants field + date-tile/floating-dialog history added
    2026-09-24, ADR-033.)
  - Tab 3 — **Social worker note** (organized **by date**): a **dated, append-only series of
    notes** (not a single editable note). A **"הערה חדשה"** button opens a form with a **date
    picker** (defaults to today) and a free-text note; saving appends a new dated entry, and the
    history lists entries newest first, each showing its date + author. A manager may **edit an
    entry's text** (date/author stay) and **delete** an entry — **archive-only** (soft-delete,
    retained in the audit log). **PDF export** per entry and a **combined report** of all the
    student's social-worker summaries (server-side WeasyPrint). Written by managers (manager =
    social worker); **manager-only** — instructors and professional teachers are blocked, so the
    tab is hidden and the API answers 403. (Changed 2026-09-09, ADR-024 — superseded the
    single-note-per-student shape; instructor read removed 2026-11-12, ADR-042.)
  - Tab 4 — **Student details**: basic identity (incl. an **optional student phone**, ADR-045) · emergency contacts & guardianship · official
    medical/functional diagnoses · + additional headings (5+) stored in **normalized tables**
    (`extra_section_type` + `student_extra_section`); the heading text is configurable in Settings.
    Exact heading names to be supplied by the user (draft reading was 5. preferred communication
    channel · 6. prior educational/occupational background · 7. preferences & sensitivities).
    The **details PDF and the on-screen view both omit empty fields**, and drop a section (its
    header / card) when all its fields are empty. The **"תיאור המגבלה" field was removed** (field +
    its taxonomy option category). (Both 2026-09-22, ADR-029.)
  - Tab 5 — **Functional report** (דוח תפקודי): a **manager-authored form** modeled on the
    client's official **"טופס 33"** — a **dated, versioned series** (ADR-036): a **"דוח תפקודי
    חדש"** button opens an **empty** form with a **date picker** (defaults to today); saving appends
    a new dated report to the **history** (newest first). A manager may **edit** a report's sections
    (date/author stay) and **delete** one — **archive-only**. **PDF export per report** and a
    **combined report across all dates**. (Changed 2026-11-10 — superseded the single report updated
    in place.) Six
    free-text sections (רקע כללי · התחום התעסוקתי · התחום ההתנהגותי-רגשי · התחום התקשורתי-חברתי ·
    תחום עצמאות וכישורי חיים · סיכום והמלצות). The identity header (שם · ת"ז · תאריך לידה) is
    **auto-filled** from the student + Tab 4 details; the issuer ("נכתב על ידי") and date are
    **auto-captured** from the manager who saves; an optional **"חתום על ידי"** picks **one or more**
    of the institution's active users (any role) as signers (defaults to the saving user; shown on
    the card and in the PDF when set — ADR-046, multi-signer ADR-048). The **PDF does not print "נכתב על ידי"** — only "חתום על
    ידי" (when set) and the shared header's "הופק על ידי" (ADR-047; the card still shows the
    author). **Manager-only** — instructors and professional
    teachers are blocked, so the tab is hidden and the API answers 403 (ADR-044, 2026-11-15; was read
    only for both). Server-side **WeasyPrint PDF** export. (Changed
    2026-09-08, ADR-020 — superseded the earlier read-only surfacing of the Tab 4 emotional-identity
    and communication cards; those cards stay in Tab 4.)
  - **Incident report** (אירוע חריג — טופס 35): placed **after the functional report**. A **dated,
    versioned series** like Tab 5: a **"דיווח אירוע חריג חדש"** button opens the Form 35 fields —
    event date (default today) · time · place · reporter · internal/external type · nature of the
    event (multi-select + "אחר" text) · description (required) · staff present · affected service
    recipients · warning signs · actions taken · "referred to" decision (multi-select + "אחר" text) ·
    reasons · manager-updated date/time · four lessons-learned fields · form filler role (no filler name) ·
    an optional **"חתום על ידי"** — **one or more** of the institution's active users (any role)
    (defaults to the saving user; shown on the card and above the PDF signature line
    — ADR-046, multi-signer ADR-048). The
    **recipient line (שם + ת"ז) is auto-filled** from the student. History newest first, **edit**,
    archive-only **delete (manager only)**, **per-report + combined PDF** with an empty signature line.
    **Managers write any student; instructors write their own workshop's students; professional
    teachers read.** (Added 2026-11-10, ADR-037.)
  - **Risk management** (ניהול סיכונים): placed **after the incident report**. A **dated, versioned
    series**: a **"טבלת ניהול סיכונים חדשה"** button opens a table of the institution's active risk
    domains grouped under **רפואי · התנהגותי · עצמאות**. The domains are **managed per institution in
    Settings → "תחומי סיכון"** (add · rename · deactivate; a new institution starts with the 17 domains
    copied from the client's form); a deactivated domain disappears from new tables but stays in tables
    that already used it, and only filled rows are stored. Per row —
    מהות הסיכון (free text) · רמת סיכון (**נמוך / בינוני / גבוה / לא רלוונטי**) · תוכנית התערבות
    (free text) · **אחראי ביצוע = multi-select of the institution's users**. The form's נקודות
    חוזקה / דילמות / עמדת הצוות rows are omitted. History newest first, **edit**, archive-only
    **delete (manager only)**, **per-table + combined PDF**. **Every role reads; managers write any
    student; instructors write their own workshop's students.** (Added 2026-11-10, ADR-039.)
  - **Health-professions documentation** (תיעוד אישי – מקצועות הבריאות): placed **after risk
    management**. Modeled on the client's handwritten form: **one table per health domain** (תחום),
    where the domains (e.g. פיזיותרפיה) are **managed per institution in Settings → "תחומי מקצועות
    הבריאות"** (add · rename · deactivate; a new institution starts with an **empty** list). Each
    table row: **תאריך · אישי/קבוצתי** (choice) **· תמיכה שניתנה** (free text) **· אחראי ביצוע**
    (multi-select of the institution's users) **· הערות · בקרת ביצוע** (free text). Rows are listed
    oldest first, **added and edited by every role** (managers any student, instructors their own
    workshop, **professional teachers any student** — the one write exception for that role), and
    **deleted (archive-only) by managers only**. **PDF per domain** and a **combined PDF of all
    domains**. (Added 2026-11-10, ADR-041.)
  - **Supported employment** (עבודה נתמכת — טופס 46): a **manager-only** tab (read + write
    manager-only; instructors and professional teachers are blocked, so the tab is hidden and the
    API answers 403), placed **last, after the functional report**. **One stored record per
    student, updated in place**, modeled on the client's Form 46 ("ניתוח עבודה נתמכת"). The tab
    label reads **"שילוב במקום העבודה"** (ADR-043). Eleven
    free-text fields — מקום העבודה · כתובת · סוג הפעילות · תהליך העבודה · סביבת העבודה · תפקודי גוף
    נחוצים · סכנות ובטיחות · איש קשר במקום העבודה · איש קשר מלווה · ניידות · שעת עבודה — plus a
    **סגנון עבודה** choice (**אישי / קבוצתי**, optional) right below מקום העבודה (ADR-043) — with **no
    identity header and no issuer/date footer** (the source form has none; `updated_by`/`updated_at`
    are still stored for the audit log). Server-side **WeasyPrint PDF** export in the app's own
    branded layout. (Added 2026-09-15, ADR-027.)
- **Settings page**: for **managers** — **Users area** (add/remove users; per user: full name ·
  email · role · class; bulk-invite by email) + manage the taxonomy (labels / sub-labels / skills /
  solutions) + manage Tab 4 section headings. For **every role** — a **"my account"** tab to change
  own password (the only tab instructors and professional teachers see; `/settings/personal`
  redirects here for backward compatibility).

---

## 6. Open / needs user approval
- [ ] Supply the exact names of headings 5+ in Tab 4 (structure decided = normalized tables;
      names live as configurable rows, to be provided).
- [ ] Choose the login-screen design variation (and maybe one for the student screen too).
- [ ] Hebrew font choice for UI + PDF — **deferred to the end** (candidates: license **Tubic**
      for exact brand match, or free **Heebo**). Brand colors already captured in §1.
- [x] PDF template — **one shared branded template for every document** ("כותרת ירוקה מלאה",
      chosen from three mockups): green header band with logo/title/institution, metadata card
      (student · content date when present · issue date · "הופק על ידי" = the exporting user),
      per-page footer; Hebrew filename `<שם התלמיד> - <שם הטופס>.pdf`; frontend open + download
      (decided 2026-09-23, ADR-032). Lives in `DocumentShell` — one place to restyle.
- [x] Auth flow — **username + password for all users** (national ID dropped from auth);
      manager-provisioned via email invitation; role + class set in the invite form; password
      change + forgot-password reset; hashed passwords, single-use expiring tokens, rate-limit +
      lockout (decided). Email delivery is **SMTP** (`SmtpEmailSender`, STARTTLS; Gmail SMTP
      default) via `EMAIL_PROVIDER=smtp`; dev defaults to the console sender.
- [x] Define access for the professional teacher — **read-only everywhere; Tab 3 & guardianship
      blocked** (decided).
- [x] Social-worker status — **no separate role; all managers write Tab 3** (manager = social
      worker) (decided). Roles are exactly three.
- [x] Tab 1 write access — **managers write any student; instructors write students in their own
      workshop** (scoped server-side, cross-workshop = 404); professional teachers read only
      (decided 2026-09-10, ADR-025). Relaxed the "manager only" write of ADR-021.
- [x] Tab 1 update rule — **two sub-tabs / two documents**: a **rating-only foci**
      document (row-checkbox: green → strength, yellow/red → area to strengthen; no solutions) and a
      **dated, versioned personal plan** built from the latest foci's areas + chosen solutions, with
      **history** and **per-version + combined PDF reports** (decided 2026-09-09, ADR-021).
      Superseded ADR-019's single dateless program (solutions moved from foci into versioned plans);
      earlier still: superseded the auto-derived-from-meetings rule — team meetings do not feed Tab 1.
- [x] Tab 2 update rule — a team meeting is a **dated, read-only snapshot** of the current foci +
      latest personal plan plus an **editable free-text summary**; keyed by date (not month);
      per-meeting PDF; the old accordion rating form is removed (decided 2026-09-09, ADR-022). Team
      meetings read from Tab 1 and still do not feed it.
- [x] Tab 5 — **manager-authored functional report ("Form 33")**; a dated series with history,
      edit + archive-only delete, per-report and combined PDFs (ADR-036, 2026-11-10; was one report
      updated in place); six free-text sections; identity + issuer auto-filled; **manager-only**
      (instructors and professional teachers blocked — ADR-044, 2026-11-15); server-side WeasyPrint PDF (decided 2026-09-08, ADR-020).
      Superseded the earlier read-only surfacing of Tab 4 cards.
- [x] Deletion & audit — **archive-only (manager); audit log records changes only** (decided).
      Retention period is a config value, number TBD.
- [x] Multi-tenancy — **many institutions with a platform `super_admin`; taxonomy per
      institution; one user belongs to one institution; the institution is derived from the
      account at login** (decided 2026-09-02, ADR-018). A new institution starts with the
      detail-option catalog only; an institution carries a contact name and phone; the super
      admin may only re-send a pending manager invitation; forgot-password sends one link per
      matching account.
- [x] Stack — **LOCKED** (Vite React SPA + FastAPI/Pydantic + PostgreSQL; pnpm, uv, GitHub
      Actions; server-side WeasyPrint PDF) (decided).

---

_See `ARCHITECTURE.md` for the detailed technical structure, data model, and the team-meeting
form flow. See `DECISIONS.md` for the ADR log — the rationale behind every decision above._
