"""Authoritative AuditService for recording immutable audit events."""

from __future__ import annotations

import json
import uuid
from typing import Any

from apps.accounts.models import CustomUser
from apps.audit.models import AuditLog
from apps.organizations.models import Organization


def _to_json_safe(data: dict[str, Any] | None) -> dict[str, Any] | None:
    if data is None:
        return None
    return json.loads(json.dumps(data, default=str))


class AuditService:
    """Writes immutable AuditLog records inside the caller's transaction."""

    @staticmethod
    def log_event(
        *,
        organization: Organization,
        actor: CustomUser | None,
        action: str,
        entity_type: str,
        entity_id: uuid.UUID,
        before_state: dict[str, Any] | None = None,
        after_state: dict[str, Any] | None = None,
        ip_address: str | None = None,
    ) -> AuditLog:
        return AuditLog.objects.create(
            organization=organization,
            actor=actor,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            before_state=_to_json_safe(before_state),
            after_state=_to_json_safe(after_state),
            ip_address=ip_address,
        )
