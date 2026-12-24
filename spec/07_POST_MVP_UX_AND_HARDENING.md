# 07. Post-MVP UX, Self-Service SaaS Cabinet & Tech-Admin Architecture

## Goal
Capture all production UX, security, and operational standards introduced during live Railway testing so future iterations preserve them as invariants.

---

## 1. Self-Service Bilingual SaaS Cabinet (`/`)

- **Root Serving:** Django serves `frontend/index.html` at `/` and `frontend/static/` via WhiteNoise at `/static/`.
- **Bilingual i18n (PL Default + UK):** All navigation, buttons, forms, role labels (`Właściciel/Menedżer/Obserwator` ↔ `Власник/Менеджер/Спостерігач`), PO actions, and `AuditLog` entries switch dynamically between Polish (`pl`) and Ukrainian (`uk`), persisted in `localStorage`.
- **Light / Dark Theme:** Toggled via HTML SVG Sun/Moon icon (`.theme-icon--sun` / `.theme-icon--moon`) on both the auth screen and topbar; includes `:-webkit-autofill` styling for dark mode.
- **CSS Discipline:** Pure BEM SCSS (`frontend/src/scss/main.scss` -> `frontend/static/css/main.css`), `px` units only (zero `rem`), zero `!important`, zero inline `style="..."`, explicit `[hidden] { display: none; }` for flex/grid containers, all SVG icons in HTML/DOM (never in CSS).
- **Auth & Onboarding:**
  - Login + Register tabs with `name="username"` / `autocomplete="username"` and `name="password"` for Chrome Password Manager compatibility.
  - Password eye toggle defaults to closed/crossed-out eye (`type="password"`) on every page load.
  - Users with `0` organizations see a «Create First Organization» onboarding screen (with auto-slugification) and sidebar navigation is guarded until an org exists.
- **Full CRUD & Role-Aware UI:**
  - Creation modals for Categories, Products, Warehouses, Suppliers, Purchase Orders, Movements, and Team Members (with empty-prerequisite toast guards).
  - Pen edit icon (`PATCH`) for `OWNER` and `MANAGER` on Products, Warehouses, Suppliers.
  - Trash delete icon (`DELETE` with custom modal confirmation, zero native `confirm()`) and Team role-change/deactivation controls visible strictly to `OWNER`.
  - `OWNER` can directly provision new employees (`email`, `full_name`, temporary `password`, `role`) in `Zespół`; deactivated members disappear immediately from the active list; all users can change their password in `Ustawienia` (`POST /api/v1/auth/change-password/`).
  - **Brevo 15-Min Email Invites + Branded Bilingual PDF (`fpdf2`):** `POST /api/v1/organizations/invites/` creates a 15-minute one-time `OrganizationInvite` and sends a bilingual (`PL + UK`) HTML email with a branded, colorful `fpdf2` PDF onboarding sheet (navy header with `SF` logo, emerald accents, localized role/instructions in PL + UK using Unicode TTF fonts, clickable CTA button, and wrapped URL box) via Brevo HTTP API (`BREVO_API_KEY`, `DEFAULT_FROM_EMAIL`). Employees activate via `/?invite=<token>` (`POST /api/v1/organizations/invites/accept/`), setting their own password (with eye icon on all password fields).
  - Existing accounts accept organization invites only while authenticated as the invited account; invite acceptance never resets an existing password. New accounts still set their password through the one-time invite flow.
  - Contextual debounced (`300ms`) search on 5 tabs (`Products`, `Warehouses`, `Orders`, `Suppliers`, `Team`), hidden on non-searchable tabs.
  - Centered 3D origami folding-square preloader (`~1/5 vh`) shown immediately on tab switches to prevent stale-view lag.
  - **Interactive SVG Charts & 10-Color Warehouse Tags (`Panel` & `Analityka`):**
    - Distinct palettes: `IN` emerald (`#109963`), `OUT` rose-red (`#e11d48`); warehouses use 10 distinct sequential colors (`0..9`, zero hash collisions) shared between the donut chart and `.wh-tag` badges (which also show warehouse addresses on hover).
    - Interactive cross-filtering: clicking a warehouse segment/legend filters the `IN vs OUT` bar chart (`source_warehouse` / `target_warehouse`); clicking `Ogólne / Загальна`, `IN`, or `OUT` toggles movement type.
    - `Analityka` provides clean text tabs (`Tabela / Wykresy` with active green highlight) and places `Export CSV` at the bottom (`.analytics-footer`).
  - **Production DB Connection Health Checks:** `CONN_HEALTH_CHECKS = True` in `config/settings/production.py` prevents first-request `HTTP 500` after Railway container sleep.
  - **Live Health Indicator & Top-Center Toast Banner:** `.health-dot` next to the `SF StockFlow` logo pings `/healthz/` on load and every 60s (emerald = Online, red = Offline); `.toast` notifications render at top-center (`top: 18px`) with emerald (success) and rose-red (error) gradients.

---

## 2. Fullscreen Bilingual Error Page (`frontend/error.html`)

- Uses `/static/image/destroyed_warehouse.jpg` as a fullscreen background with a centered frosted-glass card (`backdrop-filter: blur(10px)`).
- Human-friendly, non-technical PL/UK explanations for `400`, `401`, `403`, `404`, `405`, `409`, `422`, `429`, `500`, `502`, `503` + `Back` and `Home` buttons.
- Wired to Django `handler400`, `handler403`, `handler404`, `handler500` (while `/api/` routes continue returning JSON) and previewable at `/error/<code>/`.

---

## 3. Clean Multi-Tenant SaaS Tech-Admin (`/admin/`)

- **Zero Client Business Clutter:** `Category`, `Product`, `Warehouse`, `StockBalance`, `StockMovement`, `Supplier`, `PurchaseOrder` are intentionally unregistered from `/admin/` (tenants manage their own business data in `/`).
- **Only 3 Platform Sections:**
  1. `1. Firmy i Role` (`Organization` with `members/warehouses/products` counters, inline `Membership`, and bulk Block/Unblock actions).
  2. `2. Konta użytkowników` (`CustomUser` with bulk Block + immediate JWT revocation action).
  3. `3. Audyt i Bezpieczeństwo` (`AuditLog`, strictly read-only).
- Internal `Group`, `OutstandingToken`, and `BlacklistedToken` tables are hidden from the admin sidebar.
- Organization admin shows memberships in a read-only inline; role/active changes go through the organization service so owner guards, token revocation, and audit events apply. Password edits and user deactivation in account admin revoke JWTs.
- Includes one-click `PL ↔ UK` language switcher in the admin header (`frontend/admin/base_site.html` + `LocaleMiddleware`), dynamic bilingual section/model names (`bilingual_get_app_list` in `apps/common/apps.py`), and `admin.site.site_url = None` (hiding the irrelevant "View site" link for multi-tenant tech-admin).
