"""Immutable StockMovement API ViewSet with Stripe-style Idempotency-Key support."""

from __future__ import annotations

import json
from typing import Any

from django.db import IntegrityError, transaction
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.request import Request
from rest_framework.response import Response

from apps.accounts.models import CustomUser
from apps.accounts.throttles import WriteUserRateThrottle
from apps.common.idempotency import (
    IdempotencyMismatchError,
    compute_request_hash,
    get_idempotent_replay,
)
from apps.common.models import IdempotencyRecord
from apps.common.pagination import StandardResultsSetPagination
from apps.inventory.filters import StockMovementFilter
from apps.inventory.models import StockMovement
from apps.inventory.serializers import StockMovementCreateSerializer, StockMovementSerializer
from apps.inventory.services import (
    InsufficientStockError,
    InvalidMovementError,
    InventoryInvariantError,
    InventoryService,
)
from apps.organizations.models import Organization
from apps.organizations.permissions import IsOrgManagerOrReadOnly


class StockMovementViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet[StockMovement],
):
    """Immutable inventory ledger endpoint (GET list/detail, POST create; no PUT/PATCH/DELETE)."""

    queryset = StockMovement.objects.none()
    serializer_class = StockMovementSerializer
    permission_classes = (IsOrgManagerOrReadOnly,)
    throttle_classes = (WriteUserRateThrottle,)
    pagination_class = StandardResultsSetPagination
    filter_backends = (DjangoFilterBackend,)
    filterset_class = StockMovementFilter

    def get_queryset(self) -> Any:
        return StockMovement.objects.for_org(self.request.organization).select_related(  # type: ignore[attr-defined]
            "product", "source_warehouse", "target_warehouse", "performed_by"
        )

    @extend_schema(
        request=StockMovementCreateSerializer,
        responses={201: StockMovementSerializer},
    )
    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        org: Organization = request.organization  # type: ignore[attr-defined]
        user: CustomUser = request.user  # type: ignore[assignment]
        idempotency_key = request.headers.get("Idempotency-Key", "").strip()
        if len(idempotency_key) > 128:
            return Response(
                {"detail": "Idempotency-Key must be 128 characters or fewer."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        endpoint = request.path
        request_hash = compute_request_hash(dict(request.data)) if idempotency_key else ""
        serializer = StockMovementCreateSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        m_type = data["movement_type"]

        try:
            with transaction.atomic():
                record = None
                if idempotency_key:
                    cached = get_idempotent_replay(
                        organization=org,
                        key=idempotency_key,
                        endpoint=endpoint,
                        request_hash=request_hash,
                    )
                    if cached is not None:
                        response = Response(cached.response_body, status=cached.response_status)
                        response["Idempotent-Replayed"] = "true"
                        return response
                    record = IdempotencyRecord.objects.create(
                        organization=org,
                        key=idempotency_key,
                        endpoint=endpoint,
                        request_hash=request_hash,
                        response_status=0,
                        response_body={},
                    )

                if m_type == StockMovement.MovementType.IN:
                    movement = InventoryService.receive_stock(
                        org=org,
                        product=data["product"],
                        target_warehouse=data["target_warehouse"],
                        quantity=data["quantity"],
                        unit_cost=data["unit_cost"],
                        user=user,
                        note=data.get("note", ""),
                    )
                elif m_type == StockMovement.MovementType.OUT:
                    movement = InventoryService.write_off_stock(
                        org=org,
                        product=data["product"],
                        source_warehouse=data["source_warehouse"],
                        quantity=data["quantity"],
                        user=user,
                        note=data.get("note", ""),
                    )
                elif m_type == StockMovement.MovementType.TRANSFER:
                    movement = InventoryService.transfer_stock(
                        org=org,
                        product=data["product"],
                        source_warehouse=data["source_warehouse"],
                        target_warehouse=data["target_warehouse"],
                        quantity=data["quantity"],
                        user=user,
                        note=data.get("note", ""),
                    )
                else:
                    movement = InventoryService.adjust_stock(
                        org=org,
                        product=data["product"],
                        warehouse=data["warehouse"],
                        new_quantity=data["new_quantity"],
                        user=user,
                        note=data.get("note", ""),
                    )

                response_data = StockMovementSerializer(movement).data
                if record is not None:
                    record.response_status = status.HTTP_201_CREATED
                    record.response_body = json.loads(json.dumps(response_data, default=str))
                    record.save(update_fields=["response_status", "response_body", "updated_at"])
        except InsufficientStockError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        except InventoryInvariantError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        except InvalidMovementError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except IdempotencyMismatchError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )
        except IntegrityError:
            if not idempotency_key:
                raise
            try:
                cached = get_idempotent_replay(
                    organization=org,
                    key=idempotency_key,
                    endpoint=endpoint,
                    request_hash=request_hash,
                )
            except IdempotencyMismatchError as exc:
                return Response(
                    {"detail": str(exc)},
                    status=status.HTTP_422_UNPROCESSABLE_ENTITY,
                )
            if cached is None:
                raise
            response = Response(cached.response_body, status=cached.response_status)
            response["Idempotent-Replayed"] = "true"
            return response

        return Response(response_data, status=status.HTTP_201_CREATED)
