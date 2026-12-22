"""Authoritative business logic for Organization and Membership management."""

from __future__ import annotations

from django.db import transaction

from apps.accounts.models import CustomUser
from apps.accounts.services import revoke_user_tokens
from apps.organizations.models import Membership, Organization

_ROLE_RANK: dict[str, int] = {
    Membership.Role.VIEWER: 1,
    Membership.Role.MANAGER: 2,
    Membership.Role.OWNER: 3,
}


class OrganizationDomainError(Exception):
    """Base domain error for organization operations."""


class LastOwnerError(OrganizationDomainError):
    """Raised when an operation would leave an organization without an active OWNER."""


class SelfRoleElevationError(OrganizationDomainError):
    """Raised when a user attempts to elevate their own role."""


class MembershipConflictError(OrganizationDomainError):
    """Raised when a user is already an active member of the organization."""


@transaction.atomic
def create_organization(
    *,
    creator: CustomUser,
    name: str,
    slug: str,
    currency: str = "UAH",
) -> Organization:
    """Create a new organization and assign the creator as active OWNER."""
    organization = Organization.objects.create(
        name=name.strip(),
        slug=slug.strip().lower(),
        currency=currency.strip().upper(),
    )
    Membership.objects.create(
        user=creator,
        organization=organization,
        role=Membership.Role.OWNER,
        is_active=True,
    )
    return organization


@transaction.atomic
def add_member(
    *,
    organization: Organization,
    user: CustomUser,
    role: str,
) -> Membership:
    """Add a user to an organization or reactivate an inactive membership."""
    existing = (
        Membership.objects.select_for_update().filter(organization=organization, user=user).first()
    )
    if existing is not None:
        if existing.is_active:
            raise MembershipConflictError("User is already an active member of this organization.")
        existing.role = role
        existing.is_active = True
        existing.save(update_fields=["role", "is_active", "updated_at"])
        return existing

    return Membership.objects.create(
        organization=organization,
        user=user,
        role=role,
        is_active=True,
    )


@transaction.atomic
def update_member(
    *,
    actor: CustomUser,
    membership: Membership,
    role: str | None = None,
    is_active: bool | None = None,
) -> Membership:
    """Update a member's role or active status with last-OWNER and revocation guards."""
    locked_membership = (
        Membership.objects.select_for_update()
        .select_related("user", "organization")
        .get(pk=membership.pk)
    )

    new_role = role if role is not None else locked_membership.role
    new_is_active = is_active if is_active is not None else locked_membership.is_active

    # Prevent self-elevation
    if (
        locked_membership.user_id == actor.id
        and _ROLE_RANK[new_role] > _ROLE_RANK[locked_membership.role]
    ):
        raise SelfRoleElevationError("Users cannot elevate their own role.")

    # Protect the last active OWNER
    was_active_owner = (
        locked_membership.role == Membership.Role.OWNER and locked_membership.is_active
    )
    will_be_active_owner = new_role == Membership.Role.OWNER and new_is_active
    if was_active_owner and not will_be_active_owner:
        active_owners_count = (
            Membership.objects.select_for_update()
            .filter(
                organization=locked_membership.organization,
                role=Membership.Role.OWNER,
                is_active=True,
            )
            .count()
        )
        if active_owners_count <= 1:
            raise LastOwnerError(
                "Cannot demote or deactivate the last active OWNER of the organization."
            )

    role_demoted = _ROLE_RANK[new_role] < _ROLE_RANK[locked_membership.role]
    deactivated = locked_membership.is_active and not new_is_active

    locked_membership.role = new_role
    locked_membership.is_active = new_is_active
    locked_membership.save(update_fields=["role", "is_active", "updated_at"])

    if role_demoted or deactivated:
        revoke_user_tokens(locked_membership.user)

    return locked_membership


@transaction.atomic
def deactivate_member(*, actor: CustomUser, membership: Membership) -> Membership:
    """Deactivate a membership (soft removal) with last-OWNER protection."""
    return update_member(actor=actor, membership=membership, is_active=False)
