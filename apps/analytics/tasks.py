"""Celery background tasks for stock report exports and daily low-stock digests."""

from __future__ import annotations

import base64
import csv
import io
import logging
import uuid
from decimal import Decimal
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

from celery import shared_task
from django.db.models import DecimalField, F, Sum, Value
from django.db.models.functions import Coalesce

from apps.analytics.models import ExportJob
from apps.catalog.models import Product
from apps.organizations.models import Organization
from apps.warehouses.models import StockBalance

logger = logging.getLogger(__name__)


def _spreadsheet_safe(value: str) -> str:
    """Prevent spreadsheet applications from evaluating untrusted CSV text as a formula."""
    if value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
        return f"'{value}"
    return value


def _xlsx_bytes(rows: list[list[str]]) -> bytes:
    """Build a minimal valid XLSX workbook using only Python's standard library."""

    def column_name(index: int) -> str:
        name = ""
        while index:
            index, remainder = divmod(index - 1, 26)
            name = chr(65 + remainder) + name
        return name

    row_xml: list[str] = []
    for row_index, row in enumerate(rows, start=1):
        cells = []
        for column_index, value in enumerate(row, start=1):
            reference = f"{column_name(column_index)}{row_index}"
            if row_index > 1 and column_index in (6, 7):
                cells.append(f'<c r="{reference}"><v>{escape(value)}</v></c>')
            else:
                cells.append(
                    f'<c r="{reference}" t="inlineStr"><is><t xml:space="preserve">'
                    f"{escape(value)}</t></is></c>"
                )
        row_xml.append(f'<row r="{row_index}">{"".join(cells)}</row>')

    worksheet = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<sheetData>{''.join(row_xml)}</sheetData></worksheet>"
    )
    files = {
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" '
            'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            "</Types>"
        ),
        "_rels/.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
            'officeDocument" '
            'Target="xl/workbook.xml"/>'
            "</Relationships>"
        ),
        "xl/workbook.xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Stock report" sheetId="1" r:id="rId1"/></sheets></workbook>'
        ),
        "xl/_rels/workbook.xml.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            'Target="worksheets/sheet1.xml"/>'
            "</Relationships>"
        ),
        "xl/worksheets/sheet1.xml": worksheet,
    }
    output = io.BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as workbook:
        for name, content in files.items():
            workbook.writestr(name, content)
    return output.getvalue()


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

        rows = [
            ["Warehouse Code", "Warehouse Name", "SKU", "Product", "Unit", "Quantity", "Min Stock"]
        ]
        for bal in qs.order_by("warehouse__code", "product__sku"):
            rows.append(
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

        if job.export_format == ExportJob.Format.CSV:
            buffer = io.StringIO()
            writer = csv.writer(buffer)
            for row in rows:
                writer.writerow(
                    [
                        _spreadsheet_safe(value) if index < 5 else value
                        for index, value in enumerate(row)
                    ]
                )
            content = buffer.getvalue()
            ext = "csv"
        else:
            content = base64.b64encode(_xlsx_bytes(rows)).decode("ascii")
            ext = "xlsx"
        job.file_name = f"stockflow_{job.organization.slug}_{job.id}.{ext}"
        job.file_content = content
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
