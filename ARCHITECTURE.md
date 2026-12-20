# ARCHITECTURE — Cloud Student Care System ("Aleisiach")

This document describes the technical architecture: layers, folder structure, data model,
key flows, and permission enforcement. It is derived from the brief in Claude Design
(`Student Care System.dc.html`) and from `CLAUDE.md`. Decision rationale lives in `DECISIONS.md`.

> Stack per `CLAUDE.md` (LOCKED): **Vite React SPA** frontend + **Python (FastAPI + Pydantic)
> backend** in OOP/SOLID, PostgreSQL. Two separate apps talking over HTTP. If the stack changes —
> update this document accordingly.

---

## 1. Overview — system layers

```mermaid
flowchart TB
    subgraph Client["Client — Vite React SPA · Desktop Browser (RTL, Hebrew)"]
        UI["React + TypeScript UI\nTailwind RTL · shadcn/ui"]
        Q["TanStack Query\n(cache + fetching)"]
    end

    subgraph Server["Backend / API — Python (FastAPI + Pydantic), OOP/SOLID"]
        Routes["routes (FastAPI routers)"]
        Service["service (business logic)"]
        Client["client/repository (DB & external access)"]
        Auth["auth\nusername + password · invite/reset by email"]
        RBAC["RBAC\nrole-based permission enforcement (service layer)"]
        PDF["PDF / Print\nWeasyPrint (server-side)"]
    end

    subgraph Data["Data Layer"]
        DB[("PostgreSQL\nStudents · Meetings · Taxonomy · Users")]
        Store[("Object Storage\nscans/documents")]
    end

    UI --> Q --> Routes
    UI --> Auth
    Routes --> Service --> Client --> DB
    Service --> RBAC
    Service --> PDF
    Client --> Store
```

**Key principle:** permissions are enforced **at the server layer** (RBAC in the service layer),
not only in the UI. The UI hides/shows content per role for UX; the server is the source of
truth for security. Dependencies flow one way: `routes → service → client → models` (SOLID —
routes never touch the DB directly).

---

## 2. Folder structure

### Backend — Python, layered (mandatory)
Top level = the layers. The three primary layers (`routes`, `service`, `client`) hold the
executable code. Each of the **remaining** layers (`schema`, `models`, `configuration`, `errors`,
`utils`) is split **internally by the consuming layer** — `routes / service / client` — so every
supporting artifact sits next to the layer that uses it.

```
backend/
├─ app/
│  ├─ routes/                  # FastAPI routers (HTTP only, no business logic)
│  ├─ service/                 # business logic (SOLID, injected dependencies)
│  ├─ client/                  # repositories / DB & external access (SQLAlchemy)
│  ├─ schema/                  # Pydantic v2 DTOs, grouped by consuming layer
│  │  ├─ routes/               #   request/response models (the HTTP contract)
│  │  ├─ service/              #   inter-service / domain DTOs
│  │  └─ client/               #   data-access DTOs
│  ├─ models/                  # SQLAlchemy ORM classes
│  │  ├─ routes/  service/  client/
│  ├─ configuration/           # all configurable settings, in folders by area
│  │  ├─ database/  auth/  pdf/  app/   # pydantic-settings per area + DI wiring
│  ├─ errors/                  # typed exceptions + handlers
│  │  ├─ routes/               #   HTTP error mapping
│  │  ├─ service/              #   business-rule errors
│  │  └─ client/               #   DB / external errors
│  └─ utils/                   # shared helpers (pdf, dates, validation)
│     ├─ routes/  service/  client/
├─ tests/                      # unit tests mirroring the structure (one per component)
├─ migrations/                 # Alembic
└─ pyproject.toml
```
> Dependency direction of the primary layers: `routes → service → client → models`. A layer
> imports only downward. The supporting layers (`schema`, `models`, `configuration`, `errors`,
> `utils`) are each partitioned by which primary layer consumes them.

### Frontend — Vite React SPA
```
frontend/
├─ index.html
├─ vite.config.ts
└─ src/
   ├─ main.tsx                 # app entry
   ├─ App.tsx                  # router (react-router) + providers
   ├─ pages/
   │  ├─ login/                # login screen (design variations)
   │  ├─ students/[id]/        # student screen with tabs
   │  │  ├─ program/  meetings/  social-note/  details/  functional-report/  # Tabs 1–5 (program authored manually)
   │  └─ settings/             # Settings page (manager only)
   ├─ components/              # shared UI components (RTL) + app shell/header
   ├─ features/                # auth/ students/ meetings/ taxonomy/ notes/
   ├─ lib/                     # api client, validation (zod), query setup
   └─ styles/                  # Aleisiach theme (colors/font)
```

---

## 3. Data Model

```mermaid
erDiagram
    INSTITUTION ||--o{ USER : "staff"
    INSTITUTION ||--o{ CLASS : "classes"
    INSTITUTION ||--o{ STUDENT : "students"
    INSTITUTION ||--o{ LABEL : "taxonomy"
    INSTITUTION ||--o{ EXTRA_SECTION_TYPE : "Tab 4 headings"
    USER ||--o{ CLASS : "instructor owns"
    USER ||--o{ AUTH_TOKEN : "invite/reset tokens"
    CLASS ||--o{ STUDENT : "assigned to"
    STUDENT ||--|| STUDENT_DETAILS : "details"
    STUDENT ||--o{ STUDENT_EXTRA_SECTION : "extra sections (Tab 4, headings 5+)"
    EXTRA_SECTION_TYPE ||--o{ STUDENT_EXTRA_SECTION : "heading"
    STUDENT ||--o{ TEAM_MEETING : "meetings (Tab 2)"
    STUDENT ||--o{ SOCIAL_NOTE_ENTRY : "social notes (Tab 3, dated series)"
    STUDENT ||--o{ FUNCTIONAL_REPORT_ENTRY : "functional reports (Tab 5, dated series)"
    STUDENT ||--o{ INCIDENT_REPORT : "incident reports (Form 35, dated series)"
    STUDENT ||--o{ RISK_ASSESSMENT : "risk management (dated series)"
    INSTITUTION ||--o{ RISK_DOMAIN : "risk domains (Settings-managed)"
    STUDENT ||--o{ HEALTH_RECORD : "health-professions documentation rows"
    INSTITUTION ||--o{ HEALTH_DOMAIN : "health domains (Settings-managed)"
    HEALTH_DOMAIN ||--o{ HEALTH_RECORD : "table"
    STUDENT ||--o{ MEDICAL_SUMMARY_ENTRY : "medical information summaries (manager only, dated series)"
    TEAM_MEETING ||--o{ MEETING_FOCI_ENTRY : "foci snapshot"
    TEAM_MEETING ||--o{ MEETING_PLAN_ENTRY : "plan snapshot"
    MEETING_FOCI_ENTRY }o--|| SKILL : "ref"
    MEETING_PLAN_ENTRY }o--|| SKILL : "ref"
    MEETING_PLAN_ENTRY ||--o{ MEETING_PLAN_SOLUTION : "chosen solutions"
    MEETING_PLAN_SOLUTION }o--|| SOLUTION : "ref"
    LABEL ||--o{ SUBLABEL : ""
    SUBLABEL ||--o{ SKILL : ""
    SKILL ||--o{ SOLUTION : "possible solutions"

    USER {
        uuid id
        string full_name
        string email "unique within the institution — for invite/reset"
        string username "unique platform-wide — chosen at invite acceptance"
        string password_hash "argon2/bcrypt; null until invite accepted"
        enum role "super_admin|manager|instructor|professional_teacher"
        uuid institution_id "null only for super_admin — the home institution"
        uuid workshop_id "instructor only"
        enum status "invited|active|disabled"
    }
    AUTH_TOKEN {
        uuid id
        uuid user_id
        enum kind "invite|password_reset"
        string token_hash "store hash, never the raw token"
        timestamp expires_at
        timestamp used_at "nullable — single use"
    }
    STUDENT {
        uuid id
        uuid workshop_id
        string full_name
        bool is_archived "soft-delete; hidden from lists"
        timestamp archived_at "nullable"
        uuid archived_by "nullable — manager id"
    }
    AUDIT_LOG {
        uuid id
        uuid actor_id "who made the change"
        enum action "create|update|archive"
        string entity_type "student|student_details|meeting|taxonomy|permission"
        uuid entity_id
        jsonb changes "field-level diff (no raw sensitive values in logs)"
        timestamp created_at
    }
    STUDENT_DETAILS {
        string national_id
        date dob
        int age
        string address
        string phone "optional"
        string home_language
        enum legal_status "guardian_appointed|parents_are_guardians"
        jsonb contacts "guardian A/B + emergency"
        jsonb medical_diagnoses
    }
    EXTRA_SECTION_TYPE {
        uuid id
        string name "heading text (managed in Settings)"
        int order
    }
    STUDENT_EXTRA_SECTION {
        uuid id
        uuid student_id
        uuid section_type_id
        text content
    }
    TEAM_MEETING {
        uuid id
        uuid student_id
        date meeting_date "chosen; defaults to today"
        text summary "editable after save"
        uuid author_id
        timestamp created_at
        timestamp updated_at
    }
    MEETING_FOCI_ENTRY {
        uuid id
        uuid meeting_id
        uuid skill_id "ref"
        string skill_name_snapshot "foci text at meeting time"
        enum rating "green=strength|yellow/red=area"
    }
    MEETING_PLAN_ENTRY {
        uuid id
        uuid meeting_id
        uuid skill_id "ref"
        string skill_name_snapshot "plan text at meeting time"
        enum rating "yellow|red"
    }
    MEETING_PLAN_SOLUTION {
        uuid id
        uuid meeting_plan_entry_id
        uuid solution_id "ref"
        string solution_text_snapshot "text at meeting time"
    }
    LABEL { uuid id; string name; int order; bool is_active }
    SUBLABEL { uuid id; uuid label_id; string name; int order; bool is_active }
    SKILL { uuid id; uuid sublabel_id; string name; int order; bool is_active }
    SOLUTION { uuid id; uuid skill_id; string text; bool is_active }
```

### Model notes
- **Tab 1 (Program) is a stored, manually authored document** (decided 2026-09-08, ADR-019): one
  `PROGRAM` per student (unique `student_id`) with ordered `PROGRAM_ENTRY` rows (skill + rating +
  `*_snapshot`) and `PROGRAM_ENTRY_SOLUTION` children — the same shape as a team meeting minus the
  date. Created/edited by the **manager only** via the dateless meeting-style form; instructors and
  professional teachers read only. The read view is derived from the stored entries: green →
  strengths (מוקדי כוח); yellow/red → areas to strengthen (מוקדים לחיזוק) with the chosen solutions
  as the "path to solution", plus a separate personal-plan card listing those paths.
  (Earlier it was a derived read-model over team meetings; **team meetings no longer feed it** — since
  ADR-022 they instead read a snapshot *from* it.)
- **Tab 5 (Functional report, "Form 33") is a manager-authored, dated series** — own table
  `FUNCTIONAL_REPORT_ENTRY` (many per student, newest first; ADR-036): `report_date`, six free-text
  sections, `author_id`, timestamps and archive-only soft-delete columns, mirroring
  `SOCIAL_NOTE_ENTRY` widened. Per-report and combined PDFs. The identity header (name · national id ·
  date of birth) and the issuer name are **resolved at read time** from `STUDENT` / `STUDENT_DETAILS` /
  `USER` — not stored on the report. Manager-only: read and write (instructors and professional
  teachers get 403 — ADR-044).
  Server-side WeasyPrint PDF. (Earlier it was a read-only projection of the Tab 4 emotional-identity /
  communication fields; **superseded — ADR-020**.)
- **Medical information summary ("סיכום מידע רפואי") is a dated series** — own table
  `MEDICAL_SUMMARY_ENTRY` (many per student, newest first by `summary_date`, archive-only delete; a
  new summary is prefilled from the latest; ADR-038, ADR-040): free-text columns, multi-select
  option rows as JSON lists validated against one option catalog, nullable yes/no booleans. Identity
  (name · national id · birth date · address) is resolved at read time. Manager-only read + write;
  per-summary and combined PDFs through `DocumentShell`.
- **Incident report ("אירוע חריג", Form 35) is a dated series** — own table `INCIDENT_REPORT`
  (many per student, newest first by event date; ADR-037): the Form 35 fields, with the nature of the
  event and the "referred to" decision stored as JSON lists of enum values and the report type as a
  string enum. The recipient line (name · national id) is resolved at read time. Managers and
  instructors (own workshop) write; professional teachers read; archive is manager-only. Per-report
  and combined PDFs through `DocumentShell`.
