"""Authentication API views for StockFlow."""

from __future__ import annotations

from django.db.models import Prefetch
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.accounts.models import CustomUser
from apps.accounts.serializers import (
    ChangePasswordSerializer,
    LogoutSerializer,
    MeSerializer,
    RegisterSerializer,
)
from apps.accounts.services import change_user_password, logout_refresh_token
from apps.accounts.throttles import AuthAnonRateThrottle
from apps.organizations.models import Membership


class RegisterView(APIView):
    """Register a new user account."""

    permission_classes = (AllowAny,)
    authentication_classes = ()
    throttle_classes = (AuthAnonRateThrottle,)

    @extend_schema(request=RegisterSerializer, responses={201: RegisterSerializer})
    def post(self, request: Request) -> Response:
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(RegisterSerializer(user).data, status=status.HTTP_201_CREATED)


class ThrottledTokenObtainPairView(TokenObtainPairView):
    """Obtain JWT access + refresh token pair with rate limiting."""

    throttle_classes = (AuthAnonRateThrottle,)


class ThrottledTokenRefreshView(TokenRefreshView):
    """Refresh JWT access token with rotation and rate limiting."""

    throttle_classes = (AuthAnonRateThrottle,)


class LogoutView(APIView):
    """Blacklist the provided refresh token."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(request=LogoutSerializer, responses={204: None})
    def post(self, request: Request) -> Response:
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            logout_refresh_token(refresh_token_str=serializer.validated_data["refresh"])
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChangePasswordView(APIView):
    """Change authenticated user's password and revoke all active tokens."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(request=ChangePasswordSerializer, responses={204: None})
    def post(self, request: Request) -> Response:
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        user: CustomUser = request.user  # type: ignore[assignment]
        change_user_password(
            user=user,
            new_password=serializer.validated_data["new_password"],
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    """Return current user profile and active organization memberships."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(responses={200: MeSerializer})
    def get(self, request: Request) -> Response:
        user = CustomUser.objects.prefetch_related(
            Prefetch(
                "memberships",
                queryset=Membership.objects.select_related("organization").filter(
                    is_active=True,
                    organization__is_active=True,
                ),
            )
        ).get(pk=request.user.pk)
        return Response(MeSerializer(user).data, status=status.HTTP_200_OK)
