"""Common API views including readiness /healthz/ probe (PostgreSQL + Redis)."""

from __future__ import annotations

import logging
import os

import redis
from django.db import DatabaseError, connection
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

logger = logging.getLogger(__name__)


class HealthCheckView(APIView):
    """Public readiness probe verifying database and Redis connectivity."""

    authentication_classes = ()
    permission_classes = (AllowAny,)
    throttle_classes = ()

    @extend_schema(
        summary="Healthcheck readiness probe",
        responses={200: OpenApiTypes.OBJECT, 503: OpenApiTypes.OBJECT},
    )
    def get(self, request: Request) -> Response:
        db_ok = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except DatabaseError:
            logger.exception("Database healthcheck failed")
            db_ok = False

        redis_url = os.environ.get("REDIS_URL", "").strip()
        redis_status = "ok"
        redis_ok = True
        if redis_url:
            try:
                client = redis.Redis.from_url(redis_url, socket_connect_timeout=2)
                client.ping()
            except redis.RedisError:
                logger.exception("Redis healthcheck failed")
                redis_status = "unavailable"
                redis_ok = False
        else:
            redis_status = "skipped"

        if not db_ok or not redis_ok:
            return Response(
                {
                    "status": "error",
                    "database": "ok" if db_ok else "unavailable",
                    "redis": redis_status,
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        payload: dict[str, str] = {"status": "ok", "database": "ok"}
        if redis_url:
            payload["redis"] = "ok"
        return Response(payload, status=status.HTTP_200_OK)