- **Risk management ("ניהול סיכונים") is a dated series** — own table `RISK_ASSESSMENT` (many per
  student, newest first by assessment date; ADR-039). The rows come from `RISK_DOMAIN`, an
  institution-owned ordered taxonomy (`name` · `category` ∈ medical / behavioral / independence ·
  `order` · `is_active`) managed in Settings and seeded from `InstitutionTemplateSettings.risk_domains`;
  `items` is a JSON list with one entry per **filled** row, keyed by `domain_id` — nature (free text) ·
  level (`low` / `medium` / `high` / `not_relevant`) ·
  intervention plan (free text) · responsible user ids (validated against the student's
  institution, names resolved at read time). Everyone reads; managers and instructors (own workshop)
  write; archive is manager-only. Per-table and combined PDFs through `DocumentShell`.
- **Health-professions documentation ("תיעוד אישי – מקצועות הבריאות") is a row log per domain** —
  own table `HEALTH_RECORD` (one row per documented support, oldest first; ADR-041), each pointing to
  a `HEALTH_DOMAIN` (institution-owned ordered taxonomy: `name` · `order` · `is_active`, managed in
  Settings, empty for a new institution) through a composite `(domain_id, institution_id)` FK. Row:
  `record_date` · `session_type` (`individual` / `group`, nullable) · `support_given` ·
  `responsible_user_ids` (JSON, validated against the student's institution, names resolved at read
  time) · `notes` · `execution_review`. Every role writes (instructors own workshop); archive is
  manager-only. Per-domain and combined PDFs through `DocumentShell`.
- **Tab 2 (Team meetings) is a dated read-only snapshot + summary** (decided 2026-09-09, ADR-022):
  one `TEAM_MEETING` per dated meeting with `meeting_date` and an editable `summary`, plus frozen
  copies of the foci (`MEETING_FOCI_ENTRY`) and the latest personal plan (`MEETING_PLAN_ENTRY` +
  `MEETING_PLAN_SOLUTION`) taken from Tab 1 at creation. The snapshot is immutable; only `summary`
  can change afterwards. The old accordion rating form and its `MEETING_ENTRY` tables are removed.
- **The taxonomy (Label → SubLabel → Skill → Solution)** is the dynamic core. It is managed on
  the Settings page and feeds the Tab 1 foci/plan authoring. Do not hard-code it.
- **Taxonomy history (decided): snapshot + soft-delete.** Foci, plans and meeting snapshots copy the
  skill and chosen-solution **text** into `*_snapshot` columns, so historical records stay faithful
  even if the taxonomy later changes. Taxonomy rows are **never hard-deleted** — Settings toggles
  `is_active=false` (deactivated rows disappear from the authoring forms but keep their FKs valid).
- **Tab 4 extra sections (headings 5+) — normalized tables** (decided): `EXTRA_SECTION_TYPE`
  holds the heading text (configurable in Settings, so exact wording is data, not schema), and
  `STUDENT_EXTRA_SECTION` holds each student's content per heading. Exact heading names still to
  be provided by the user, but they enter as rows — no schema change needed.
- **`contacts` / `medical_diagnoses`** kept as JSONB for now; revisit to tables if strong querying
  or per-field validation is needed.
- **`age`** — prefer computing from `dob` rather than storing it (avoids inconsistency).

---

## 4. Key flow — Team-meeting snapshot (Tab 2)

A team meeting is a point-in-time minutes document: it freezes the current foci and plan and adds a
summary. It does not author foci/plan — that happens in Tab 1.

```mermaid
flowchart TD
    A["Click 'ישיבת צוות חדשה'"] --> B["Load current foci + latest plan from Tab 1"]
    B --> C["Show foci + plan read-only\n+ date picker (today) + summary field"]
    C --> I["Save"]
    I --> J["Copy foci + plan into meeting snapshot tables\n(skill/solution text snapshotted)"]
    J --> K["History lists meetings by date (newest first)"]
    K --> M["Edit summary (snapshot stays frozen)"]
    K --> L["Per-meeting PDF export"]
```

**Implementation rules:**
- The snapshot is immutable once saved; only `summary` is editable (HTTP `PATCH`). Foci/plan edits in
  Tab 1 after the meeting do not change past meetings.
