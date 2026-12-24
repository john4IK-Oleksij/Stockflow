"""PostgreSQL-friendly Analytics & KPI endpoints."""

from __future__ import annotations

import base64
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import DecimalField, ExpressionWrapper, F, Sum, Value
from django.db.models.functions import Coalesce
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import CustomUser
from apps.accounts.throttles import ExportUserRateThrottle
from apps.analytics.models import ExportJob
from apps.analytics.serializers import ExportJobCreateSerializer, ExportJobSerializer
from apps.analytics.tasks import generate_stock_export_task
from apps.catalog.models import Product
from apps.inventory.models import StockBatch, StockMovement
from apps.organizations.models import Organization
from apps.organizations.permissions import IsOrgViewer
from apps.warehouses.models import Warehouse

QTY_FIELD = DecimalField(max_digits=14, decimal_places=3)
MONEY_FIELD = DecimalField(max_digits=18, decimal_places=2)


class AnalyticsSummaryView(APIView):
    """High-level inventory KPIs for the active organization."""

    permission_classes = (IsOrgViewer,)

    @extend_schema(summary="Inventory summary KPIs", responses={200: dict})
    def get(self, request: Request) -> Response:
        org: Organization = request.organization  # type: ignore[attr-defined]

        # 1. Product counts + low-stock count in one annotated query
        products_qs = (
            Product.objects.for_org(org)
            .filter(is_active=True)
            .annotate(
                total_stock=Coalesce(
                    Sum("balances__quantity"), Value(Decimal("0.000")), output_field=QTY_FIELD
                )
            )
        )
        active_skus = products_qs.count()
        low_stock_skus = products_qs.filter(total_stock__lte=F("min_stock_level")).count()

        # 2. Total units & FIFO valuation in one aggregate query over open batches
        batch_agg = (
            StockBatch.objects.for_org(org)
            .filter(remaining_quantity__gt=Decimal("0"))
            .aggregate(
                total_units=Coalesce(
                    Sum("remaining_quantity"), Value(Decimal("0.000")), output_field=QTY_FIELD
                ),
                total_valuation=Coalesce(
                    Sum(
                        ExpressionWrapper(
                            F("remaining_quantity") * F("unit_cost"),
                            output_field=MONEY_FIELD,
                        )
                    ),
                    Value(Decimal("0.00")),
                    output_field=MONEY_FIELD,
                ),
            )
        )

        return Response(
            {
                "active_skus": active_skus,
                "low_stock_skus": low_stock_skus,
                "total_stock_units": str(
                    batch_agg["total_units"].quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
                ),
                "total_valuation": str(
                    batch_agg["total_valuation"].quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                ),
                "currency": org.currency,
            },
            status=status.HTTP_200_OK,
        )


class LowStockAnalyticsView(APIView):
    """Products whose total stock across warehouses is <= min_stock_level."""

    permission_classes = (IsOrgViewer,)

    @extend_schema(summary="Low-stock SKU alerts", responses={200: OpenApiTypes.OBJECT})
    def get(self, request: Request) -> Response:
        org: Organization = request.organization  # type: ignore[attr-defined]

        rows = (
            Product.objects.for_org(org)
            .filter(is_active=True)
            .annotate(
                total_stock=Coalesce(
                    Sum("balances__quantity"), Value(Decimal("0.000")), output_field=QTY_FIELD
                )
            )
            .filter(total_stock__lte=F("min_stock_level"))
            .annotate(
                deficit=ExpressionWrapper(
                    F("min_stock_level") - F("total_stock"),
                    output_field=QTY_FIELD,
                )
            )
            .order_by("-deficit", "name")
            .values("id", "sku", "name", "unit", "min_stock_level", "total_stock", "deficit")
        )

        data = [
            {
                "product_id": str(r["id"]),
                "sku": r["sku"],
                "name": r["name"],
                "unit": r["unit"],
                "min_stock_level": str(
                    Decimal(r["min_stock_level"]).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
                ),
                "total_stock": str(
                    Decimal(r["total_stock"]).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
                ),
                "deficit": str(
                    Decimal(r["deficit"]).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
                ),
            }
            for r in rows
        ]
        return Response(data, status=status.HTTP_200_OK)


