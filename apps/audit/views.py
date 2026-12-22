"""Read-only AuditLog API view (OWNER and MANAGER only)."""

from __future__ import annotations

from django.db.models import QuerySet
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics

from apps.audit.filters import AuditLogFilter
from apps.audit.models import AuditLog
from apps.audit.serializers import AuditLogSerializer
from apps.common.pagination import StandardResultsSetPagination
from apps.organizations.permissions import IsOrgManager


class AuditLogListView(generics.ListAPIView[AuditLog]):
    """List immutable audit logs for the current organization (OWNER/MANAGER only)."""

    queryset = AuditLog.objects.none()
    serializer_class = AuditLogSerializer
    permission_classes = (IsOrgManager,)
    pagination_class = StandardResultsSetPagination
    filter_backends = (DjangoFilterBackend,)
    filterset_class = AuditLogFilter

    def get_queryset(self) -> QuerySet[AuditLog]:
        return AuditLog.objects.for_org(self.request.organization).select_related("actor")  # type: ignore[attr-defined]