- A meeting may be created with no foci/plan yet (empty snapshot + summary).
- Save is atomic (transaction): meeting + foci-entry copies + plan-entry/solution copies.
- Team meetings **read** Tab 1 but never write it.

---

## 4b. Auth flows (password-based)

```mermaid
flowchart TD
    subgraph Provision["Manager — Settings › Users area"]
      A1["Add user(s): full name · email · role · class"] --> A2["Create USER (status=invited)\n+ AUTH_TOKEN(kind=invite)"]
      A2 --> A3["Send invitation email with link"]
    end
    A3 --> B1["User opens link (token valid & unused)"]
    B1 --> B2["Set username + password (+confirm)"]
    B2 --> B3["Hash password · status=active · token used"]
    B3 --> C1["Login: username + password"]
    subgraph Forgot["Forgot password"]
      F1["Enter email"] --> F2["If exists: AUTH_TOKEN(kind=reset) + email"]
      F2 --> F3["Neutral message either way (no enumeration)"]
      F3 --> F4["Link → set new password"]
    end
```

- Passwords hashed (argon2/bcrypt). Tokens: random, stored **hashed**, single-use, time-expiring.
- Rate-limit + lockout on login and forgot-password. National ID is **not** an auth factor.
- Self-service password change lives in the user's personal settings.
- Invitations/resets are sent by email over **SMTP** (`SmtpEmailSender`, stdlib `smtplib` + STARTTLS; Gmail SMTP by default), selected via `EMAIL_PROVIDER=smtp` and configured under `configuration/email/`; dev defaults to the console sender.

---

## 4c. Tenant isolation (multi-institution)

```mermaid
flowchart LR
    R["Client request"] --> A["get_current_user
(resolved at platform scope)"]
    A --> B{"ActiveInstitutionResolver
(session choice, else home)"}
    B -->|set| BIND["TenantBinding.bind(session, institution)"]
    B -->|null: super_admin| DENY["TenantBinding.deny(session)"]
    BIND --> T["require_tenant
(institution must be active)"]
    DENY --> SA["/institutions only"]
    T --> F["TenantFilter
WHERE institution_id = bound"]
    F --> DB[("Postgres")]
```

- **`TenantBinding`** (`client/database/`) stores the bound institution on the SQLAlchemy session —
  on the session, not in a context variable, because a sync FastAPI dependency runs in its own
  worker thread. `deny()` binds a sentinel that matches nothing, so a super admin's session is
  default-deny rather than unfiltered; `platform()` lifts the binding for the few genuinely
  platform-level reads (resolving the signed-in user, the institutions console).
- **`TenantFilter`** registers two ORM listeners once, from `Bootstrap`: `do_orm_execute` adds
  `WHERE institution_id = …` to every select over a `TenantScoped` entity (including
  `Session.get` and lazy loads), and `before_flush` stamps new rows. A repository that forgets to
  filter is therefore still safe.
- **The filter does not reach column-only selects** (`select(func.max(Skill.order))`). Those few
  queries filter by institution explicitly via `TenantBinding.require(session)`.
- **Composite foreign keys** carry `institution_id` into every parent/child link
  (`students(workshop_id, institution_id) → classes(id, institution_id)`, the taxonomy chain, and the
  student-owned content chain), so a cross-institution link cannot be written even by a buggy
  service.
- **Network managers (ADR-049).** A manager may hold `network_access_grants` to other
  institutions. The login session stores the chosen `active_institution_id`;
  `ActiveInstitutionResolver` re-checks the grant (manager role, grant present, institution
  active) on every request and otherwise binds the home institution. `TenantFilter` lets a `User`
  row through when it is home in the bound institution or a manager granted into it, so the
  network manager appears as a member everywhere users are listed.
- **Repository `get()` uses `populate_existing=True`** so an identity-map hit cannot bypass the
  filter.
- Cross-institution access raises `NotFoundError` → **404**, matching `StudentAccessGuard` and
  never disclosing that a foreign row exists.
