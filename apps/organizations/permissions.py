"""Tenant resolution and RBAC permission classes for DRF views."""

from __future__ import annotations

import uuid
from typing import Any

from rest_framework.exceptions import ValidationError
from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request

from apps.organizations.models import Membership


class HasOrganizationAccess(BasePermission):
    """Resolves X-Organization-ID header and validates active Membership.

    - Missing or malformed UUID -> 400 Bad Request
    - Unauthorized / inactive org or membership -> 403 Forbidden
    - On success -> attaches request.organization and request.membership
    """

    message = "You do not have active access to this organization."

    def has_permission(self, request: Request, view: Any) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False

        raw_org_id = request.headers.get("X-Organization-ID", "").strip()
        if not raw_org_id:
            raise ValidationError({"detail": "X-Organization-ID header is required."})

        try:
            org_uuid = uuid.UUID(raw_org_id)
        except ValueError as exc:
            raise ValidationError(
                {"detail": "X-Organization-ID header must be a valid UUID."}
            ) from exc

        membership = (
            Membership.objects.select_related("organization")
            .filter(
                user=request.user,
                organization_id=org_uuid,
                is_active=True,
                organization__is_active=True,
            )
            .first()
        )
        if membership is None:
            return False

        request.organization = membership.organization  # type: ignore[attr-defined]
        request.membership = membership  # type: ignore[attr-defined]
        return True


class IsOrgViewer(HasOrganizationAccess):
    """Allows OWNER, MANAGER, and VIEWER."""

    allowed_roles: tuple[str, ...] = (
        Membership.Role.OWNER,
        Membership.Role.MANAGER,
        Membership.Role.VIEWER,
    )

    def has_permission(self, request: Request, view: Any) -> bool:
        if not super().has_permission(request, view):
            return False
        membership: Membership = request.membership  # type: ignore[attr-defined]
        return membership.role in self.allowed_roles


class IsOrgManager(IsOrgViewer):
    """Allows OWNER and MANAGER."""

    allowed_roles = (
        Membership.Role.OWNER,
        Membership.Role.MANAGER,
    )


class IsOrgOwner(IsOrgViewer):
    """Allows only OWNER."""

    allowed_roles = (Membership.Role.OWNER,)


class IsOrgOwnerOrReadOnly(HasOrganizationAccess):
    """Allows any active member on safe methods, and only OWNER on write methods."""

    def has_permission(self, request: Request, view: Any) -> bool:
        if not super().has_permission(request, view):
            return False
        if request.method in SAFE_METHODS:
            return True
        membership: Membership = request.membership  # type: ignore[attr-defined]
        return membership.role == Membership.Role.OWNER


class IsOrgManagerOrReadOnly(HasOrganizationAccess):
    """Allows any active member on safe methods, OWNER/MANAGER on create/update, OWNER only on DELETE."""

    def has_permission(self, request: Request, view: Any) -> bool:
        if not super().has_permission(request, view):
            return False
        if request.method in SAFE_METHODS:
            return True
        membership: Membership = request.membership  # type: ignore[attr-defined]
        if request.method == "DELETE":
            return membership.role == Membership.Role.OWNER
        return membership.role in (Membership.Role.OWNER, Membership.Role.MANAGER)
