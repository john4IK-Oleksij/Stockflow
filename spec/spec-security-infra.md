# Security & Infrastructure Specification — StockFlow

> This document defines target security controls, threat mitigations, and deployment invariants. It is **not** a certification of OWASP/GDPR compliance. Every control must be verified with code and tests (`Specified` -> `Implemented` -> `Verified`).

---

## 1. Fail-Closed Production Configuration

1. **No Silent SQLite Fallback in Production:**
   - Default `DEBUG = False`.
   - When `DEBUG = False`, startup MUST raise `ImproperlyConfigured` if `DATABASE_URL` is missing or is not PostgreSQL (`postgres://` / `postgresql://`).
   - SQLite is permitted only in explicit local development (`config/settings/local.py`) and is **never** proof of PostgreSQL locking/concurrency behavior.
2. **Zero Hardcoded Secrets:**
   - `SECRET_KEY`, `DATABASE_URL`, `REDIS_URL`, and SMTP/API credentials are loaded exclusively from environment variables.
   - Startup MUST fail when `DEBUG = False` and `SECRET_KEY` is missing or matches a dev placeholder.
   - `.env` is in `.gitignore` and `.dockerignore`; never log or print secrets.
3. **Transport, Hosts & Headers:**
   - Explicit `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, and `CORS_ALLOWED_ORIGINS` from env.
   - Production enforces `SECURE_SSL_REDIRECT = True`, `SESSION_COOKIE_SECURE = True`, `CSRF_COOKIE_SECURE = True`, `SESSION_COOKIE_HTTPONLY = True`, `X_FRAME_OPTIONS = "DENY"`, `SECURE_CONTENT_TYPE_NOSNIFF = True`, and `SECURE_HSTS_SECONDS = 31536000` (only when HTTPS is confirmed).
   - `python manage.py check --deploy` must pass with `0` warnings/errors under simulated production env.

---

## 2. Multi-Tenancy, RBAC & Role Integrity

1. **Strict Tenant Isolation (IDOR / BOLA Prevention):**
   - Every tenant-scoped ViewSet MUST filter via `Model.objects.for_org(request.organization)`.
   - UUIDs are **never** authorization. Accessing another organization's object by valid UUID must return `404 Not Found` (or `403 Forbidden` if header org is unauthorized).
   - **Cross-Tenant FK Validation:** When creating/updating a `Product`, `StockMovement`, or `PurchaseOrder`, serializers and services MUST verify that every referenced FK (`category`, `warehouse`, `supplier`, `product`) belongs to `request.organization`.
2. **Mass Assignment Protection:**
   - Every serializer defines explicit `fields` and `read_only_fields`.
   - `organization`, `role`, `is_staff`, `is_superuser`, `is_active`, `status`, and `performed_by` can never be injected via untrusted request payloads.
3. **Last-Owner & Self-Protection:**
   - An organization MUST always retain at least one active `OWNER`. Attempting to delete, deactivate, or demote the last active `OWNER` returns `409 Conflict`.
   - Membership OWNER changes MUST first lock the organization row inside the transaction, then lock/update the membership and count active owners. This serializes changes to different OWNER rows.
   - A user cannot elevate their own role.
4. **Token & Session Revocation:**
   - Password change, account deactivation, or role demotion MUST immediately invalidate active refresh tokens (via `SimpleJWT` blacklist / token version check on `CustomUser.token_version`) so revoked users cannot keep operating.
   - A one-time invite may create a new account and set its password. For an existing account, acceptance requires an authenticated session for that account and MUST NOT modify its password or reactivate a deactivated account.
   - Adding, reactivating, demoting, or deactivating a membership and issuing an invite MUST create an organization-scoped audit event without recording credentials or invite tokens.
   - Django admin password changes and account deactivation MUST call the same token-revocation service as API operations. Tenant membership controls in admin MUST be read-only unless they delegate to the organization service.

---

## 3. Input Validation, Concurrency & Idempotency

1. **Numeric & Financial Precision:**
   - All quantities, prices, and unit costs use `Decimal` (`ROUND_HALF_UP`).
   - Reject `NaN`, `Infinity`, `-Infinity`, negative quantities, and oversized payloads with `400 Bad Request` (never `500`).
2. **Database-Level Invariants:**
   - Application-level checks alone are insufficient. Enforce `CheckConstraint` (`quantity >= 0`, `movement.quantity > 0`) and composite `UniqueConstraint` in PostgreSQL.
3. **Concurrency & Deadlock Safety:**
   - All stock mutations and PO receipts run inside `transaction.atomic()` with `select_for_update()`.
   - Inter-warehouse transfers lock `StockBalance` rows in deterministic UUID ascending order to prevent deadlocks.
   - PO edits lock the PO row and check `DRAFT` under that lock before changing fields or line items. The state-transition service locks the same row.
4. **Idempotency:**
   - `Idempotency-Key` is scoped to `(organization, key, endpoint)` with SHA-256 payload hash verification (`422` on payload mismatch, cached response + `Idempotent-Replayed: true` on exact retry).
   - Reserve the unique idempotency record, perform the business mutation, and store the response in one database transaction. Concurrent identical retries replay the committed response; a different payload returns `422`; no race may return a raw `IntegrityError` or commit a second mutation.
5. **Abuse Prevention for Writes & Exports:**
   - Use the shared Redis-backed cache to throttle write-heavy API endpoints. Export generation has its own stricter per-user rate limit.
   - Export files are tenant-scoped at both status and download endpoints. Do not include file contents in status JSON.
   - CSV values from tenant-controlled data MUST be escaped against spreadsheet formula injection. `xlsx` responses must be valid XLSX workbooks, not CSV renamed with an `.xlsx` extension.

---

## 4. Abuse Prevention, Error Handling & Observability

1. **Rate Limiting (Throttling):**
   - Apply DRF throttling on `/api/v1/auth/token/`, `/api/v1/auth/register/`, and write-heavy endpoints.
   - Use **Redis** as the shared cache backend in production (local-memory cache is not cluster-wide protection across multiple Gunicorn workers).
   - Extract client IP only from trusted proxy configuration.
2. **Safe Error Responses & Logging:**
   - Consistent JSON error envelope; never expose stack traces, SQL queries, or internal paths in production responses.
   - Never log passwords, JWTs, `Authorization` headers, or API keys.
   - Zero bare `except Exception: pass`.
3. **Honest `/healthz/` Endpoint:**
   - Verify actual PostgreSQL (`SELECT 1`) and Redis (`PING`, once Redis is added) connectivity without exposing credentials or internal error details.

---

## 5. Mandatory Pre-PR Adversarial / Red-Team Checklist

Before completing any iteration or opening a PR:
- [ ] Attempt cross-tenant read/write/FK injection with User A's token + Org B's UUIDs.
- [ ] Attempt `VIEWER` write operations and last-`OWNER` demotion/deletion.
- [ ] Verify token invalidation after password change or user deactivation.
- [ ] Verify `OUT`/`TRANSFER` exceeding balance returns `409` and leaves DB unchanged.
- [ ] Verify `Idempotency-Key` replay and payload-mismatch (`422`).
- [ ] Race two OWNER demotions/deactivations and confirm at least one active OWNER remains on PostgreSQL.
- [ ] Race a PO edit with approval and confirm the locked service either completes the DRAFT edit first or returns `409` after approval.
- [ ] Race identical idempotency-key requests on PostgreSQL and confirm one mutation with replay; race different payloads and confirm `422`.
- [ ] Confirm existing-account invite acceptance requires that account's authentication and never changes its password.
- [ ] Confirm admin password change/account deactivation invalidates old JWTs and admin membership controls cannot bypass the last-OWNER invariant.
- [ ] Verify `NaN`/`Infinity`/malformed UUIDs return `400` (never `500`).
- [ ] Verify `ruff check .` and `pytest` pass with 0 errors.
- [ ] Verify `manage.py check --deploy` passes with 0 warnings under production env.
