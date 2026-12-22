"""Serializers for async ExportJob creation and status polling."""

from __future__ import annotations

from rest_framework import serializers

from apps.analytics.models import ExportJob
from apps.organizations.models import Organization
from apps.warehouses.models import Warehouse


class ExportJobCreateSerializer(serializers.Serializer[dict[str, object]]):
    format = serializers.ChoiceField(
        choices=ExportJob.Format.choices,
        default=ExportJob.Format.CSV,
    )
    warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all(),
        required=False,
        allow_null=True,
    )

    def validate_warehouse(self, value: Warehouse | None) -> Warehouse | None:
        if value is None:
            return None
        org: Organization = self.context["request"].organization
        if value.organization_id != org.id:
            raise serializers.ValidationError(
                "Selected warehouse does not belong to your organization."
            )
        return value


class ExportJobSerializer(serializers.ModelSerializer[ExportJob]):
    class Meta:
        model = ExportJob
        fields = (
            "id",
            "export_format",
            "warehouse",
            "status",
            "file_name",
            "file_content",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields
