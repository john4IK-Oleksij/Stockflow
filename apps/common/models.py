"""Common abstract base models and tenant-aware ORM managers."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Self, TypeVar

from django.db import models

if TYPE_CHECKING:
    from apps.organizations.models import Organization

T = TypeVar("T", bound="TenantModel")


class BaseModel(models.Model):
    """Abstract base model with UUID primary key and audit timestamps."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class TenantQuerySet(models.QuerySet[T]):
    """QuerySet enforcing explicit organization scoping."""

    def for_org(self, organization: Organization | uuid.UUID) -> Self:
        return self.filter(organization=organization)


class TenantManager(models.Manager[T]):
    """Manager returning TenantQuerySet with .for_org() helper."""

    def get_queryset(self) -> TenantQuerySet[T]:
        return TenantQuerySet(self.model, using=self._db)

    def for_org(self, organization: Organization | uuid.UUID) -> TenantQuerySet[T]:
        return self.get_queryset().for_org(organization)


class TenantModel(BaseModel):
    """Abstract base model for all organization-scoped entities."""

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="%(class)ss",
    )

    objects: TenantManager[Self] = TenantManager()  # type: ignore[assignment]

    class Meta:
        abstract = True