- **Rows owned through a student** — details, extra sections, meetings, meeting foci/plan snapshot
  entries, snapshot solutions and social notes — are `TenantScoped` like everything else (migration
  `0018_tenant_scope_content`), so all three layers apply to them too. `StudentAccessGuard` remains
  the first gate and answers 404; the filter and the composite keys are the backstop for a query
  that ever skips it. `tests/client/test_tenant_foreign_keys.py` runs against SQLite with
  `PRAGMA foreign_keys=ON` and asserts each composite key rejects a cross-institution row —
  the rest of the suite leaves foreign keys unenforced, so those constraints are proven only there.

---

## 4d. PDF export — one shared branded template (ADR-032)

Every server-side PDF is produced through a single template so the whole system looks like one
branded document set. There is **no per-document layout** — a document builder only supplies its own
body sections; the frame is shared.

```
routes/<doc>.py           → resolves `Issue` (see below), calls the builder, sets the filename
service/**/<doc>_document.py → builds the body HTML, calls DocumentShell.render(css, meta, body)
utils/service/document_shell.py → THE template (header · meta card · footer), one place to restyle
client/pdf/weasyprint_pdf_renderer.py → HTML → PDF (data: protocol only)
```

- **`DocumentShell`** renders the approved "green header band" template: a brand-green
  (`BrandSettings.primary_color`) header with the Aleisiach logo + document title + institution name,
  a lime accent stripe, an אפרפר **metadata card** (student name · content date *when present* · issue
  date · issued-by), and a per-page footer (`@page` margin boxes) carrying issuer, institution and
  `counter(page)`/`counter(pages)`. Restyling the whole system = editing this one file.
- **Logo** is bundled at `configuration/pdf/assets/logo.png`; `utils/service/brand_logo.py`
  (`BrandLogo.data_uri`, `lru_cache`) embeds it as a `data:` URI — required because the WeasyPrint
  renderer allows the `data:` protocol only (no file/http fetch).
- **DTOs** (`schema/service/`): `IssueContext` = what the route knows (institution name · student
  name · issued-by · issue date); `DocumentMeta` = the full header/footer model, built via
  `DocumentMeta.build(title, issue, content_date?)`. Both are Pydantic (working-rule 12/19).
- **`Issue` route dependency** (`routes/pdf.py::build_issue_context`) resolves the student through
  `StudentAccessGuard` (so PDF access matches page access — cross-scope/archived → 404), the issuer
  from the current user (`user.full_name`), and the issue date from `Clock().today()`. **"Issued-by"
  is the user who exports**, distinct from the content author ("נכתב על ידי") kept in the official
  forms (the functional report PDF no longer prints it — ADR-047).
- **Filename** — `utils/routes/pdf_disposition.py::pdf_content_disposition` builds
  `Content-Disposition: inline; filename="document.pdf"; filename*=UTF-8''<encoded>` where the name is
  `"<student> - <document>.pdf"` in Hebrew (RFC 5987). The header is exposed through CORS
  (`expose_headers=["Content-Disposition"]`) so the SPA can read it cross-origin.
- **Frontend** — the single `PdfButton` offers both **open in a new tab** (`openAuthedPdf`) and
  **download** (`downloadAuthedPdf`, which reads the Hebrew filename from `Content-Disposition`).
  Every export screen uses this one component.

Covered documents (all through the shell): student details · reception report (Form 39) · functional
report (Form 33) · supported employment (Form 46) · personal plan (per-version + combined) · team
meeting · social-worker note (per-entry + combined).

---

## 5. Permission enforcement (RBAC / RLS)

```mermaid
flowchart LR
    R["Client request"] --> S["Session\n(role + workshop_id)"]
    S --> P{"Policy check"}
    P -->|instructor| C1["only students WHERE workshop_id = user.workshop_id"]
    P -->|professional teacher| C2["all students · read-only · Tab 3 + guardianship blocked"]
    P -->|manager| C3["everything + settings + Tab 3 write"]
    C1 & C2 & C3 --> DB[("Postgres")]
```

- **Enforcement point:** the **service layer** in Python. A FastAPI dependency resolves the
  current user (role + `workshop_id`) and injects it; each service applies the role's filter before
  the client/repository queries the DB (e.g. instructor → `workshop_id = user.workshop_id`).
- Implement as an authorization policy object (Strategy per role) injected into services — SOLID,
  and easy to unit-test in isolation.
