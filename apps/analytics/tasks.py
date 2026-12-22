"""Celery background tasks for stock report exports and daily low-stock digests."""

from __future__ import annotations

import csv
import io
import logging
import uuid
from decimal import Decimal

from celery import shared_task
from django.db.models import DecimalField, F, Sum, Value
from django.db.models.functions import Coalesce

from apps.analytics.models import ExportJob
from apps.catalog.models import Product
from apps.organizations.models import Organization
from apps.warehouses.models import StockBalance

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def generate_stock_export_task(self: object, export_job_id: str) -> str:
    """Generate a CSV stock balance report for an ExportJob."""
    job = ExportJob.objects.select_related("organization", "warehouse").get(
        pk=uuid.UUID(export_job_id)
    )
    job.status = ExportJob.Status.PROCESSING
    job.save(update_fields=["status", "updated_at"])

    try:
        qs = StockBalance.objects.for_org(job.organization).select_related(
            "warehouse",
            "product",
            "product__category",
        )
        if job.warehouse_id is not None:
            qs = qs.filter(warehouse_id=job.warehouse_id)

        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(
            ["Warehouse Code", "Warehouse Name", "SKU", "Product", "Unit", "Quantity", "Min Stock"]
        )
        for bal in qs.order_by("warehouse__code", "product__sku"):
            writer.writerow(
                [
                    bal.warehouse.code,
                    bal.warehouse.name,
                    bal.product.sku,
                    bal.product.name,
                    bal.product.unit,
                    str(bal.quantity),
                    str(bal.product.min_stock_level),
                ]
            )

        ext = "csv" if job.export_format == ExportJob.Format.CSV else "xlsx"
        job.file_name = f"stockflow_{job.organization.slug}_{job.id}.{ext}"
        job.file_content = buffer.getvalue()
        job.status = ExportJob.Status.COMPLETED
        job.save(update_fields=["file_name", "file_content", "status", "updated_at"])
        return job.status
    except Exception:
        logger.exception("ExportJob %s failed", export_job_id)
        job.status = ExportJob.Status.FAILED
        job.error_message = "Export generation failed."
        job.save(update_fields=["status", "error_message", "updated_at"])
        raise


@shared_task
def send_daily_low_stock_digest() -> int:
    """Scan active organizations for low-stock SKUs and log/dispatch daily digest."""
    alerts_count = 0
    qty_field = DecimalField(max_digits=14, decimal_places=3)

    for org in Organization.objects.filter(is_active=True):
        low_stock_count = (
            Product.objects.for_org(org)
            .filter(is_active=True)
            .annotate(
                total_stock=Coalesce(
                    Sum("balances__quantity"),
                    Value(Decimal("0.000")),
                    output_field=qty_field,
                )
            )
            .filter(total_stock__lte=F("min_stock_level"))
            .count()
        )
        if low_stock_count > 0:
            alerts_count += 1
            logger.info(
                "Low-stock digest for org=%s (%s): %d SKU(s) at or below min_stock_level.",
                org.slug,
                org.id,
                low_stock_count,
            )

    return alerts_count
