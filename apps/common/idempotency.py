"""Stripe-style Idempotency-Key helpers for safe mutation retries."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from apps.common.models import IdempotencyRecord
from apps.organizations.models import Organization


class IdempotencyMismatchError(Exception):
    """Raised when an Idempotency-Key is reused with a different request payload."""


def compute_request_hash(payload: dict[str, Any]) -> str:
    """Compute a deterministic SHA-256 hex digest of a request payload."""
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def get_idempotent_replay(
    *,
    organization: Organization,
    key: str,
    endpoint: str,
    request_hash: str,
) -> IdempotencyRecord | None:
    """Return cached IdempotencyRecord if exact match, or raise on payload mismatch."""
    record = (
        IdempotencyRecord.objects.for_org(organization).filter(key=key, endpoint=endpoint).first()
    )
    if record is None:
        return None
    if record.request_hash != request_hash:
        raise IdempotencyMismatchError("Idempotency-Key reused with different payload.")
    return record


def save_idempotency_record(
    *,
    organization: Organization,
    key: str,
    endpoint: str,
    request_hash: str,
    response_status: int,
    response_body: Any,
) -> IdempotencyRecord:
    """Persist an idempotency record inside the active DB transaction."""
    serializable_body = json.loads(json.dumps(response_body, default=str))
    return IdempotencyRecord.objects.create(
        organization=organization,
        key=key,
        endpoint=endpoint,
        request_hash=request_hash,
        response_status=response_status,
        response_body=serializable_body,
    )
