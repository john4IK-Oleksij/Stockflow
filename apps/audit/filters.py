"""Filters for AuditLog listing."""

from __future__ import annotations

import django_filters

from apps.audit.models import AuditLog


class AuditLogFilter(django_filters.FilterSet):
    date_from = django_filters.IsoDateTimeFilter(field_name="created_at", lookup_expr="gte")
    date_to = django_filters.IsoDateTimeFilter(field_name="created_at", lookup_expr="lte")

    class Meta:
        model = AuditLog
        fields = ("action", "entity_type", "actor", "date_from", "date_to")