class TopMovingAnalyticsView(APIView):
    """Top N products by OUT movement volume over the last ?days=30 days."""

    permission_classes = (IsOrgViewer,)

    @extend_schema(summary="Top-moving SKUs by OUT volume", responses={200: OpenApiTypes.OBJECT})
    def get(self, request: Request) -> Response:
        org: Organization = request.organization  # type: ignore[attr-defined]

        try:
            days = int(request.query_params.get("days", "30"))
            limit = int(request.query_params.get("limit", "10"))
        except ValueError:
            return Response(
                {"detail": "Query parameters 'days' and 'limit' must be integers."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not (1 <= days <= 365) or not (1 <= limit <= 50):
            return Response(
                {"detail": "'days' must be 1..365 and 'limit' must be 1..50."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        since = timezone.now() - timedelta(days=days)
        rows = (
            StockMovement.objects.for_org(org)
            .filter(movement_type=StockMovement.MovementType.OUT, created_at__gte=since)
            .values("product_id", "product__sku", "product__name", "product__unit")
            .annotate(total_out=Sum("quantity"))
            .order_by("-total_out")[:limit]
        )

        data = [
            {
                "product_id": str(r["product_id"]),
                "sku": r["product__sku"],
                "name": r["product__name"],
                "unit": r["product__unit"],
                "total_out": str(
                    Decimal(r["total_out"]).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
                ),
            }
            for r in rows
        ]
        return Response(data, status=status.HTTP_200_OK)


class ValuationByWarehouseView(APIView):
    """Inventory FIFO valuation grouped by warehouse."""

    permission_classes = (IsOrgViewer,)

    @extend_schema(summary="Inventory valuation by warehouse", responses={200: OpenApiTypes.OBJECT})
    def get(self, request: Request) -> Response:
        org: Organization = request.organization  # type: ignore[attr-defined]

        rows = (
            Warehouse.objects.for_org(org)
            .filter(is_active=True)
            .annotate(
                total_units=Coalesce(
                    Sum("batches__remaining_quantity"),
                    Value(Decimal("0.000")),
                    output_field=QTY_FIELD,
                ),
                total_valuation=Coalesce(
                    Sum(
                        ExpressionWrapper(
                            F("batches__remaining_quantity") * F("batches__unit_cost"),
                            output_field=MONEY_FIELD,
                        )
                    ),
                    Value(Decimal("0.00")),
                    output_field=MONEY_FIELD,
                ),
            )
            .order_by("-total_valuation", "name")
            .values("id", "code", "name", "total_units", "total_valuation")
        )

        data = [
            {
                "warehouse_id": str(r["id"]),
                "code": r["code"],
                "name": r["name"],
                "total_units": str(
                    Decimal(r["total_units"]).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
                ),
                "total_valuation": str(
                    Decimal(r["total_valuation"]).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                ),
                "currency": org.currency,
            }
            for r in rows
        ]
        return Response(data, status=status.HTTP_200_OK)


class ExportJobCreateView(APIView):
    """Create an async stock export job and dispatch it to Celery."""

    permission_classes = (IsOrgViewer,)
    throttle_classes = (ExportUserRateThrottle,)

    @extend_schema(
        request=ExportJobCreateSerializer,
        responses={202: ExportJobSerializer},
    )
    def post(self, request: Request) -> Response:
        org: Organization = request.organization  # type: ignore[attr-defined]
        user: CustomUser = request.user  # type: ignore[assignment]
        serializer = ExportJobCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)

        job = ExportJob.objects.create(
            organization=org,
            created_by=user,
            export_format=serializer.validated_data["format"],
            warehouse=serializer.validated_data.get("warehouse"),
            status=ExportJob.Status.PENDING,
        )
        generate_stock_export_task.delay(str(job.id))
        job.refresh_from_db()
        return Response(ExportJobSerializer(job).data, status=status.HTTP_202_ACCEPTED)


class ExportJobDetailView(APIView):
    """Poll status and retrieve generated report for an ExportJob."""

    permission_classes = (IsOrgViewer,)

    @extend_schema(responses={200: ExportJobSerializer})
    def get(self, request: Request, job_id: str) -> Response:
        org: Organization = request.organization  # type: ignore[attr-defined]
        job = get_object_or_404(ExportJob.objects.for_org(org), pk=job_id)
        return Response(ExportJobSerializer(job).data, status=status.HTTP_200_OK)


class ExportJobDownloadView(APIView):
    """Download a completed export without embedding its contents in status JSON."""

    permission_classes = (IsOrgViewer,)

    @extend_schema(responses={200: OpenApiTypes.BINARY})
    def get(self, request: Request, job_id: str) -> HttpResponse | Response:
        org: Organization = request.organization  # type: ignore[attr-defined]
        job = get_object_or_404(ExportJob.objects.for_org(org), pk=job_id)
        if job.status != ExportJob.Status.COMPLETED:
            return Response(
                {"detail": "Export is not ready for download."},
                status=status.HTTP_409_CONFLICT,
            )

        if job.export_format == ExportJob.Format.XLSX:
            try:
                content = base64.b64decode(job.file_content, validate=True)
            except ValueError:
                content = b""
            if content.startswith(b"PK"):
                content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            else:
                # Older releases stored CSV text while labeling it as XLSX.
                content = job.file_content.encode("utf-8-sig")
                job.file_name = f"{job.file_name.rsplit('.', 1)[0]}.csv"
                content_type = "text/csv; charset=utf-8"
        else:
            content = job.file_content.encode("utf-8-sig")
            content_type = "text/csv; charset=utf-8"

        response = HttpResponse(content, content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="{job.file_name}"'
        return response
