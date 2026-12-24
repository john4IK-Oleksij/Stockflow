# StockFlow — Agent Instructions

This file defines repository-wide working rules for coding agents. It is a workflow and discipline guide, not authorization to implement the entire roadmap at once.

---

## 1. Communication

- Communicate with the user in Ukrainian (Cyrillic or Latin transliteration).
- Write repository instructions, code comments, and technical documentation in English unless the user requests Ukrainian (e.g., `README_UA.md`).
- Before changing behavior, establish the task scope and relevant specifications. Ask only when a material product, security, data, or architecture decision cannot be inferred safely.

---

## 2. Start Every Task by Checking Context

1. Read this `AGENTS.md` file.
2. Read `README.md` for project overview and setup.
3. Read `spec/README.md` (the index) and open **only** the specifications relevant to the current task.
4. Inspect current implementation, related tests, migrations, and `git status` before editing. Preserve uncommitted user changes.
5. Never treat roadmap checkmarks or prose in `spec/` as proof that a feature is implemented or verified. Always verify the actual code.

---

## 3. Source of Truth & Conflicting Requirements

Interpret requirements in this strict priority order:
1. The user's direct request for the current task.
2. This `AGENTS.md` file.
3. The relevant module specification in `spec/` (with `spec/spec-security-infra.md` authoritative for security).
4. `README.md` / `README_UA.md`.
5. Current code and roadmap (as evidence of current state, not permission to change unrelated modules).

If requirements conflict or a material decision is missing:
- **Do NOT silently choose, invent a requirement, or hide the conflict.**
- Explain the conflict, its practical consequence, and ask the user.

---

## 4. Scope & Implementation Discipline

- Make the **smallest complete change** that satisfies the current iteration's acceptance criteria.
- Keep each business rule in **one authoritative place** (`services.py`). Do not duplicate business logic across views, serializers, models, templates, or JavaScript.
- Do not add dependencies, frameworks, abstractions, or features outside the approved iteration without explicit user approval.
- Never commit, push, merge, deploy, or start the next iteration without explicit user approval.

### Honest Verification Vocabulary
- **Specified**: documented in `spec/`.
- **Implemented**: code/config exists in the repo.
- **Verified**: automated tests or live checks actually ran and passed on the target environment.
- **SQLite is NOT proof of PostgreSQL concurrency, `SELECT FOR UPDATE`, or DB constraint behavior.**

---

## 5. Security Requirements

Before implementing any security-sensitive change (auth, JWT, RBAC, multi-tenancy, stock mutations, procurement, admin, exports, error handling):
1. Identify assets, trust boundaries, entry points, and actors.
2. Enumerate concrete abuse scenarios (IDOR, cross-tenant FK injection, mass assignment, race condition, replay, brute force, XSS).
3. Map each threat to a verifiable server-side mitigation.
4. Add tests for **both allowed and denied** direct API requests.
5. Never hard-code secrets, passwords, or tokens; never print `.env` contents or log raw tokens/credentials.
6. Never claim OWASP or GDPR compliance without formal evidence.
7. Never use bare `except Exception: pass` — log or raise a domain exception.
8. Serialize OWNER membership changes by locking the organization row before the membership row and last-owner count.
9. Existing-account invite acceptance requires authentication as the invited account and never changes its password; new accounts may set a password through the one-time invite.
10. Keep PO edit and state-transition checks in the procurement service and lock the PO row for both operations.
11. Reserve an idempotency key, mutate stock, and save the replay response in one transaction. Concurrent requests must replay or return `422`, never expose a database race error.
12. Reject FIFO consumption when balance quantity exceeds open batch quantity; do not mask missing batch records with a default product cost.
13. Run exports through Celery, serve valid XLSX for `xlsx`, separate downloads from job status JSON, and neutralize formula-like values in CSV.
14. Apply shared-cache throttling to writes and a stricter rate to report generation.
15. Django admin must not bypass domain invariants: membership inline changes are read-only unless routed through the organization service; admin password changes and deactivation revoke JWTs.

---

## 6. Database, Migrations & Data Safety

- Create migrations for model changes; never rewrite applied migration history without explicit justification.
- Never run destructive DB operations against production or real user data.
- Validate all numeric/decimal inputs against `NaN`, `Infinity`, negative values, and oversized payloads (return `400`, never `500`).
- Use `Decimal` with explicit rounding (`ROUND_HALF_UP`) for all prices, costs, and quantities.

---

## 7. Frontend Discipline (Phase 12)

- Semantic HTML5, True BEM SCSS (`src/scss/` -> `static/css/`), **zero** inline `style="..."`, **zero** `!important`.
- **No Jump on hover:** no `transform: translateY(...)` on cards/buttons.
- **No raw `innerHTML` or `|safe`** with untrusted data; use `textContent` / DOM APIs.
- **No native `alert()`, `confirm()`, or `prompt()`**; use custom toast/modal UI.
- Every `target="_blank"` link must include `rel="noopener noreferrer"`.

---

## 8. Mandatory Iteration Verification & STOP Gate

At the end of **every** iteration, BEFORE stopping:

1. **Pre-PR Adversarial / Red-Team Self-Review** across the diff and adjacent files:
   - Cross-tenant isolation (IDOR, cross-org FK injection, missing `X-Organization-ID`, inactive membership).
   - RBAC & role protection (last `OWNER` deletion/demotion, self-elevation, mass assignment of `role`/`organization`/`is_staff`).
   - Token/session lifecycle (revocation on password change, deactivation, role demotion).
   - Concurrency & DB invariants (`transaction.atomic()`, `select_for_update()`, `CheckConstraint`, `UniqueConstraint`, `Idempotency-Key` races).
   - Concurrent OWNER changes, PO edit vs approval, and same-key inventory retries.
   - Existing-account invitation cannot change credentials; tenant export access and spreadsheet formula injection.
   - Tech-admin membership edits cannot bypass owner checks/audit, and password or account deactivation from admin revokes tokens.
   - Input hygiene (`NaN`/`Infinity`, oversized payloads, secret-free logs, `manage.py check --deploy` under prod env).
2. Run test suite: `pytest` (or `uv run pytest`).
3. Run linter: `ruff check .` (or `uv run ruff check .`).
4. Report exact results, files changed, any holes found & fixed during self-review, and any open/residual risks.
5. **STOP** and wait for explicit user approval before committing, pushing, or starting the next iteration.
