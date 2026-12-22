"""ExportJob model for asynchronous CSV/Excel stock report generation."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.common.models import TenantModel
from apps.warehouses.models import Warehouse


class ExportJob(TenantModel):
    """Tracks asynchronous stock report export jobs dispatched to Celery."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSING = "PROCESSING", "Processing"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    class Format(models.TextChoices):
        CSV = "csv", "CSV"
        XLSX = "xlsx", "Excel (CSV-compatible)"

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="export_jobs",
    )
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="export_jobs",
    )
    export_format = models.CharField(
        max_length=8,
        choices=Format.choices,
        default=Format.CSV,
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
    )
    file_name = models.CharField(max_length=128, blank=True)
    file_content = models.TextField(blank=True)
    error_message = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"ExportJob({self.id}) [{self.status}]"
