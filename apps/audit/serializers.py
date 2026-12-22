"""Read-only serializers, filters, views, and URLs for AuditLog."""

from __future__ import annotations

from rest_framework import serializers

from apps.audit.models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer[AuditLog]):
    """Read-only serializer for AuditLog entries."""

    actor_email = serializers.EmailField(source="actor.email", read_only=True, default=None)

    class Meta:
        model = AuditLog
        fields = (
            "id",
            "actor",
            "actor_email",
            "action",
            "entity_type",
            "entity_id",
            "before_state",
            "after_state",
            "ip_address",
            "created_at",
        )
        read_only_fields = fields
