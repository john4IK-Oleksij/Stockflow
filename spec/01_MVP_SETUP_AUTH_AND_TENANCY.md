# 01. MVP: Project Setup, Authentication & Multi-Tenancy (Phases 1–2)

## Goal
Bootstrap the Django + DRF + PostgreSQL project, implement `CustomUser` with JWT authentication, build the `Organization` / `Membership` multi-tenancy layer with `X-Organization-ID` resolution, and expose `/healthz/`.

---

## Step 1.1: Project Bootstrap & Tooling

### Tasks
1. Initialize virtual environment and install core dependencies:
   - `django>=5.1,<6.0`
   - `djangorestframework`
   - `djangorestframework-simplejwt`
   - `drf-spectacular`
   - `django-filter`
   - `django-cors-headers`
   - `django-environ`
   - `psycopg[binary]`
   - Dev/Test: `pytest`, `pytest-django`, `factory-boy`, `ruff`
2. Create `pyproject.toml` with Ruff rules (`line-length = 100`, `select = ["E", "F", "W", "I", "B", "UP"]`) and `pytest` settings (`DJANGO_SETTINGS_MODULE = "config.settings.local"`).
3. Split settings into `config/settings/base.py`, `local.py`, and `production.py`.
4. Configure `.env.example` (no real secrets) and `.gitignore`.

---

## Step 1.2: Common Base Models & Tenant Manager (`apps/common`)

### `BaseModel` (Abstract)
- `id`: `UUIDField(primary_key=True, default=uuid.uuid4, editable=False)`
- `created_at`: `DateTimeField(auto_now_add=True, db_index=True)`
- `updated_at`: `DateTimeField(auto_now=True)`

### `TenantModel` (Abstract, inherits `BaseModel`)
- `organization`: `ForeignKey("organizations.Organization", on_delete=models.CASCADE, related_name="%(class)ss")`
- Custom Manager: `objects = TenantManager()`

### `TenantQuerySet` & `TenantManager`
```python
class TenantQuerySet(models.QuerySet["T"]):
    def for_org(self, organization: Organization) -> Self:
        return self.filter(organization=organization)
```
- **Rule**: Every tenant-scoped ViewSet MUST call `Model.objects.for_org(request.organization)` in `get_queryset()`.

---

## Step 1.3: Custom User & JWT Auth (`apps/accounts`)

### `CustomUser` (inherits `AbstractBaseUser`, `PermissionsMixin`, `BaseModel`)
- `email`: `EmailField(unique=True)` — `USERNAME_FIELD = "email"`
- `full_name`: `CharField(max_length=150, blank=True)`
- `is_active`: `BooleanField(default=True)`
- `is_staff`: `BooleanField(default=False)`
- Custom `CustomUserManager` (`create_user`, `create_superuser`).

### Auth Endpoints (`/api/v1/auth/`)
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/auth/register/` | Register new user (`email`, `password`, `full_name`) |
| `POST` | `/api/v1/auth/token/` | Obtain JWT `access` + `refresh` pair |
| `POST` | `/api/v1/auth/token/refresh/` | Refresh `access` token (with rotation) |
| `POST` | `/api/v1/auth/logout/` | Blacklist `refresh` token |
| `GET` | `/api/v1/auth/me/` | Return current user profile + list of memberships |

---

## Step 1.4: Organizations & RBAC (`apps/organizations`)

### Models
1. **`Organization`** (inherits `BaseModel`):
   - `name`: `CharField(max_length=120)`
   - `slug`: `SlugField(max_length=120, unique=True)`
   - `currency`: `CharField(max_length=3, default="UAH")`
   - `is_active`: `BooleanField(default=True)`
2. **`Membership`** (inherits `BaseModel`):
   - `user`: `ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="memberships")`
   - `organization`: `ForeignKey(Organization, on_delete=models.CASCADE, related_name="memberships")`
   - `role`: `CharField(choices=[("OWNER", "Owner"), ("MANAGER", "Manager"), ("VIEWER", "Viewer")])`
   - `is_active`: `BooleanField(default=True)`
   - **Constraint**: `UniqueConstraint(fields=["user", "organization"], name="uniq_membership_user_org")`

### Tenant Resolution & Permissions
- `TenantContextMixin` (or DRF `HasOrganizationAccess` permission):
  - Reads `X-Organization-ID` header.
  - Validates UUID, active organization, and active `Membership`.
  - Sets `request.organization` and `request.membership`.
- Role permission classes:
  - `IsOrgViewer` (allows `OWNER`, `MANAGER`, `VIEWER` on safe methods)
  - `IsOrgManager` (allows `OWNER`, `MANAGER` on write methods)
  - `IsOrgOwner` (allows only `OWNER`)

### Organization Endpoints (`/api/v1/organizations/`)
| Method | Endpoint | Permission | Description |
|---|---|---|---|
| `GET` | `/api/v1/organizations/` | Authenticated | List organizations where user is an active member |
| `POST` | `/api/v1/organizations/` | Authenticated | Create organization & auto-assign creator as `OWNER` |
| `GET/PATCH` | `/api/v1/organizations/current/` | `IsOrgViewer` / `IsOrgOwner` | View or update active org (`X-Organization-ID`) |
| `GET/POST` | `/api/v1/organizations/members/` | `IsOrgViewer` / `IsOrgOwner` | List or invite/add members with role |
| `PATCH/DELETE` | `/api/v1/organizations/members/<uuid>/` | `IsOrgOwner` | Change role or deactivate member (cannot remove last `OWNER`) |

---

## Step 1.5: Healthcheck & Demo Seed Command

1. **`GET /healthz/`** (public, no auth):
   - Executes `SELECT 1` on PostgreSQL.
   - Returns `200 OK` `{"status": "ok", "database": "ok"}` or `503 Service Unavailable`.
2. **`python manage.py seed_demo`**:
   - Idempotent command that creates:
     - 2 Organizations: *Wine Bar Lviv* (`wine-bar-lviv`) and *Coffee Roastery Kyiv* (`coffee-kyiv`).
     - Demo users (`owner@winebar.demo`, `manager@winebar.demo`, `owner@coffee.demo`) with roles.
     - Initial warehouses, categories, and products (extended in Phase 2).

---

## Acceptance Criteria
- [x] `POST /api/v1/auth/register/` and `/token/` work with `email` + `password`.
- [x] Creating an organization automatically creates an `OWNER` `Membership`.
- [x] Requests without `X-Organization-ID` to tenant-scoped routes return `400`.
- [x] Requests with another user's `X-Organization-ID` return `403`.
- [x] `GET /healthz/` returns `200 OK`.
- [x] `ruff check .` passes with 0 issues.

---

## Post-Production Hardening Notes (Verified)
- **RBAC `DELETE` Restriction:** `IsOrgManagerOrReadOnly` allows `OWNER` and `MANAGER` on `POST`/`PATCH`/`PUT`, but restricts `DELETE` on tenant catalog/warehouse/supplier resources strictly to `OWNER` (`403 Forbidden` for `MANAGER`).
- **Silent JWT Refresh:** Frontend client stores `refresh` token in `sessionStorage` and automatically refreshes expired 15-minute `access` tokens via `POST /api/v1/auth/token/refresh/` (with rotation) on `401`, seamlessly retrying the failed request.
- **Direct Employee Provisioning & Active Members List:** `POST /api/v1/organizations/members/` allows an `OWNER` to provision a brand-new employee (`email`, `full_name`, `password`, `role`) directly into their organization (no SMTP required). `GET /api/v1/organizations/members/` returns only `is_active=True` members by default (pass `?include_inactive=true` for audit history).
