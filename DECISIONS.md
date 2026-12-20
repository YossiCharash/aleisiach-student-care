# DECISIONS — Architecture Decision Records

> Central log of the decisions taken for the Cloud Student Care System ("Aleisiach").
> Each record is short: **Context · Decision · Alternatives · Consequences**.
> Source of truth for *why*; `CLAUDE.md` and `ARCHITECTURE.md` hold the *what/how*.
> Status values: **Accepted** · **Deferred** (chosen to decide later) · **Open** (undecided).

| # | Decision | Status |
|---|---|---|
| [ADR-001](#adr-001--backend-python--fastapi--pydantic-oopsolid) | Backend = Python / FastAPI / Pydantic, OOP+SOLID | Accepted |
| [ADR-002](#adr-002--mandatory-layered-backend-structure) | Mandatory layered backend structure | Accepted |
| [ADR-003](#adr-003--frontend--vite-react-spa) | Frontend = Vite React SPA | Accepted |
| [ADR-004](#adr-004--postgresql--sqlalchemy--alembic) | PostgreSQL + SQLAlchemy + Alembic | Accepted |
| [ADR-005](#adr-005--code-standards-typing-no-comments-dtos-one-class-per-file) | Code standards (typing, no comments, DTOs, one-class-per-file) | Accepted |
| [ADR-006](#adr-006--configuration-first-minimal-hard-coding) | Configuration-first, minimal hard-coding | Accepted |
| [ADR-007](#adr-007--git-workflow-branch-per-topic-test-with-code-green-before-upload) | Git workflow (branch-per-topic, test-with-code, green gate) | Accepted |
| [ADR-008](#adr-008--exactly-three-roles-no-separate-social-worker) | Exactly three roles; no separate social-worker role | Accepted |
| [ADR-009](#adr-009--professional-teacher--read-only-everywhere) | Professional teacher = read-only everywhere | Accepted |
| [ADR-010](#adr-010--tab-1-program-is-a-derived-read-model) | Tab 1 (Program) is a derived read-model | Accepted |
| [ADR-011](#adr-011--tab-4-extra-sections-as-normalized-tables) | Tab 4 extra sections as normalized tables | Accepted |
| [ADR-012](#adr-012--taxonomy-history--snapshot--soft-delete) | Taxonomy history = snapshot + soft-delete | Accepted |
| [ADR-013](#adr-013--student-deletion--archive-only-audit-log--changes-only) | Student deletion = archive-only; audit = changes only | Accepted |
| [ADR-014](#adr-014--authentication--username--password-with-email-invitation) | Authentication = username + password with email invitation | Accepted |
| [ADR-015](#adr-015--pdf-export--server-side-weasyprint) | PDF export = server-side WeasyPrint | Accepted |
| [ADR-016](#adr-016--branding-font--colors-from-aleisiachorg) | Branding: font + colors from aleisiach.org | Accepted |

---

## ADR-001 — Backend = Python / FastAPI / Pydantic, OOP+SOLID
**Status:** Accepted · 2026-08-24
**Context:** Cloud app with role-based access to sensitive data; the team wants strict, testable,
object-oriented backend code.
**Decision:** Backend in Python 3.12+, **FastAPI**, **Pydantic v2** at every boundary (no loose
dicts), fully OOP following SOLID and design patterns (Repository, Service, Dependency Injection,
Strategy). uv for env/deps.
**Alternatives:** Node/NestJS; Supabase BaaS. Rejected in favor of Python per the team's standard.
**Consequences:** FastAPI's native DI + Pydantic map cleanly to the layered structure (ADR-002);
async-ready; OpenAPI generated for free.

## ADR-002 — Mandatory layered backend structure
**Status:** Accepted · 2026-08-24
**Context:** Need one predictable place for every concern and a strict dependency direction.
**Decision:** Top-level layers: `routes · service · client · schema · models · configuration ·
errors · utils`. The primary layers (`routes/service/client`) hold executable code; each of the
remaining layers (`schema/models/errors/utils`) is split **internally by consuming layer**
(`routes/service/client`). `configuration/` is split by area instead. Dependencies flow one way:
`routes → service → client → models`.
**Alternatives:** Domain-first foldering (per feature). Rejected — team chose layer-first.
**Consequences:** Very consistent; a feature is traced straight down the layers. New code must
copy this shape (a reference vertical slice is recommended).

## ADR-003 — Frontend = Vite React SPA
**Status:** Accepted · 2026-08-24
**Context:** The backend is a separate FastAPI service; the app is an internal, desktop-only,
authenticated tool with no SEO/public-page needs.
**Decision:** **Vite + React 18 + TypeScript** as a pure SPA talking to the API over HTTP.
Tailwind (RTL), shadcn/ui, TanStack Query, React Hook Form + Zod, react-router. pnpm.
**Alternatives:** Next.js (App Router). Rejected — SSR/Node server adds a second runtime with no
benefit for an authenticated internal tool.
**Consequences:** Simpler build and static hosting; all data access goes through the API client.

## ADR-004 — PostgreSQL + SQLAlchemy + Alembic
**Status:** Accepted · 2026-08-24
**Context:** Relational data (users, classes, students, meetings, taxonomy) with strong integrity
needs and an audit trail.
**Decision:** **PostgreSQL** with typed class-based **SQLAlchemy 2.0** models and **Alembic**
migrations. Scans/documents live in S3-compatible object storage, not the DB.
**Consequences:** Migrations are versioned and reviewable; destructive migrations require approval
(see ADR-007 / product rule 10).

## ADR-005 — Code standards (typing, no comments, DTOs, one-class-per-file)
**Status:** Accepted · 2026-08-24
**Context:** Readability and consistency are top priorities for the team.
**Decision:** (a) Clean readable code; **no comments except where unavoidable** — no narrating
comments, no commented-out code. (b) **Full typing** — every argument, variable, and an explicit
return type on every function; mypy must pass. (c) **DTO rule** — any group of 3+ values used
together more than once becomes a dedicated Pydantic DTO in `schema/`. (d) **One class per file /
one model per file.**
**Consequences:** Enforced by Ruff + Black + mypy in CI (ADR-007).

## ADR-006 — Configuration-first, minimal hard-coding
**Status:** Accepted · 2026-08-24
**Context:** Values vary by environment/deployment/business decision.
**Decision:** Every configurable setting lives under `configuration/`, organized in folders by
area (database/auth/pdf/app/email/…), via pydantic-settings. Hard-code only true constants that
should never change.
**Consequences:** Environment portability; secrets/URLs/limits are never inlined in logic.

## ADR-007 — Git workflow (branch-per-topic, test-with-code, green-before-upload)
**Status:** Accepted · 2026-08-24
**Context:** Solo/small-team development that must stay releasable.
**Decision:** (a) Every session starts on a new branch named for its topic — `feature/<topic>` or
`bug/<topic>`/`fix/<topic>`; never commit to `main`. (b) Every new component ships with its unit
test, created together (pytest, also runs `unittest.TestCase`). (c) GitHub Actions CI runs lint +
mypy + the full suite (backend and frontend) on every push/PR; a red suite blocks upload/merge.
**Update (2026-08-27):** local pre-commit/pre-push git hooks were removed — CI is the single
enforcement point for all checks.
**Consequences:** Main stays green; tests mirror the layer/domain structure under `tests/`.

## ADR-008 — Exactly three roles; no separate social-worker role
**Status:** Accepted · 2026-08-24
**Context:** The brief calls the Tab 3 note "a few words from the system manager, who is the
social worker." The user confirmed only three permission types.
**Decision:** Roles are exactly `manager`, `instructor`, `professional_teacher`. There is **no**
social-worker role — the Tab 3 note is written by **managers** (manager = social worker; all
managers may write it).
**Alternatives:** A 4th social-worker role; a manager sub-permission flag. Rejected — the manager
already fills that function.
**Consequences:** Simpler authorization; Tab 3 write is a manager capability.

## ADR-009 — Professional teacher = read-only everywhere
**Status:** Accepted · 2026-08-24
**Context:** The professional teacher sees all students but only "part" of the data; "part" needed
a precise definition.
**Decision:** Professional teacher is **read-only everywhere**: reads the student list, Tabs 1 & 2,
and the non-sensitive part of Tab 4 (identity, diagnoses, communication/preferences). **Blocked**
from Tab 3 (social-worker note) and from Tab 4's guardianship/legal-status section. No write
anywhere; no Settings.
**Consequences:** Enforced server-side in the service layer via a per-role authorization policy.

## ADR-010 — Tab 1 (Program) is a derived read-model
**Status:** Accepted · 2026-08-24 · **revised 2026-08-26** (per-skill latest, confirmed with the user)
**Context:** Saving a team meeting must "automatically update" Tab 1; storing Tab 1 separately
risks drift between it and the meetings. The original wording ("the student's latest team meeting")
was ambiguous about skills that the newest meeting did not re-assess.
**Decision:** Tab 1 is **not stored** — it is the **latest rating per skill across all** the
student's team meetings: for each skill ever assessed, the most recent meeting that rated it
decides its bucket — green → strengths (מוקדי כח); yellow/red → areas to strengthen (מוקדים
לחיזוק) with that entry's chosen solutions as the "path to solution". Each item also carries the
year/month it was last assessed. No manual editing.
**Alternatives:** **Single-latest-meeting only** — rejected, it would drop skills the newest
meeting happens not to cover, losing the accumulated picture. An editable stored snapshot —
rejected, risks drift.
**Consequences:** No `PROGRAM` table; Tab 1 is a query that walks the student's meetings
newest-first and keeps the first rating seen per skill (a final `id` tiebreaker keeps same-month
ties deterministic).

## ADR-011 — Tab 4 extra sections as normalized tables
**Status:** Accepted · 2026-08-24
**Context:** Tab 4 has additional headings (5+) beyond the fixed fields; their exact names come
from a document and may change.
**Decision:** Store them in **normalized tables**: `extra_section_type` (heading text, order,
managed in Settings) + `student_extra_section` (student_id, section_type_id, content). Heading
names are therefore **data**, editable without a schema change.
**Alternatives:** JSONB blob; fixed columns. Rejected — the user chose tables; also unblocks the
pending heading names. (`contacts`/`medical_diagnoses` stay JSONB for now.)
**Consequences:** Headings are configurable; exact wording still to be supplied but enters as rows.

## ADR-012 — Taxonomy history = snapshot + soft-delete
**Status:** Accepted · 2026-08-24
**Context:** Managers edit/delete taxonomy (labels/skills/solutions) in Settings, but past meetings
reference them; historical summaries must not break or silently change — this is a care record.
**Decision:** On meeting save, each entry copies the skill and chosen-solution **text** into
`*_snapshot` columns. Taxonomy rows are **never hard-deleted** — Settings sets `is_active=false`
(deactivated rows leave the Tab 2 form but keep FKs valid).
**Alternatives:** Soft-delete only (no snapshot) — rejected, renames would rewrite history. Full
versioning — rejected as over-complex.
**Consequences:** Historical meetings stay faithful; a small amount of denormalized text is stored.

## ADR-013 — Student deletion = archive-only; audit log = changes only
**Status:** Accepted · 2026-08-24
**Context:** Data concerns minors' medical/guardianship details; irreversible loss is unacceptable
and changes must be traceable.
**Decision:** Students are **never hard-deleted** from the app — a manager sets `is_archived`
(soft-delete), hiding them from lists while keeping data. **Audit log** records every
create/update/archive of student/details/meeting/taxonomy/permission (actor + what changed + when).
Reads are not logged; raw sensitive values are never written to the log. Retention is a
configurable period (number TBD).
**Alternatives:** Hard delete for managers; logging reads too. Rejected — too risky / too noisy.
**Consequences:** `AUDIT_LOG` table; hard deletion only via DB admin.

## ADR-014 — Authentication = username + password with email invitation
**Status:** Accepted · 2026-08-24
**Context:** The original design used username + national ID (password only for managers). A
national ID is a weak, leakable factor for sensitive minors' data.
**Decision:** **Username + password for all users.** National ID is dropped from auth (stays a
Tab 4 student field). Managers provision users in Settings → **Users area** (per user: full name,
email, role, class; bulk-invite by email). An **email invitation link** lets the user set a
username + password. Self-service password change; **forgot-password** by email with a neutral
message (no enumeration). Passwords hashed (argon2/bcrypt); invite/reset tokens are single-use,
time-expiring, and stored hashed; rate-limit + lockout on login and reset.
**Alternatives:** Keep national ID (+hardening); passwords for managers only. Rejected — weak
factor and worse UX/security.
**Consequences:** Adds `USER.email/status` and an `AUTH_TOKEN` table. The design's "conditional
manager password" login is obsolete. **Email provider (decided 2026-08-27): Gmail SMTP** —
`SmtpEmailSender` (stdlib `smtplib`, STARTTLS) selected via `EMAIL_PROVIDER=smtp` with
`EMAIL_SMTP_USERNAME`/`EMAIL_SMTP_PASSWORD` (a Gmail app password); dev defaults to the console
sender. Rate-limit + lockout on login and reset are implemented (per-account).

## ADR-015 — PDF export = server-side WeasyPrint
**Status:** Accepted · 2026-08-24
**Context:** Team-meeting summaries and student details must print/export as consistent, RTL-correct
Hebrew PDFs.
**Decision:** Generate PDFs **server-side in Python with WeasyPrint** (HTML/CSS → PDF), with an
embedded Hebrew font (see ADR-016).
**Alternatives:** Client-side `react-to-print`/browser print — rejected for inconsistent output;
ReportLab — heavier for HTML-style layouts.
**Consequences:** One rendering path; RTL/font issues solved once on the server.

## ADR-016 — Branding: font + colors from aleisiach.org
**Status:** Accepted · 2026-08-24 · **font decided 2026-08-27**
**Context:** Rule 5 requires matching Aleisiach branding, not generic defaults. Live inspection of
aleisiach.org found font **Tubic** (commercial, Fontef) and it also loads **Heebo** (OFL).
**Decision:** **Colors** as theme tokens — primary raspberry/magenta `#CC3366`, secondary green
`#85C441`, neutrals black/white + grays `#333333`/`#5C5C5C`. **Font = default (Heebo, OFL)** — the
free, embeddable Hebrew sans, used as the CSS default (`'Heebo', sans-serif`) in the PDF documents
and to be the UI default; licensing **Tubic** for an exact match stays a later, localized swap.
**Consequences:** No font licensing needed now; Heebo embeds in WeasyPrint and is installed in the
backend container for PDF rendering.

## ADR-017 — Continuous deployment = Render deploy hooks, gated by CI on `main`
**Status:** Accepted · 2026-09-02
**Context:** The stack (§1) fixes a containerized FastAPI backend, a static/SPA frontend and a
managed PostgreSQL, but nothing in the repo described how a merge reaches production — deploys were
configured by hand in a provider dashboard.
**Decision:** Production runs on **Render** (backend Docker service · nginx SPA service · managed
PostgreSQL), described as infrastructure-as-code in `render.yaml`. Render's own auto-deploy is
**off**; `.github/workflows/deploy.yml` triggers on a **successful CI run on `main`** and calls each
service's **Deploy Hook** with `ref` set to the exact commit CI tested, backend first and then the
frontend.
**Alternatives:** Render's push-based auto-deploy — rejected, it ships a red suite (rule 16);
the Render REST API with status polling — rejected in favour of the hook: the API would report
whether a deploy reached `live`, but its key is account-wide, while a hook URL can only deploy the
single service it belongs to; tag-triggered releases — rejected as premature for a single-environment
prototype; GHCR images plus a self-managed host — more infrastructure than this project needs.
**Consequences:** The pipeline reports that a deploy was **accepted**, not that it succeeded — a
failed build or start surfaces in Render's dashboard and notification emails, not as a red
workflow. Ordering between the two services is best-effort for the same reason. One environment
(production) for now; adding staging means a second service set and a branch/approval rule.
Migrations stay outside the pipeline — the container entrypoint runs `alembic upgrade head` on
every start. Two repository secrets (the hook URLs) are the pipeline's only credentials; setup is
documented in the README.

## ADR-018 — Multi-tenancy: many institutions, one platform super admin
**Status:** Accepted · 2026-09-02
**Context:** The system was built for a single institution. It must now serve several institutions
from one deployment, where a manager sees only their own institution and a platform operator
manages the list of institutions. The data is sensitive (minors' medical and guardianship
details), so a leak across institutions is a security failure, not a display bug.
**Decision:**
- A new `INSTITUTION` table. Every institution-owned row carries `institution_id`: classes,
  students, the four taxonomy levels, extra-section types, detail options, the diagnosis catalog,
  users and audit logs. Rows that hang off a student — details, extra sections, meetings, meeting
  entries, entry solutions and social notes — carry it too (added by `0018_tenant_scope_content`;
  they originally inherited it through their parent and relied on `StudentAccessGuard` alone).
- A fourth role, **`super_admin`** — the only account with no institution. It manages the list of
  institutions and **has no access to any institution's data**, in any institution.
- Isolation is enforced in three layers: `TenantBinding` puts the signed-in user's institution on
  the SQLAlchemy session; `TenantFilter` adds a global `WHERE institution_id = …` to every ORM
  select and stamps new rows on flush; composite foreign keys make a cross-institution parent/child
  link impossible in the database. Cross-institution access answers **404**, never 403, so a
  foreign row's existence is not disclosed.
- Taxonomy, Tab 4 headings, the diagnosis catalog and the detail-option catalog are **per
  institution**. A new institution is provisioned with the structural detail-option catalog and an
  invitation to its first manager.
- **Usernames stay unique platform-wide** so the institution is derived from the account and the
  login screen is unchanged; **e-mail is unique within an institution**, so one person can hold
  separate accounts in two institutions.
- Deactivating an institution is archive-only (rule 7): its data is kept and its users cannot log
  in, effective immediately for existing sessions.
**Alternatives:** A database per institution — rejected as operationally heavy for this scale.
A shared taxonomy owned by the super admin — rejected, it removes the flexibility of rule 6.
Per-institution usernames with an institution selector at login — rejected, it changes the login
screen for every user to serve a rare case.
**Consequences:** Migration `0016_institutions` backfills all existing rows into a default
institution. Postgres row-level security remains available as a later hardening layer on top of the
application filter.
**Follow-up decisions (2026-09-02):**
- A new institution starts with the structural detail-option catalog only; taxonomy, Tab 4 headings
  and the diagnosis catalog are built by its manager in Settings. No default content is invented.
- An institution carries a **contact name and phone** beyond its name and code; no address, no logo.
- The super admin can **re-send a pending manager invitation** and nothing more — it never resets a
  password and cannot re-invite a manager who already accepted, which would be an account takeover.
  A manager who lost access uses forgot-password.
- **Forgot-password sends one link per matching account**, each naming the institution and username;
  the on-screen message stays neutral either way.
- Unexpected-error alerts carry the **institution code** as metadata (never the name or any PII), and
  PDF exports carry the institution name in their header.

**Follow-up decision (2026-09-03) — the student-owned tables join the other two layers:**
A security review found that `team_meetings`, `meeting_entries`, `meeting_entry_solutions`,
`social_notes`, `student_details` and `student_extra_sections` carried no `institution_id`, so the
ORM filter and the composite keys did not reach them and `StudentAccessGuard` was the only thing
holding tenants apart. No leak existed — every service did call the guard — but a future query that
skipped it would have crossed institutions silently. `0018_tenant_scope_content` gives all six the
column, backfilling each row from its parent so existing institutions keep their own data, and
links them with composite keys. The guard stays the first gate and still answers 404; the other two
layers are now the backstop the ADR always claimed.

---

## ADR-019 — Tab 1 (Program) is a manually authored document, not derived from meetings

> _Superseded by [ADR-021](#adr-021--tab-1-program-splits-into-rating-only-foci--dated-versioned-plans):
> the single dateless program document is replaced by a rating-only **foci** document plus a
> **dated, versioned personal plan**. ADR-019's core point — Tab 1 is manually authored and not
> derived from meetings — still holds._

**Date:** 2026-09-08
**Decision:** The promotion program (Tab 1) is a **stored, manually authored document** — **one
program per student** — created and edited by the **manager only**, replacing the earlier
auto-derived read-model (ADR superseded: "latest rating per skill across team meetings"). It is
authored through the same accordion form as a team meeting (label → sub-label → skill →
red/yellow/green, with a solutions field on yellow/red) but **without a month/year**. The read view
splits the stored entries into strengths (green) and areas to strengthen (yellow/red), and a separate
**personal-plan** card lists the solution paths of the areas to strengthen. Instructors and
professional teachers read only. **Team meetings no longer feed the program**; they remain their own
tab (unchanged). A new **functional-report-summary** tab (Tab 5, read-only for every role) surfaces
the emotional-identity and preferred-communication cards from the Tab 4 details. _(The Tab 5 clause
is superseded by [ADR-020](#adr-020--tab-5-functional-report-is-a-manager-authored-form-30): Tab 5
is now an authored form, not a read-only surfacing of Tab 4 cards.)_

**Context:** The client reframed the student screen around a manually curated promotion plan rather
than a value computed from meeting history. The team-meeting form's rating→bucket semantics were kept
because they already match how the staff think about strengths vs. areas to strengthen.

**Data model:** new tenant-scoped tables `programs` / `program_entries` / `program_entry_solutions`
(migration `0021_manual_program`), mirroring the meeting tables minus the date, with a unique
`student_id`. The skill/solution validation and text-snapshotting is shared with the meeting service
through `SkillRatingResolver`; the identical entry-request DTO is the shared `SkillRatingRequest`.
`Program.author_id` records the **creator** and is not overwritten on edit (edits are tracked by
`updated_at` and the audit log, `entity_type="program"`).

**Alternatives:** Keep the derived read-model and add manual overrides — rejected as two sources of
truth for the same view. Allow several program versions per student — rejected; one living document
is what the client asked for. Give instructors write access (as they have on team meetings) —
rejected; the client scoped program authoring to the manager.

**Consequences:** Existing team-meeting rows no longer influence Tab 1 (in the prototype they are
demo data). There is no delete endpoint for a program, and an empty upsert is rejected
(`entries` `min_length=1`), so a program cannot be created empty. PDF export for the program is
deferred.

---

## ADR-020 — Tab 5 (Functional report) is a manager-authored form ("Form 33")

**Date:** 2026-09-08
**Decision:** The functional-report tab (Tab 5) is a **stored, manually authored document** — **one
report per student that is updated in place** — modeled on the client's official **"טופס 33 — סיכום
דוח תפקודי"**. It is **written by the manager only**; instructors and professional teachers **read
only** (unlike Tab 3, the professional teacher is *not* blocked here). The report holds six free-text
sections — **רקע כללי · התחום התעסוקתי · התחום ההתנהגותי-רגשי · התחום התקשורתי-חברתי · תחום עצמאות
וכישורי חיים · סיכום והמלצות**. The identity header (**שם · מספר ת.ז · תאריך לידה**) is **auto-filled**
from the student record and Tab 4 details — never re-keyed and never stored on the report. The form's
**"נכתב על ידי"** (the issuer) and the report date are **auto-captured** from the manager who saves and
the save time — not free-text fields. A server-side **WeasyPrint PDF** (ADR-015) exports the full
report. This **supersedes the Tab 5 clause of ADR-019** (Tab 5 was a read-only surfacing of the
emotional-identity and preferred-communication cards); those cards remain available in Tab 4.

**Context:** The client supplied the actual Form 33 and asked that Tab 5 hold everything in it and be
issuable as a filled report. The earlier read-only summary did not let anyone author the narrative
functional assessment the form is built around.

**Data model:** new tenant-scoped table `functional_reports` (migration `0022_functional_report`),
keyed by `student_id` (one per student), with the six section columns plus `updated_by` / `updated_at`;
it mirrors the `social_notes` shape (Tab 3) widened to the six sections. Identity is resolved at read
time from `Student.full_name` and `StudentDetails` (national id, date of birth); the issuer name is
resolved from `updated_by`. Audited under `entity_type="functional_report"` (create/update, field
names only — the national id value is never written to the audit log).

**Alternatives:** Keep several dated report versions per student — rejected; the client asked for one
living document (consistent with ADR-019's program). Make "נכתב על ידי" and the date free-text as in
the paper form — rejected; auto-capturing the acting manager and save time is more reliable and matches
the "filled by whoever issues it" intent. Let instructors author it (as on team meetings) — rejected;
the client scoped authoring to the manager.

**Consequences:** There is no delete endpoint; a report is created lazily on first save and identity
shows even before a report exists. The six section headings are fixed constants (they are the official
form's headings), not Settings-managed taxonomy. If the client later wants a manual issue date or a
free-text issuer, both are additive.

---

## ADR-021 — Tab 1 (Program) splits into rating-only foci + dated, versioned plans

**Date:** 2026-09-09
**Decision:** Tab 1 becomes **two sub-tabs backed by two separate stored documents**, both
**manager-write / everyone-else read-only**:

1. **Foci** (מוקדי כוח ומוקדים לחיזוק) — one current **rating-only** document per student. Authored
   through the accordion (label → sub-label → skill), but each skill is rated by **checking one of
   three rows** (top = green/עצמאי → strength, middle = yellow/בהשגחה, bottom = red/בתלות → area to
   strengthen). **No solutions are chosen here**, and the read view shows only strengths and areas —
   no solution text.
2. **Personal plan** (תוכנית אישית) — a **dated, versioned series**. Creating a plan reads the
   **latest foci's areas to strengthen** and lets the manager pick the **solution paths** (from
   Settings taxonomy) per area; it saves as a new version **stamped with its `created_at` date**.
   Each new plan leaves the previous ones untouched as **history** (a "היסטוריה" button reveals
   them). A plan snapshots **only the areas + chosen solutions** (green strengths stay in the foci
   document). Export is a **per-version PDF** plus a **combined report across all dates**
   (server-side WeasyPrint, ADR-015).

This **supersedes ADR-019's** single dateless program: solutions move out of the foci and into the
versioned plans, and the plan gains dates, history and reports. Team meetings still do **not** feed
Tab 1 (ADR-019's other point stands).

**Context:** The client asked that the foci tab only capture the strength/weakness picture (a simple
one-of-three-rows mark, not the three labelled buttons), and that the "plan" be a living record over
time — each revision kept, printable per date and as a full history — rather than a single editable
card. Choosing solutions belongs to *planning*, not to marking foci, so the two were separated.

**Data model:** `program_entry_solutions` is **dropped**; `programs` / `program_entries` stay as the
**foci** store (rating only). New tenant-scoped tables `program_plans` / `program_plan_entries` /
`program_plan_solutions` (migration `0024_program_plans`) hold the versioned plans — a plan row per
version keyed by `student_id` with `created_at`, its entries snapshotting skill name + rating, and
their chosen solutions snapshotting solution text. Foci resolve through a new rating-only
`SkillFocusResolver` (the meetings' `SkillRatingResolver`/`SkillRatingRequest` are unchanged and
still power Tab 2). Plans are audited under `entity_type="program_plan"` (create); foci stay
`entity_type="program"`. Since the prototype holds demo data only, the migration rebuilds cleanly
with no data conversion.

**Alternatives:** Keep solutions on the foci and add a date to the one document — rejected; the
client wanted history, not an editable single card. Version the foci too — rejected; only the plan
needs history, the foci are the current picture. Reuse `SkillRatingResolver` for foci — rejected; it
requires a solution on yellow/red, which foci must not carry, so a dedicated rating-only resolver is
clearer.

**Consequences:** A plan can only be built once foci with at least one area to strengthen exist
(creating one otherwise returns a 422 `invalid_plan`). Plans are create-only and immutable — there is
no plan edit or delete endpoint; a correction is a new version. A plan entry that references a skill
which is no longer a current foci area, or a solution not belonging to its skill, is rejected at save.
The combined report renders every version chronologically in one PDF.

---

## ADR-022 — Tab 2 (Team meetings) becomes a dated snapshot of foci + plan with a summary

**Date:** 2026-09-09
**Decision:** A team meeting is no longer its own skill-rating form. Opening a new meeting now
**freezes a read-only snapshot** of the student's current **foci** (מוקדי כוח ומוקדים לחיזוק) and
**latest personal plan** (תוכנית אישית) at that moment, alongside a single free-text **summary**
(סיכום). Meetings are keyed **by date** (a manager/instructor picks `meeting_date`, defaulting to
today) rather than by month. The snapshot is immutable; only the **summary stays editable** after
saving. Each meeting in the history exports to a **per-meeting PDF** (server-side WeasyPrint,
ADR-015). Write access is unchanged (manager + instructor write, professional teacher reads).

This **supersedes the Tab-2 parts of ADR-019/ADR-021** (the accordion rating form with per-skill
red/yellow/green + solutions is removed) while leaving Tab 1 itself intact — team meetings still do
not feed Tab 1; they now *read* from it.

**Context:** The client asked that a team meeting present the student's current foci and personal
plan for discussion, unchangeable in that view, with a large summary field — and that the record
keep the foci and plan **as they were at the time of the meeting**, dated, printable per meeting.
The meeting is therefore a point-in-time minutes document, not an editing surface.

**Data model:** the old `team_meetings` (year/month) / `meeting_entries` / `meeting_entry_solutions`
tables are **dropped**. `team_meetings` is rebuilt with `meeting_date` (Date), `summary` (Text),
`author_id`, `created_at`, `updated_at`. Three tenant-scoped snapshot tables hold the frozen copy
(migration `0025_meeting_snapshots`): `meeting_foci_entries` (skill name + rating), and
`meeting_plan_entries` / `meeting_plan_solutions` (skill name + rating + chosen solution text).
`MeetingService.create` copies the current `Program` and the latest `ProgramPlan` into these tables;
a meeting created with no foci/plan yet is allowed (empty snapshot + summary). `update_summary`
(HTTP `PATCH`) changes only the summary. Meetings are audited under `entity_type="team_meeting"`
(create + summary update). Since the prototype holds demo data only, the migration rebuilds cleanly
with no data conversion.

**Alternatives:** Store the snapshot as a single JSON column on the meeting — rejected; normalized
tables match the `program_plan` precedent, keep `TenantScoped` + composite foreign keys enforcing
institution isolation, and honour the "no loose dicts" rule. Reference the live `Program`/plan by id
instead of copying — rejected; foci are mutable (upsert overwrites), so only a copy freezes the
picture. Lock the summary after save — rejected; the client asked to keep editing the summary.

**Consequences:** A meeting's foci/plan view never changes even after the student's foci or plan are
later edited. There is no meeting edit beyond the summary; the rating accordion, its `SkillRatingTree`
frontend components, and the month-name helpers are gone. `SkillRatingResolver` stays as a generic
taxonomy utility.

---

## ADR-023 — Per-skill rating descriptions and rating-scoped solutions

**Date:** 2026-09-09
**Decision:** In Settings, every **skill** (כישור) now carries **three mandatory rating
descriptions** — one for **green**, one for **yellow**, one for **red** — authored per skill instead
of the fixed global labels (עצמאי / בהשגחה / בתלות). **Solutions are defined under a rating**:
each solution belongs to the skill's **yellow** or **red** row (green, being a strength, has no
solutions). When building a personal plan (Tab 1, sub-tab B), the solution picker for an area shows
**only the solutions whose rating matches the rating the skill was given** — a yellow-rated area
offers yellow solutions, a red-rated area offers red solutions — replacing the previous flat
per-skill solution list.

**Context:** The client asked that each skill spell out what green/yellow/red mean for that skill,
and that solutions be entered against the specific rating so the plan offers the right options for
the actual rating rather than one undifferentiated list.

**Data model:** `skills` gains three text columns `green_text` / `yellow_text` / `red_text`
(nullable at the DB level, `default=""`); presence of all three is **enforced at the application
boundary** — `SkillCreateRequest.ratings` (a `SkillRatingsInput` DTO) and `SkillUpdateRequest`
require non-empty text for each, so a skill cannot be saved or edited without all three. `solutions`
gains a `rating` column (`MeetingRating`), constrained to **yellow/red** by a validator on
`SolutionCreateRequest`. `ProgramPlanService` rejects a chosen solution whose `rating` does not match
the area's rating. The taxonomy tree exposes the three texts on each skill node and the rating on
each solution node; the foci rating form (`FocusRatingRow`) shows the per-skill text (falling back to
the global label when empty), and `PlanForm` filters solutions by the area rating. Migration
`0027_skill_rating_solutions` adds the columns; since the prototype holds demo data only, the demo
seeder was rebuilt to the new shape (three descriptions per skill, each solution tagged yellow/red)
and a database reset reseeds it — no data conversion.

**Alternatives:** A normalized `skill_rating` child table — rejected; the ratings are a fixed set of
three, so three columns plus a request DTO are simpler and still typed. Assigning existing flat
solutions to yellow in the migration — rejected in favour of reset-and-reseed, as the prototype
carries only demo data. Showing all of a skill's solutions regardless of rating — rejected; the
client explicitly wanted the picker scoped to the chosen rating.

**Consequences:** Managers author richer, skill-specific rating guidance, and the plan picker is
tighter. Tab 1's foci document is unchanged in shape (still green = strength, yellow/red = area to
strengthen, no solutions in the foci itself — ADR-021); only the **taxonomy definition** and the
plan's **solution sourcing** changed. Green never carries solutions.

---

## ADR-024 — Tab 3 (Social-worker note) becomes a dated, archivable series with a report

**Date:** 2026-09-09
**Decision:** The social-worker note is no longer a single note per student edited in place. Each
save now records a **new dated entry** (the manager picks `note_date`, defaulting to today) that is
**appended to a history**; the tab lists all entries newest-first. A manager may **edit an entry's
text** (the date and authorship stay) and **delete** an entry — deletion is **archive-only**
(soft-delete, ADR-013): the entry is hidden from the list and the reports but retained in the
database and audit log. Every entry exports to a **per-entry PDF**, and the tab offers a **combined
report** of all the student's social-worker summaries (both server-side WeasyPrint, ADR-015), each
entry showing its date and author with the student's name in the header. Access is unchanged
(manager writes; instructor reads; professional teacher blocked — ADR-008/ADR-009).

This **supersedes the single-note shape of Tab 3** (one `social_notes` row per student, upserted in
place).

**Context:** The client asked that the social worker add a note each time, that the date be kept,
that the full history be preserved, and that a report of all the social-worker summaries can be
produced — the same dated-history + PDF pattern already used by Tab 2 (ADR-022) and the Tab 1 plan
(ADR-021).

**Data model:** the old `social_notes` table (PK `student_id`) is **dropped** and replaced by
`social_note_entries` (migration `0030_social_note_entries`): `id`, `student_id`, `note_date`
(Date), `content` (Text), `author_id`, `created_at`, `updated_at`, and soft-delete columns
`is_archived` / `archived_at` / `archived_by`. It is `TenantScoped` with the composite
`(student_id, institution_id)` foreign key and `(id, institution_id)` uniqueness, matching the
`program_plans` / `team_meetings` precedent. `SocialNoteService` exposes `report` (student name +
non-archived entries), `create`, `update` (content only), `archive`, and `entry_report` (single
entry for its PDF); author names resolve through `UserRepository`. Entries are audited under
`entity_type="social_note"` (create + update + archive). Since the prototype holds demo data only,
the migration rebuilds cleanly with no data conversion and the demo seeder now writes two dated
entries.

**Alternatives:** Version the note in place like the Tab 1 plan (keep one "current" note, push prior
versions to history) — rejected; the client described adding a note *each time*, i.e. an append-only
log of distinct dated entries, not successive versions of one document. Hard-delete an entry —
rejected; ADR-013 makes deletion archive-only across the app so history and the audit trail survive.
Omit the student name from the report to match the plan/meeting PDFs — rejected; the client asked the
report to carry the student and the author of each note.

**Consequences:** Tab 3 gains create/edit/delete-per-entry and two PDF exports; the old single
free-text box (`PUT /social-note`, `SocialNoteUpsertRequest`) is gone, replaced by
`POST` / `PATCH /{id}` / `POST /{id}/archive` / `GET` (report) / `GET /pdf` / `GET /{id}/pdf`.

---

## ADR-025 — Instructors write Tab 1 for their own workshop; the workshop list is scoped per role

**Decision:** An **instructor** may now **create and edit Tab 1** (both the foci document and the
personal plans) for **students in their own workshop**. Managers still write any student's Tab 1;
professional teachers stay read-only. This **relaxes the "manager only" write of ADR-021** — foci
(`PUT /students/{id}/program`) and plans (`POST /students/{id}/program/plans`) now accept
`ManagerOrInstructor` instead of `Manager`.

Separately, **`GET /workshops` is now scoped by role**: an instructor receives **only their own
workshop**, while managers and professional teachers (who see every student) receive the full list.

**Context:** The client asked that an instructor be able to build the promotion plans for the
students in her workshop, not only read them. Because a personal plan is derived from the latest
foci's areas to strengthen (a plan without foci is rejected, ADR-021), enabling plan creation
requires enabling foci creation too — so both sub-tabs of Tab 1 are opened together.

**Scope enforcement (server-side, the security boundary):** write access rides the existing
`StudentAccessScope` already used for reads. `StudentAccessPolicy.scope_for` returns the
instructor's single `workshop_id`, and `StudentAccessGuard.require` answers **404** (not 403) when a
student is outside the caller's scope — so an instructor writing a plan for another workshop's
student is indistinguishable from that student not existing, consistent with the tenant-isolation
rule (ADR-018) and rule 7. No change was needed in the program/plan services; only the route
dependency changed, because the scope was already threaded through `service.upsert` / `service.create`.

**Workshop-list leak fix:** `GET /workshops` previously returned every active workshop in the
institution to any authenticated user, so the frontend rendered a filter chip per workshop and an
instructor saw the *names* of workshops that were not hers even though her student list was empty of
them. `WorkshopService.list_active` now takes a `StudentAccessScope` and drops workshops the scope
does not permit; the route derives the scope from the caller. The frontend needs no change — the
chips simply reduce to the instructor's own workshop.

**Frontend:** `permissions.canWriteProgram` becomes `manager || instructor` to match the backend, so
the "יצירת/עריכת מוקדים" and "יצירת תוכנית" buttons appear for an instructor on her own students.

**Alternatives:** Open only the personal plan and keep foci manager-authored — rejected; the plan
cannot be created without foci, so the instructor would still depend on a manager and could not
"create plans" autonomously. Filter the workshop chips on the frontend only — rejected; the names
would still cross the wire, violating server-side enforcement (rule 7).

**Consequences:** Instructors gain autonomous Tab 1 authoring for their workshop; the audit log now
records instructor actors on program/plan changes. Professional-teacher and cross-workshop access are
unchanged (still read-only / 404).

---

## ADR-026 — Reception report (Form 39): a manager-only per-student intake report with PDF

**Decision:** Add a **Reception report** (דוח קבלה) to the student screen, placed **right after
details**, modeling the client's official **Form 39 ("עדכון קליטת מקבל שירות")**. It is
**one stored report per student, updated in place** (like the Form 33 functional report, ADR-020),
and is **manager-only for both read and write** — instructors and professional teachers are blocked,
the tab is hidden for them, and every endpoint answers **403**.

**Content:** a **פרטי קליטה** block — identity (שם · ת"ז · תאריך לידה) **auto-filled** from the
student + Tab 4 details and never stored on the report, plus תאריך ועדת קבלה · משתתפי ועדת קבלה ·
תאריך קליטה · סיכום ועדת קבלה · המלצות הוועדה · סמל מסגרת · סמל תעריף — and a **בקרת תהליך**
checklist of the procedure's five items (ועדת קבלה התקיימה · אישור המנהלת · המשפחה/אפוטרופוס/דיור
עודכנו · העו"ס בקהילה עודכנה · ההנהלה עודכנה), each captured as **בוצע/לא בוצע + הערה** (a
`ReceptionChecklistItem` DTO, `done` + `note`, reused per item per rule 19). Issuer and date are
auto-captured from the manager who saves; the change is written to the audit log.

**PDF:** server-side **WeasyPrint** (rule: server-side Hebrew PDFs) rendered through the shared
`DocumentShell` in the app's own branded layout — the details and the checklist each as a table.
The original document's ISO-9001 logos, the fixed "מרכז רש"ת"/"עלי שיח" headers and the
`QA-001-E-01` footer code are **not** reproduced: they are institution-specific and the platform is
multi-tenant, so each report is stamped with the signed-in institution's name instead.

**Implementation:** a twin of the Form 33 stack — `ReceptionReport(TenantScoped)` model +
migration `0031`, `ReceptionReportRepository`, `ReceptionReportService` (get/upsert + audit,
`entity_type="reception_report"`), `ReceptionReportDocument`, and a `Manager`-guarded route at
`/students/{student_id}/reception-report` (GET · PUT · GET /pdf). Frontend: `ReceptionReportTab`,
gated by `permissions.canAccessReceptionReport` (manager) in `StudentPage`.

**Alternatives:** a dated, versioned series with history (like Tab 1 plans / Tab 3 notes) —
rejected, a reception report is a single intake document that is corrected in place, not a
timeline. A pixel-exact copy of the Word form (logos, fixed headers) — rejected as
institution-specific and at odds with multi-tenancy; the field structure is preserved instead.

**Consequences:** Managers get a structured, exportable intake record per student. The report holds
sensitive intake data, so it inherits `TenantScoped` isolation (ADR-018) and is manager-only end to
end (rule 7). Non-managers are unaffected (tab hidden, API 403).

---

## ADR-027 — Supported-employment analysis (Form 46): a manager-only per-student tab with PDF
**Status:** Accepted · 2026-09-15
**Context:** The client uses an official **"טופס 46 — ניתוח עבודה נתמכת"** to record a student's
supported-employment placement. It needs to live per student, be visible to managers only, and
export to PDF like the source document.

**Decision:** Add a **Supported-employment analysis** (עבודה נתמכת) tab to the student screen,
placed **last, after the functional report**. It is **one stored record per student, updated in
place** (like Form 33 ADR-020 and Form 39 ADR-026) and is **manager-only for both read and write** —
instructors and professional teachers are blocked, the tab is hidden for them, and every endpoint
answers **403**.

**Content:** the eleven free-text fields of the source form — מקום העבודה · כתובת · סוג הפעילות ·
תהליך העבודה · סביבת העבודה · תפקודי גוף נחוצים · סכנות ובטיחות · איש קשר במקום העבודה · איש קשר
מלווה · ניידות · שעת עבודה. Per the user's decision, **no identity header and no issuer/date
footer** are shown (the source form has none); `updated_by`/`updated_at` are still stored for the
audit log but never displayed.

**PDF:** server-side **WeasyPrint** through the shared `DocumentShell` in the app's branded layout,
stamped with the signed-in institution's name (the source form's ISO logos and fixed org headers
are not reproduced — institution-specific and at odds with multi-tenancy, per ADR-026's precedent).

**Implementation:** a twin of the Form 33/39 stack — `SupportedEmployment(TenantScoped)` model +
migration `0032`, `SupportedEmploymentRepository` (over the shared `StudentReportRepository`),
`SupportedEmploymentService` (get/upsert + audit, `entity_type="supported_employment"`),
`SupportedEmploymentDocument`, and a `Manager`-guarded route at
`/students/{student_id}/supported-employment` (GET · PUT · GET /pdf). Frontend:
`SupportedEmploymentTab`, gated by `permissions.canAccessSupportedEmployment` (manager) in
`StudentPage`.

**Alternatives:** a dated, versioned series with history — rejected, this is a single placement
document corrected in place, not a timeline. Auto-filling a student identity header for consistency
with the sibling forms — rejected by the user, who asked to keep only the source document's fields.

**Consequences:** Managers get a structured, exportable supported-employment record per student. It
holds workplace data, so it inherits `TenantScoped` isolation (ADR-018) and is manager-only end to
end (rule 7). Non-managers are unaffected (tab hidden, API 403).

---

## ADR-028 — Tab 2 screen shows areas-to-strengthen only + previous-meeting reference; Tab 4 drops "מוסד נוכחי"

**Decision (per the user):** Three targeted adjustments.

1. **Team-meeting screen hides "מוקדי כוח".** The on-screen meeting snapshot (`MeetingSnapshot`,
   used both in the new-meeting dialog and the meeting history) now shows only **מוקדים לחיזוק** and
   **תוכנית אישית** — the strengths card is removed. The meeting still **stores** the strengths in
   its frozen snapshot and the **PDF export keeps "מוקדי כוח"** (the user asked to hide it on screen
   only, not in the document), so `MeetingSummaryDocument` is unchanged.
2. **The new-meeting form shows the previous meeting for reference.** Above the current read-only
   snapshot, `AddMeetingDialog` now renders a `PreviousMeetingCard` for the most recent existing
   meeting (`meetingsApi.list(...)[0]`) — its **summary** and its **תוכנית אישית** only (no
   areas-to-strengthen list), read-only, so the writer has context while composing the new summary.
3. **Tab 4 drops the "מוסד נוכחי" field.** `current_institution` is fully removed — form, read
   view, response/upsert schemas, the SQLAlchemy model, the details PDF, the demo seeder, and the DB
   column (migration `0033`). "מוסד קודם" (`previous_institution`) stays.

**Alternatives:** hiding "מוקדי כוח" in the PDF too — rejected by the user. Showing the previous
meeting's full snapshot (including areas) — rejected; the user asked for the summary + work plan
without the areas-to-strengthen list. Keeping the `current_institution` column for backward
compatibility — rejected by the user, who chose a full removal including the column (demo-only data,
prototype phase).

**Consequences:** The meeting screen is lighter and focused on what needs work, while the exported
document remains complete. Writers see the prior meeting inline. Tab 4 loses one background field;
the drop is a destructive migration, acceptable here because the phase is demo-data-only (rule 8)
and the user authorized it.

---

## ADR-029 — Tab 4 drops "תיאור המגבלה"; the details PDF omits empty fields and empty sections

**Decision (per the user):** Two adjustments to Tab 4 (student details).

1. **Remove the "תיאור המגבלה" field.** `disability_severity` is fully removed — form, read view,
   response/upsert schemas, the SQLAlchemy model, the details PDF, the demo seeder, **and its
   taxonomy option category** (`DetailOptionField.DISABILITY_SEVERITY` + the institution template
   default), so the Settings "עריכת פרטי חניך" area no longer offers a dangling "תיאור המגבלה" list.
   Migration `0034` deletes the orphaned `detail_options` rows (field = `disability_severity`, a
   `native_enum=False` VARCHAR — no DB enum to alter) and drops the `student_details` column. The
   other אבחנות content stays: the IDD diagnosis + degree, the additional-diagnoses list, and
   "אוטיזם" (`functioning_level`).
2. **The details PDF omits empty fields — and a section whose fields are all empty drops its
   header too.** `StudentDetailsDocument` no longer prints `label: —` for a blank value: `_field`
   / `_named_list` return nothing when empty, and `_section(title, *parts)` emits the `<h2>` only
   when at least one part is non-empty. So a student with no communication / background / emotional
   data simply has no such section in the exported report. The **on-screen `DetailsView` mirrors the
   same behavior** (added on the user's follow-up): each `Field` / `TextBlock` / `ListBlock` and the
   two profile cards return `null` when empty, and each section card renders only when it has
   content. The אבחנות section always renders (the IDD diagnosis line is always present), and the
   guardianship card still shows its "מידע רגיש — אין הרשאת צפייה" notice when access is blocked.
   The form is unchanged — it already offers a "— לא צוין —" none option on optional selects.

**Alternatives:** removing "תיאור המגבלה" only from the PDF while keeping the field for data entry —
rejected by the user, who chose a full removal including the DB column and the taxonomy category.
Applying the empty-omission to the on-screen view as well — out of scope; the user specified the
report.

**Consequences:** Reports are shorter and show only filled content, so a sparsely-filled student no
longer produces a page of dashes. Tab 4 loses the disability-description field and its options
category. Both DB changes are destructive migrations, acceptable in the demo-data-only phase
(rule 8) and authorized by the user.

---

## ADR-030 — Team-meeting screen shows only the personal plan (foci hidden)

**Decision (per the user):** On screen — in both the team-meeting history and the "ישיבת צוות חדשה"
dialog — show **only תוכנית אישית** (the work plan). **Both מוקדי כוח and מוקדים לחיזוק are hidden**
on screen. This narrows ADR-028, which had hidden only מוקדי כוח and still showed מוקדים לחיזוק.
Both foci lists are **still frozen into the stored meeting snapshot and still printed in the PDF**
(the PDF is unchanged, per ADR-028's decision to hide on screen only).

**Implementation:** `MeetingSnapshot` (which rendered the areas card + the plan card) was deleted;
its plan card was extracted to its own `PlanEntriesCard` component. Both `MeetingsTab` (history) and
`AddMeetingDialog` (new meeting) now render `PlanEntriesCard` directly. The new-meeting dialog no
longer fetches the program at all (it only needs the latest plan for the preview + the previous
meeting for reference); the meeting still freezes the current foci + plan server-side on save.

**Alternatives:** keeping `MeetingSnapshot` as a one-line wrapper around `PlanEntriesCard` — rejected
as a redundant indirection (it no longer added the foci it was named for).

**Consequences:** The meeting screens are focused on the plan the team is executing. The stored
snapshot and the exported PDF are unchanged, so no data is lost — only the on-screen presentation is
narrowed.

---

## ADR-031 — Permanent hard delete of a student / institution (password-confirmed)

**Status:** accepted (2026-09-23). **Supersedes** the "archive-only, no hard delete" clause of
working-rule 7 by adding one explicit exception; soft-delete (archive) remains the default path.

**Decision (per the user):** Provide a deliberate, permanent hard delete "with all the history":
- A **manager** may permanently delete a **student in their own institution** — removing the
  student and every dependent record (details, program + entries, versioned plans + entries +
  solutions, team meetings + snapshots, social-worker notes, reception/functional/supported-
  employment reports, extra sections).
- A **super_admin** may permanently delete an **institution** — removing the institution and all of
  its data (users, sessions/tokens, workshops, students and their whole subtree, taxonomy, extra
  section types, audit log).
Each action is **irreversible** and is gated behind **re-entering the acting user's own password**,
verified server-side (`argon2` hash) before anything is deleted; a wrong password returns 400 and
changes nothing. Cross-institution never happens: a student purge runs under the manager's tenant
scope, and an institution purge filters every delete by `institution_id` explicitly.

**Implementation:**
- `StudentPurgeService` + `StudentPurgeRepository` — loads each direct child subtree via ORM and
  `session.delete`s it so the existing `cascade="all, delete-orphan"` relationships remove the
  grandchildren, then deletes the student; records a final `AuditAction.DELETE` entry.
- `InstitutionPurgeService` + `InstitutionPurgeRepository` — deletes each user's sessions/tokens
  first (they carry no `institution_id`), then walks `Base.metadata.sorted_tables` in reverse
  dependency order deleting every table that has an `institution_id` (self-referential
  `extra_section_types` is deleted leaf-first), then the institution row. Runs under
  `TenantBinding.platform` (the super_admin has no tenant).
- Routes: `DELETE /students/{id}` (manager) and `DELETE /institutions/{id}` (super_admin), both
  taking a `PasswordConfirmationRequest` body and answering `204`.
- Frontend: a shared `ConfirmWithPasswordDialog` (uses the show/hide `PasswordInput`); reached from
  the student actions menu ("מחיקה לצמיתות") and the institutions-console row.

**Alternatives considered:** DB-level `ON DELETE CASCADE` (rejected — no cascade exists in the
schema/migrations and adding it is a broad, risky change); a second confirmation typed-name field
instead of the password (rejected — the user asked specifically for password confirmation).

**Consequences:** Data can now be destroyed irretrievably from the app, so the password gate and the
manager/super_admin split are the only safeguards. The audit trail keeps a `delete` record for a
student purge; an institution purge intentionally takes its own audit log with it.

---

## ADR-032 — One shared branded PDF template for every document

**Status:** accepted (2026-09-23). Chosen by the user from three mockups ("כותרת ירוקה מלאה" won).

**Decision (per the user):** Every exported PDF uses **one fixed, branded template** in the Aleisiach
brand colors, so all documents look like one set. The template carries a place for the **student
name**, an optional **content date** ("תאריך במקרה שיש"), the **issue date** ("תאריך הנפקה") and the
**issuer** ("הופק על ידי"), plus the document's own body. Each file is named
**`<student> - <document>.pdf`** in Hebrew.

- **"הופק על ידי" = the signed-in user who clicks export**, and the issue date = today — distinct
  from "נכתב על ידי" (the content author) that the reception report (Form 39) still shows (the functional report
  PDF dropped it — ADR-047).
- Layout: brand-green header band (logo + title + institution) · lime accent stripe · אפרפר metadata
  card · per-page footer with issuer, institution and page numbers.

**Implementation:**
- `DocumentShell` (`utils/service/document_shell.py`) **is** the template — `render(css, meta, body)`.
  Restyling the whole system is a one-file change. All seven document builders were reduced to a body
  plus a `DocumentMeta`; none owns a frame any more.
- New DTOs `IssueContext` / `DocumentMeta` (`schema/service/`); a shared `Issue` route dependency
  (`routes/pdf.py`) resolves the student via `StudentAccessGuard` (PDF access = page access), the
  issuer (`user.full_name`) and today's date.
- The logo is bundled at `configuration/pdf/assets/logo.png` and embedded as a `data:` URI by
  `BrandLogo` (the WeasyPrint renderer allows the `data:` protocol only).
- Hebrew filename via `utils/routes/pdf_disposition.py` (RFC 5987 `filename*`), with the
  `Content-Disposition` header exposed through CORS.
- Frontend `PdfButton` offers **open in a tab** and **download** (the download reads the filename from
  the header).

**Alternatives considered:** two other mockups ("פס צד ירוק", "מינימלי") — rejected by the user; a
per-document layout — rejected (defeats the point of one branded set and duplicates the frame).

**Consequences:** Brand/layout/footer changes are made once in `DocumentShell` and apply everywhere.
Fonts remain the deferred Heebo/Tubic choice (ADR-016). WeasyPrint rendering is exercised only in the
container/CI, not on Windows dev machines (GTK libraries absent).

---

## ADR-033 — Drop the institution code; student search; team-meeting participants + date-tile history

**Status:** accepted (2026-09-24). Requested by the user.

**Decisions (per the user):**
1. **No institution code.** The `code` field is removed from the institution — it was only an internal
   identifier and the login screen never used it (usernames are platform-unique, ADR-018). The column
   is dropped from the database (migration `0035`); institutions are identified by name and `id`.
2. **Student search.** The students list gains a **search box** that filters the (workshop-grouped)
   list by student name, client-side. A no-match state shows a search-specific empty message.
3. **Team-meeting participants.** A team meeting stores **who participated** as a single
   `participants` string (migration `0036`). On the new-meeting form a **manager** may click
   institution-instructor chips to append their names or type any names freely; an **instructor**
   sees the free-text field only (the instructor list endpoint is manager-only, so no new endpoint
   was added). Participants is editable together with the summary, appears in the meeting's PDF, and
   is included in the create/update audit changes. *(Amended 2026-11-24: the chips became a
   checkbox **dropdown** that lists the institution's active **managers and instructors**; ticking
   a name adds it to the participants string and unticking removes it. Professional teachers are
   not listed.)*
4. **Team-meeting history as date tiles.** The meeting history is a grid of **date tiles**; clicking
   a tile opens a **floating dialog** with that meeting's participants, personal plan and summary,
   plus the edit action and per-meeting PDF export (replacing the earlier stacked cards).

**Implementation:**
- Backend: `Institution.code` removed (model, `InstitutionResponse`, `InstitutionCreateRequest`,
  `InstitutionProvisioningCommand`, repository `get_by_code`, `InstitutionCodeTakenError`, demo
  seeder/credentials). The per-request tenant state key became `institution_ref` = the institution
  `id` (error-alert metadata; no PII). `TeamMeeting.participants` (Text) added, threaded through the
  meeting schemas, service and `MeetingSummaryDocument`.
- Frontend: `code` removed from institution types and the create dialog; `StudentsPage` search box;
  `ParticipantsField` (instructor chips for managers + free text); `MeetingsTab` reworked into date
  tiles + a floating detail dialog.

**Consequences:** Creating an institution no longer asks for a code, and duplicate-code errors no
longer exist. Team meetings now record attendance; the meeting history reads as a compact calendar.

---

## ADR-034 — Team-meeting PDF shows only the personal plan

**Decision (per the user):** The team-meeting summary PDF now prints **only תוכנית אישית**, matching
the on-screen snapshot (ADR-030). The **מוקדי כוח** and **מוקדים לחיזוק** sections are removed from
the document, which now prints **משתתפים · תוכנית אישית · סיכום**. This reverses the part of ADR-028
/ ADR-030 that kept the foci in the PDF while hiding them on screen; the foci are **still frozen into
the stored meeting snapshot** (`MeetingResponse.strengths` / `areas_to_strengthen`), only no longer
rendered in the export.

**Implementation:** `MeetingSummaryDocument._strengths_section` and `_areas_section` (and their now
unused imports and `ul.foci` CSS) were removed; the document body is participants + plan + summary.

**Consequences:** The printed meeting document matches what the writer sees on screen. The snapshot
data is retained, so the choice is reversible by re-adding the two sections.

---

## ADR-035 — A workshop may have several instructors

**Decision (per the user):** A workshop can now be assigned **several instructors** instead of one.
In Settings → workshops the single instructor dropdown is replaced by a **checkbox list** of the
institution's active instructors, and the workshop row lists all assigned names.

**Implementation:** No migration — the link already lives on the instructor (`User.workshop_id`), so
many instructors could always point at one workshop; only the service enforced one. The API now takes
`instructor_ids: list[uuid]` on create/update and returns `instructors: [{id, full_name}]`
(replacing `instructor_id` / `instructor_name`). Saving sets exactly the listed instructors on the
workshop and frees any instructor no longer listed; each change is audited as a `permission` update.

**Consequences:** An instructor still belongs to **one** workshop — choosing an instructor who is
assigned elsewhere moves them to this workshop (unchanged behavior). Every instructor of a workshop
sees and writes that workshop's students under the existing ADR-025 scope.

---

## ADR-036 — Tab 5 (Functional report) becomes a dated, archivable series with history

**Date:** 2026-11-10
**Decision (per the user):** The functional report (Form 33) is no longer one report per student
updated in place. It now follows the social-worker-note pattern (ADR-024): a **"דוח תפקודי חדש"**
button opens an **empty form** (decided — not pre-filled from the previous report) with a **date
picker** (defaults to today) and the six sections; saving **appends a new dated report** to the
student's history, listed newest first (the newest expanded, older ones collapsed). A manager may
**edit** a report's sections (its date and author stay) and **delete** one — **archive-only**
(soft-delete, kept in the audit log). Each report exports to a **per-report PDF**, and the tab offers a
**combined PDF of all dates** (shared `DocumentShell`, ADR-032). At least one section must be filled.
Access is unchanged: managers write; instructors and professional teachers read.

This **supersedes the single-report shape of ADR-020**.

**Data model:** `functional_reports` (PK `student_id`) is replaced by `functional_report_entries`
(migration `0037_functional_report_entries`): `id`, `student_id`, `report_date`, the six section
columns, `author_id`, `created_at`, `updated_at`, `is_archived` / `archived_at` / `archived_by`;
`TenantScoped` with the composite `(student_id, institution_id)` FK. The migration **copies each
existing report into the first history entry**, dated by its last `updated_at`. API:
`GET/POST /students/{id}/functional-report`, `PATCH /{entry_id}`, `POST /{entry_id}/archive`,
`GET /pdf` (combined) and `GET /{entry_id}/pdf`. The identity header is still resolved at read time.

---

## ADR-037 — Incident report ("אירוע חריג", Form 35): a dated, archivable series per student

**Date:** 2026-11-10
**Decision (per the user):** A new student tab **"אירוע חריג"**, modeled on the client's Form 35
("דו״ח אירוע חריג"), placed **after the functional report**. Like the functional report (ADR-036) it
is a **dated series with history** (newest first, the newest expanded), with **edit**, archive-only
**delete**, a **per-report PDF** and a **combined PDF** of all reports (shared `DocumentShell`,
ADR-032 — same font and layout as every other document).

- **Recipient auto-filled:** "שם מקבל השירות המעורב באירוע" is the student's name + national ID,
  resolved at read time from `STUDENT` / `STUDENT_DETAILS` — not stored on the report.
  _(2026-11-24: relabeled "שם החניך המעורב באירוע", and the affected-recipients question now reads
  "חניכים שהיו נוכחים באירוע…" — the app's term is חניך, not מקבל שירות; the "ימולא ע״י מי שנכח
  באירוע" hint under the form filler was dropped.)_
- **Fields (from the form):** event date (required, defaults to today) · time · place · reporter name
  and role · report type (internal / external, single choice) · nature of the event (**multi-select**:
  accident/injury/death · violence · property damage · prohibited substances · other + free text) ·
  description (**required**) · staff present · affected service recipients · warning signs · actions
  taken · decision — "referred to" (**multi-select**: internal event · guardian/decision supporter ·
  welfare social worker · statutory social worker · police · framework supervisor · other + free
  text) · reasons · manager/professional manager updated on date + time · lessons learned (causes ·
  preventable? · lessons · corrective action plan) · form filler role (free text; the filler's
  name is not recorded — "הופק על ידי" in the PDF header already names the exporting user). The PDF prints an **empty signature line** for a hand signature
  and the form's note about attaching a clinic/police report (no file upload).
- **Access (decided):** managers write any student; **instructors write students in their own
  workshop** (server-side scope, other workshop = 404); professional teachers **read only**. **Delete
  (archive) is manager-only.**

**Data model:** `incident_reports` (migration `0038_incident_reports`): `id`, `student_id`,
`event_date`, `event_time`, `report_type` (string enum), `natures` / `referrals` (JSON lists of enum
values), the free-text columns, `manager_updated_date` / `manager_updated_time`, `author_id`,
timestamps, archive columns; `TenantScoped` with the composite `(student_id, institution_id)` FK.
Purged with the student (ADR-031). Audit entries list field names only. API:
`GET/POST /students/{id}/incident-reports`, `PUT /{report_id}`, `POST /{report_id}/archive`,
`GET /pdf` (combined) and `GET /{report_id}/pdf`.

---

## ADR-038 — Medical information summary ("סיכום מידע רפואי"), manager-only, one per student (2026-11-10)

**Decision:** a new student tab **"סיכום מידע רפואי"**, modeled on the client's form "מידע ונתונים
בריאותיים", placed **second — right after details**. **Manager-only** (read + write; instructors and
professional teachers are blocked: the tab is hidden and the API answers 403). **One record per
student, updated in place** (like the reception report, ADR-026), with a server-side PDF through the
shared `DocumentShell` (ADR-032 — same font and layout as every other document), downloaded as
`<שם התלמיד> - סיכום מידע רפואי.pdf`.

- **Identity auto-filled:** name · national ID · date of birth · address are resolved at read time
  from `STUDENT` / `STUDENT_DETAILS` — not stored, not editable in this form. Phone and "lives with"
  are typed in the form.
- **Option rows are multi-select** (decided): lives with · dental treatment · dentures · skin
  integrity · comprehension · language & communication (+ alternative-communication detail) · speech ·
  vision · hearing · functioning · mobility · eating · chewing/swallowing · food texture · diet (+
  "other" text) · continence. Yes/no questions (epilepsy · dual diagnosis · gastrostomy feeding ·
  supplemental insurance) are a nullable boolean. The allowed values live in one catalog
  (`models/client/medical_summary_options.py`) that validates requests and labels the PDF.
- **Free text:** allergies · known syndrome · background diseases · past hospitalizations/surgeries ·
  epilepsy details (nature · frequency · last seizure date · treatment) · dual-diagnosis details ·
  skin notes · formula · the "חשוב לדעת" block (likes · calming · angering · frightening · stress
  behavior · direct-care recommendations · general notes) · guardian name/relation/phone · health
  fund · supplemental-insurance detail · attending doctor · care nurse · community social worker +
  phone · filler role. The filler's name is the manager who saved ("נכתב על ידי"); the PDF prints an
  empty signature line.

**Data model:** `medical_summaries` (migration `0039_medical_summaries`), PK `student_id`,
`TenantScoped` with the composite `(student_id, institution_id)` FK; option rows are JSON lists.
Purged with the student (ADR-031). Audit lists field names only (all on create, changed ones on
update). API: `GET/PUT /students/{id}/medical-summary`, `GET /pdf`.

---

## ADR-039 — Risk management ("ניהול סיכונים"): a dated, archivable table per student

**Date:** 2026-11-10
**Decision (per the user):** A new student tab **"ניהול סיכונים"**, modeled on the client's risk
management form, placed **after the incident report**. It is a **dated series with history** (newest
first, the newest expanded), with **edit**, archive-only **delete**, a **per-table PDF** and a
**combined PDF** (shared `DocumentShell`).

- **Table columns (from the form):** תחום הסיכון · מהות הסיכון ודוגמא לאירועים · רמת סיכון ·
  תוכנית ההתערבות המוצעת ולו״ז · אחראי ביצוע.
- **Risk domains are copied from the form** and grouped into three sections — **רפואי** (eating /
  drinking / swallowing · over/under weight · epilepsy/diabetes/asthma · refusing medical treatment ·
  instability), **התנהגותי** (escaping/wandering · self/environment/property harm · compulsive
  behavior · sexual-social risk · victim behavior) and **עצמאות** (community mobility · orientation
  and transport · staying home alone · unsupervised in the center · taking medication independently
  · cleaning materials and sharp tools · leaving the center alone). **They are Settings-managed
  taxonomy** (CLAUDE.md rule 6, per the user): table `risk_domains` per institution, managed by
  managers in Settings → "תחומי סיכון" (add · rename · deactivate, under a fixed category). The 17
  domains above are the defaults seeded for every institution (`InstitutionTemplateSettings`, and the
  migration for existing institutions). A deactivated domain is not offered in new tables but stays
  visible and editable in tables that already used it. Only filled rows are stored.
- **Left out on purpose (per the user):** the form's "נקודות חוזקה", "דילמות" and "עמדת הצוות" rows,
  and the form's header block (participants, plan-update date etc.) — the table's own date replaces it.
- **Per row:** nature and intervention plan are free text; level is one of **נמוך / בינוני / גבוה /
  לא רלוונטי** (or unset); **אחראי ביצוע is a multi-select of the institution's users** (disabled
  users are not offered; ids are validated server-side against the student's institution).
- **Access (decided):** **every role reads**; managers write any student; **instructors write students
  in their own workshop** (other workshop = 404); professional teachers read only. **Delete (archive)
  is manager-only.** A writer-only endpoint lists the responsible-user candidates (id + name only).

**Data model:** migration `0040_risk_assessments` creates `risk_domains` (`OrderedTaxonomyNode` +
`category`, tenant-scoped) and `risk_assessments`: `id`, `student_id`, `assessment_date`, `items`
(JSON list of filled rows keyed by `domain_id`), `author_id`, timestamps, archive
columns; `TenantScoped` with the composite `(student_id, institution_id)` FK. Purged with the student
(ADR-031). Audit entries list `assessment_date` / `items.<domain_id>` names only, never values. API:
`GET/POST /students/{id}/risk-assessments`, `GET /responsible-candidates`, `PUT /{assessment_id}`,
`POST /{assessment_id}/archive`, `GET /pdf` (combined) and `GET /{assessment_id}/pdf`; domains:
`GET /risk-domains` (any role) and `POST` / `PATCH /risk-domains/{id}` (manager).

---

## ADR-040 — Medical information summary becomes a dated, archivable series with history (2026-11-10)

**Decision (per the user — "keep it historically and let it be downloaded and printed historically
like every other tab"):** the medical information summary is **no longer one record per student
updated in place** (supersedes that part of ADR-038). Like the functional report (ADR-036), it is a
**dated series**: a **"סיכום מידע רפואי חדש"** button opens the form with a **date picker** (defaults
to today); saving appends a new dated summary to the **history** (newest first, the newest one
expanded). A manager may **edit** a summary's fields (date/author stay) and **delete** one —
**archive-only**. **PDF per summary** and a **combined PDF across all dates** (one page break per
summary), both through `DocumentShell`.

- **A new summary opens prefilled from the latest one** (unlike the functional report's empty form):
  a medical summary is mostly stable data across ~50 fields, so the manager updates what changed and
  the previous version stays untouched in history. The first summary opens empty.
- Everything else from ADR-038 holds: manager-only (403 for other roles), identity auto-filled at read
  time, the same option catalog and multi-select rows, empty signature line on the PDF.

**Data model:** migration `0041_medical_summary_entries` replaces `medical_summaries` with
`medical_summary_entries` (`id` PK, `student_id`, `summary_date`, the same field columns,
`author_id`, `created_at`/`updated_at`, archive columns; `TenantScoped`, composite student FK) and
copies each existing summary in as the first history entry, dated by its Israel-local update day.
Purged with the student (ADR-031). Audit per entry (`entity_id` = entry id): all fields on create,
changed ones on update, `is_archived` on archive. API: `GET/POST /students/{id}/medical-summary`,
`PUT /{entry_id}`, `POST /{entry_id}/archive`, `GET /pdf` (combined), `GET /{entry_id}/pdf`.

---

## ADR-041 — Health-professions documentation ("תיעוד אישי – מקצועות הבריאות"): a row log per domain (2026-11-10)

**Decision (per the user, from a photo of the client's handwritten form):** a new student tab,
placed after risk management. The form is a table per **תחום** (health domain) with the columns
**תאריך · אישי/קבוצתי · תמיכה שניתנה · אחראי ביצוע · הערות · בקרת ביצוע**.

- **Domains are managed per institution in Settings** (add · rename · deactivate), like risk domains
  (ADR-039), but **a new institution starts with an empty list** (the user's choice). A deactivated
  domain is not offered for new rows but stays on rows already documented in it.
- **אישי/קבוצתי** is a choice of two; **אחראי ביצוע** is a multi-select of the institution's users
  (a disabled user already assigned stays, but cannot be newly assigned); the other columns are free
  text. A row must have at least one field besides the domain and date.
- **Every role writes**: managers any student, instructors students in their own workshop, and
  **professional teachers any student** — the one exception to "professional teacher = read-only
  everywhere" (the user: "every instructor or teacher can see and change it"). Deleting a row stays
  **archive-only and manager-only** (§4 rule 7).
- **PDF per domain** and a **combined PDF of all domains** (one page per domain) through
  `DocumentShell`; file name `<student> - תיעוד אישי – מקצועות הבריאות[ - <domain>].pdf`.

**Data model:** migration `0042_health_records` creates `health_domains` (`OrderedTaxonomyNode`) and
`health_records` (`student_id`, `domain_id`, `record_date`, `session_type`, `support_given`,
`responsible_user_ids` JSON, `notes`, `execution_review`, `author_id`, timestamps, archive columns;
`TenantScoped`, composite student and domain FKs). Purged with the student (ADR-031). Audit lists
changed field names only. API: `GET/POST /students/{id}/health-records`, `GET
/responsible-candidates`, `PUT /{record_id}`, `POST /{record_id}/archive`, `GET /pdf[?domain_id=]`;
domains: `GET /health-domains` (any role), `POST` / `PATCH /health-domains/{id}` (manager).

## ADR-042 — Social-worker note becomes manager-only (2026-11-12)

**Decision (per the user):** instructors no longer read the social-worker note (Tab 3); professional
teachers stay blocked. Only managers read and write it. Supersedes the instructor "read only" of
ADR-024.

- **Server:** every `/students/{id}/social-note` endpoint — list, per-entry and combined PDF — now
  requires `Manager`; an instructor gets 403 like the professional teacher.
- **UI:** the "סיכום עו״ס" tab and its help section are shown to managers only.

## ADR-043 — Supported employment: work style + tab renamed "שילוב במקום העבודה" (2026-11-12)

**Decision (per the user):**
- A new field **סגנון עבודה** with the options **אישי / קבוצתי**, placed right below מקום העבודה
  on screen, in the form and in the PDF. It is optional (empty shows "—").
- The student-screen tab label changes from "עבודה נתמכת" to **"שילוב במקום העבודה"**. The card
  and PDF title stay "ניתוח עבודה נתמכת" (the source form's name).

**Data model:** migration `0044_employment_work_style` adds a nullable
`supported_employments.work_style` (`String(16)`), stored by value (`individual` / `group`) via
`values_callable`, like the risk category (0043). API: `work_style` on the supported-employment
GET/PUT body; an unknown value answers 422. Audit lists it among the changed fields.

## ADR-044 — Functional report becomes manager-only (2026-11-15)

**Decision (per the user):** instructors and professional teachers no longer read the functional
report (Tab 5, Form 33). Only managers read and write it. Supersedes the instructor and
professional-teacher "read only" of ADR-020 / ADR-036.

- **Server:** every `/students/{id}/functional-report` endpoint — list, per-report and combined
  PDF — now requires `Manager`; an instructor or a professional teacher gets 403.
- **UI:** the "דוח תפקודי" tab and its help section are shown to managers only.

---

## ADR-045 — Optional student phone number (2026-11-17)

**Decision (per the user):** Tab 4's identity section gets a **טלפון** field for the student.
It is **optional** — saving without it is valid, and an empty phone is hidden on screen and in the
details PDF like every other empty field.

**Data model:** migration `0045_student_phone` adds a nullable `student_details.phone`
(`String(40)`, the same limit as a contact's phone). API: `phone` on the details GET/PUT body.
Audit lists it among the changed fields. Read/write access follows the rest of Tab 4's identity
section.

---

## ADR-046 — Functional and incident reports: optional "חתום על ידי" manager (2026-12-01)

**Decision (per the user):** the functional report (Tab 5, Form 33) and the incident report
(Form 35) each get an optional **"חתום על ידי"** field: one manager of the institution who signs
the report. Anyone who may write the report fills the form, but only a manager signs it.

- **Who is listed:** the institution's **active managers** only
  (`GET /students/{id}/functional-report/signer-candidates` for managers,
  `GET /students/{id}/incident-reports/signer-candidates` for managers and instructors).
- **Default:** a new report starts with the saving user as signer when that user is a manager;
  an instructor starts with none. The field may be cleared — saving without a signer is valid.
- **Server check:** `SignerResolver` rejects (422 `invalid_signer`) a user who is not an active
  manager in the student's institution. A signer who has since been disabled or changed role is
  kept when the report is edited without changing the signer.
- **Unchanged:** "נכתב על ידי" / "הוזן על ידי" stays the user who saved the report, and the
  incident report keeps its "תפקיד" field.
- **Display:** the history card and the PDF show "חתום על ידי: <name>" only when a signer is set
  (in the incident PDF, above the signature line).
- **Data model:** migration `0047_report_signer` adds a nullable `signer_id` (FK `users.id`) to
  `functional_report_entries` and `incident_reports`. Audit lists `signer_id` among the changed
  fields when it changes.

---

## ADR-047 — Functional report PDF drops "נכתב על ידי" (2026-12-02)

**Decision (per the user):** the functional report PDF (per-report and combined) no longer prints
the author ("נכתב על ידי"). It shows only **"חתום על ידי"** (when a signer is set — ADR-046) and
the shared header card's **"הופק על ידי"** (ADR-032); with no signer, the footer is omitted. The
author is still stored and shown on the history card. Narrows ADR-046's "Unchanged" note for the
functional report PDF only; the incident report is unchanged.

---

## ADR-048 — Several signers, from any user of the institution (2026-12-02)

**Decision (per the user):** "חתום על ידי" on the functional report and the incident report takes
**several signers**, and each may be **any active user of the institution** — managers,
instructors and professional teachers alike. Supersedes ADR-046's single manager signer.

- **Who is listed:** the institution's **active users** (same `signer-candidates` endpoints).
- **Default:** a new report starts with the saving user as its one signer (any role); more may
  be added and all may be removed — saving without signers is valid.
- **Server check:** `SignerResolver` rejects (422 `invalid_signer`) any id that is not an active
  user of the student's institution; a signer who has since been disabled is kept when the
  report is edited and that signer stays selected. Duplicates are dropped, order is kept, at
  most 20 signers.
- **API:** requests send `signer_ids: string[]`; responses return `signers: [{id, full_name}]`.
  An update of the functional report without `signer_ids` keeps the current signers.
- **Display:** the history card and the PDF show "חתום על ידי: <name>, <name>" only when at
  least one signer is set.
- **Data model:** migration `0048_report_signers` replaces `signer_id` with a JSON `signer_ids`
  list on `functional_report_entries` and `incident_reports`, copying any existing signer. Audit
  lists `signer_ids` among the changed fields when the list changes.

## ADR-049 — Network managers: one manager, several institutions, one at a time (2026-12-15)

**Context:** an organization runs several institutions and wants one manager to work in all of
them. Until now a user belonged to exactly one institution (ADR-018).

**Decision (per the user):**
- A **network manager** is an ordinary `manager` with a home institution, plus **access grants**
  to other institutions. No new role, no change to the role check constraint.
- **Only the super admin** grants and revokes access, from one **"מנהלי רשת"** dialog on the
  institutions console: pick a manager from a list of **all active managers** (grouped by home
  institution) and tick **any number of institutions**; saving sets the whole selection, and
  unticking revokes. (Changed 2026-12-20 per the user — replaced typing home institution + e-mail
  per target institution.) The super admin therefore sees managers' names and e-mails, and no other
  users. Choosing the home institution is rejected (409). A grant holder who is no longer an active
  manager stays listed so the leftover access can be cleared, but cannot receive more.
- The manager works in **one institution at a time**. The sidebar shows an **"מוסד פעיל"**
  selector (home first, then granted ones by name); switching stores the choice on the login
  session (`user_sessions.active_institution_id`) and clears the client cache.
  Browser tabs share one login session, so switching in one tab reloads the others into the
  same institution — a tab never shows one institution while writing to another.
- In a granted institution the manager is a **full manager** — every tab, Settings, user
  management and permanent student delete — because the tenant binding simply points at that
  institution; nothing below it changes.
- Every request re-checks the grant: the role must still be `manager`, the grant must exist and
  the institution must be active; otherwise the request quietly falls back to the home
  institution. Switching to an institution without access answers **404**.
- The network manager is a **member** of each granted institution: listed in Settings → users
  (marked **"מנהל רשת"**, read-only there — the local managers cannot edit, disable or re-invite
  them; the API answers 404), in "אחראי ביצוע", "חתום על ידי" and the meeting staff dropdown.
- No combined multi-institution view — every query still sees exactly one institution.

**Implementation:** `NetworkAccessGrant` (`network_access_grants`, PK `user_id + institution_id`,
`granted_by`, `granted_at`) + `user_sessions.active_institution_id` (migration
`0049_network_managers`). `ActiveInstitutionResolver` decides the effective institution in
`get_current_user`; `require_tenant` uses the bound institution. `TenantFilter` lets a `User` row
through when it is home in the bound institution **or** a manager granted into it.
`UserRepository.is_member` replaces the home-institution comparisons in the signer and
responsible-user resolvers; `get_home_member` limits user management to home users. Endpoints:
`GET /auth/institutions`, `PUT /auth/active-institution`, `GET /network-managers` and
`PUT /network-managers/{user_id}` (the full list of granted institutions).
Every institution added or removed writes its own `network_access` audit entry. An institution purge removes grants into
and out of it and clears sessions that were inside it.

**Alternatives:** a combined view across institutions — rejected for now: it breaks the
one-institution-per-request model all three isolation layers rely on. A separate
`network_manager` role without a home institution — rejected: it needs a constraint change and a
second account model for no gain. Letting institution managers grant access — rejected by the
user; the super admin owns cross-institution access.

## ADR-050 — Commit before the response is sent (2026-12-20)

**Context:** since FastAPI 0.118 a `yield` dependency finishes **after** the response is sent, so
the database commit in `Database.session()` ran after the client already had its answer. The next
request could read the old state: a login was followed by a 401 in about a third of immediate
follow-ups, and a failed commit would still have been reported as success.

**Decision (approved by the user):** routes take the session only through the shared `SessionDep`
in `client/database/provider.py`, declared with `scope="function"`, which commits and closes the
session before the response leaves. A route never declares its own `Depends(get_session)`.
`fastapi>=0.121` is required for dependency scopes. `test_session_commit_order.py` guards the order.

**Alternatives:** explicit commits inside individual services — rejected: easy to forget, and it
splits one request into several transactions. Pinning an old FastAPI — rejected.

## Open / deferred items (not yet ADRs)
- **Tab 4 extra sections** — the manager builds the headings/sub-headings themselves in Settings
  (ADR-011 mechanism implemented); no fixed names needed.
- **Login/student-screen design variation** — pick among the design's variations (frontend).


_Resolved: Hebrew font = **Heebo** default (ADR-016); email provider = **Gmail SMTP** (ADR-014);
new-institution template, institution fields, manager access recovery and multi-institution
password reset (ADR-018 follow-ups)._