- **The UI** hides tabs/fields by role — but this is a convenience layer only, not security.
- **Four roles** (`super_admin`, `manager`, `instructor`, `professional_teacher`). `super_admin`
  is platform-level: it reaches `/institutions` and nothing else, and every institution router
  carries the `require_tenant` dependency that rejects it. The three institution roles are
  unchanged; no social-worker role —
  Tab 3 is read and written by managers only (ADR-042). Professional teacher is read-only everywhere, blocked from Tab 3
  and the guardianship/legal-status fields (see `CLAUDE.md` §3 matrix).

---

## 6. Security & privacy (cross-cutting)

- Sensitive data (minors, diagnoses, guardianship): encryption at rest and in transit (TLS),
  least privilege.
- **Never log** national IDs/diagnoses/contact details. Filter logs.
- **Auth = username + password (decided):** national ID is not an auth factor. Manager-provisioned
  via email invitation; hashed passwords; single-use expiring invite/reset tokens (stored hashed);
  rate-limit + lockout on login and forgot-password; forgot-password returns a neutral message to
  avoid email enumeration. See §3 (`CLAUDE.md`) and the §4b flow.
- **Rate limiting is a `RateLimiter` strategy chosen by `RATELIMIT_PROVIDER`.** `memory` keeps the
  counters in the process, so every extra worker or instance multiplies the quota — it is the local
  default and the production config validator rejects it. `database` shares one counter across
  instances through `rate_limit_hits`. The database limiter opens its **own** session rather than
  the request's: a failed login rolls the request session back, and the attempt must still count.
  `python -m backend.app.cleanup` prunes hits older than `RATELIMIT_RETENTION_MINUTES`.
  Account lockout (`failed_login_count`, `locked_until`) is separate and has always been shared,
  since it lives on the user row.
- **Deletion = archive only (decided):** students are never hard-deleted from the UI — a manager
  sets `is_archived=true` (soft-delete), which hides them from lists while keeping the data. Hard
  deletion happens only manually in the DB by a system admin.
- **Audit log = changes only (decided):** every create/update/archive of a student, student
  details, meeting, taxonomy, or permission is recorded in `AUDIT_LOG` (actor + what changed +
  when). Reads/views are **not** logged. Never store raw sensitive values in the diff — log field
  names and change markers, not national IDs/diagnoses.
- **Retention:** archived students are kept for a configurable period (a `configuration/` value,
  exact number TBD) before purge/anonymization.

---

## 7. Development workflow (git & testing)

```mermaid
flowchart LR
    A["New session / topic"] --> B["Create branch\nfeature/<topic> or bug/<topic>"]
    B --> C["Write code (OOP/SOLID)\n+ its unit test together"]
    C --> D["Commit + push\n(run checks locally for fast feedback)"]
    D --> E["CI: full suite (backend & frontend)\nlint + type-check + tests"]
    E -->|red| C
    E -->|green| F["Open PR / merge to main"]
```

- **Branch per session/topic:** every session starts on a fresh branch named for its topic
  (`feature/<topic>`, `bug/<topic>` / `fix/<topic>`). No direct commits to `main`.
- **Test-with-code:** each new component (route/service/client/util) is created together with its
  unit test. Tests mirror the layer/domain structure under `tests/`.
- **Green-in-CI:** GitHub Actions runs lint + `mypy` + the full suite (backend **and** frontend) on
  every push and PR; a red suite blocks the merge. CI is the single enforcement point — there are no
  local git hooks, so run the checks yourself before pushing when you want fast feedback.

---

## 8. Open dependencies (synced with CLAUDE.md §6)
- Exact heading names for Tab 4 sections 5+ (structure decided = tables; names to be supplied).
- Hebrew font choice for UI + PDF (deferred; Tubic vs Heebo — see `branding`).
- Login/student-screen design variation choice.

_Resolved: professional-teacher access (read-only; Tab 3 + guardianship blocked); three roles
only, managers write Tab 3; Tab 1 is a manually authored stored program (manager only, ADR-019);
Tab 5 is a manager-authored, dated series of functional reports / Form 33 (ADR-020 → ADR-036); Tab 4 extra
sections = normalized tables; taxonomy history = snapshot + soft-delete; students archive-only
(manager); audit log records changes only; stack locked (Vite SPA + FastAPI); auth =
username/password with email invite + reset._

---

_Sources: the brief in Claude Design (`Student Care System.dc.html`), `CLAUDE.md`._
