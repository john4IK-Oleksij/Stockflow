"""Organization and Membership models for multi-tenancy and RBAC."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.common.models import BaseModel


class Organization(BaseModel):
    """Tenant root entity representing an independent company."""

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120, unique=True)
    currency = models.CharField(max_length=3, default="UAH")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.slug})"


class Membership(BaseModel):
    """Links a CustomUser to an Organization with a specific RBAC role."""

    class Role(models.TextChoices):
        OWNER = "OWNER", "Owner"
        MANAGER = "MANAGER", "Manager"
        VIEWER = "VIEWER", "Viewer"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    role = models.CharField(
        max_length=16,
        choices=Role.choices,
        default=Role.VIEWER,
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "organization"],
                name="uniq_membership_user_org",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.user} -> {self.organization.slug} [{self.role}]"
