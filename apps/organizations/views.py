"""API views for Organization and Membership management."""

from __future__ import annotations

import secrets
import uuid
from datetime import timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import CustomUser
from apps.accounts.services import register_user
from apps.accounts.throttles import AuthAnonRateThrottle, WriteUserRateThrottle
from apps.audit.services import AuditService
from apps.organizations.email_service import send_invite_email_via_brevo
from apps.organizations.models import Membership, Organization, OrganizationInvite
from apps.organizations.permissions import IsOrgOwner, IsOrgOwnerOrReadOnly
from apps.organizations.serializers import (
    InviteAcceptSerializer,
    InviteCreateSerializer,
    MembershipCreateSerializer,
    MembershipSerializer,
    MembershipUpdateSerializer,
    OrganizationSerializer,
    OrganizationUpdateSerializer,
)
from apps.organizations.services import (
    LastOwnerError,
    MembershipConflictError,
    SelfRoleElevationError,
    add_member,
    create_organization,
    deactivate_member,
    update_member,
)


class OrganizationListCreateView(APIView):
    """List user's active organizations or create a new organization."""

    permission_classes = (IsAuthenticated,)
    throttle_classes = (WriteUserRateThrottle,)

    @extend_schema(responses={200: OrganizationSerializer(many=True)})
    def get(self, request: Request) -> Response:
        organizations = Organization.objects.filter(
            memberships__user=request.user,
            memberships__is_active=True,
            is_active=True,
        ).distinct()
        return Response(
            OrganizationSerializer(organizations, many=True).data,
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        request=OrganizationSerializer,
        responses={201: OrganizationSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = OrganizationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        creator: CustomUser = request.user  # type: ignore[assignment]
        organization = create_organization(
            creator=creator,
            name=serializer.validated_data["name"],
            slug=serializer.validated_data["slug"],
            currency=serializer.validated_data.get("currency", "UAH"),
        )
        return Response(
            OrganizationSerializer(organization).data,
            status=status.HTTP_201_CREATED,
        )


class CurrentOrganizationView(APIView):
    """View or update the active organization specified by X-Organization-ID."""

    permission_classes = (IsOrgOwnerOrReadOnly,)
    throttle_classes = (WriteUserRateThrottle,)

    @extend_schema(responses={200: OrganizationSerializer})
    def get(self, request: Request) -> Response:
        org: Organization = request.organization  # type: ignore[attr-defined]
        return Response(OrganizationSerializer(org).data, status=status.HTTP_200_OK)

    @extend_schema(
        request=OrganizationUpdateSerializer,
        responses={200: OrganizationUpdateSerializer},
    )
    def patch(self, request: Request) -> Response:
        org: Organization = request.organization  # type: ignore[attr-defined]
        serializer = OrganizationUpdateSerializer(org, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)


class OrganizationMemberListCreateView(APIView):
    """List organization members or add an existing user to the organization."""

    permission_classes = (IsOrgOwnerOrReadOnly,)
    throttle_classes = (WriteUserRateThrottle,)

    @extend_schema(responses={200: MembershipSerializer(many=True)})
    def get(self, request: Request) -> Response:
        org: Organization = request.organization  # type: ignore[attr-defined]
        include_inactive = request.query_params.get("include_inactive") == "true"
        qs = Membership.objects.select_related("user").filter(organization=org)
        if not include_inactive:
            qs = qs.filter(is_active=True)
        memberships = qs.order_by("created_at")
        return Response(
            MembershipSerializer(memberships, many=True).data,
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        request=MembershipCreateSerializer,
        responses={201: MembershipSerializer},
    )
    def post(self, request: Request) -> Response:
        org: Organization = request.organization  # type: ignore[attr-defined]
        serializer = MembershipCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"].strip().lower()
        target_user = CustomUser.objects.filter(email__iexact=email).first()
        if target_user is None:
            password = serializer.validated_data.get("password", "")
            if not password:
                return Response(
                    {"detail": "Password is required when creating a new employee account."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            target_user = register_user(
                email=email,
                password=password,
                full_name=serializer.validated_data.get("full_name", ""),
            )
        elif not target_user.is_active:
            return Response(
                {"detail": "User account is deactivated."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            membership = add_member(
                organization=org,
                user=target_user,
                role=serializer.validated_data["role"],
                actor=request.user,
            )
        except MembershipConflictError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

        return Response(
            MembershipSerializer(membership).data,
            status=status.HTTP_201_CREATED,
        )


class OrganizationMemberDetailView(APIView):
    """Update a member's role/status or deactivate a member (OWNER only)."""

    permission_classes = (IsOrgOwner,)
    throttle_classes = (WriteUserRateThrottle,)

    @extend_schema(
        request=MembershipUpdateSerializer,
        responses={200: MembershipSerializer},
    )
    def patch(self, request: Request, member_id: uuid.UUID) -> Response:
        org: Organization = request.organization  # type: ignore[attr-defined]
        membership = get_object_or_404(
            Membership.objects.select_related("user", "organization"),
            pk=member_id,
            organization=org,
        )
        serializer = MembershipUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        actor: CustomUser = request.user  # type: ignore[assignment]
        try:
            updated = update_member(
                actor=actor,
                membership=membership,
                role=serializer.validated_data.get("role"),
                is_active=serializer.validated_data.get("is_active"),
            )
        except LastOwnerError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        except SelfRoleElevationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)

        return Response(MembershipSerializer(updated).data, status=status.HTTP_200_OK)

    @extend_schema(responses={204: None})
    def delete(self, request: Request, member_id: uuid.UUID) -> Response:
        org: Organization = request.organization  # type: ignore[attr-defined]
        membership = get_object_or_404(
            Membership.objects.select_related("user", "organization"),
            pk=member_id,
            organization=org,
        )
        actor: CustomUser = request.user  # type: ignore[assignment]
        try:
            deactivate_member(actor=actor, membership=membership)
        except LastOwnerError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

        return Response(status=status.HTTP_204_NO_CONTENT)


class OrganizationInviteCreateView(APIView):
    """Create a 15-minute one-time invite and send bilingual HTML + PDF email via Brevo."""

    permission_classes = (IsOrgOwner,)
    throttle_classes = (WriteUserRateThrottle,)

    @extend_schema(request=InviteCreateSerializer, responses={201: OpenApiTypes.OBJECT})
    def post(self, request: Request) -> Response:
        org: Organization = request.organization  # type: ignore[attr-defined]
        actor: CustomUser = request.user  # type: ignore[assignment]
        serializer = InviteCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"].strip().lower()
        full_name = serializer.validated_data.get("full_name", "").strip()
        role = serializer.validated_data["role"]

        token = secrets.token_urlsafe(32)
        expires_at = timezone.now() + timedelta(minutes=15)
        invite = OrganizationInvite.objects.create(
            organization=org,
            invited_by=actor,
            email=email,
            full_name=full_name,
            role=role,
            token=token,
            expires_at=expires_at,
        )
        AuditService.log_event(
            organization=org,
            actor=actor,
            action="MEMBER_INVITED",
            entity_type="OrganizationInvite",
            entity_id=invite.id,
            after_state={"email": email, "role": role, "expires_at": expires_at.isoformat()},
        )

        base_url = request.build_absolute_uri("/").rstrip("/")
        invite_url = f"{base_url}/?invite={token}"
        email_sent = send_invite_email_via_brevo(
            to_email=email,
            full_name=full_name,
            organization_name=org.name,
            organization_slug=org.slug,
            role=role,
            invite_url=invite_url,
        )

        return Response(
            {
                "id": str(invite.id),
                "email": invite.email,
                "role": invite.role,
                "expires_at": invite.expires_at.isoformat(),
                "invite_url": invite_url,
                "email_sent": email_sent,
            },
            status=status.HTTP_201_CREATED,
        )


class OrganizationInviteAcceptView(APIView):
    """Accept a 15-minute invite, set password, join organization, and return JWT pair."""

    permission_classes = (AllowAny,)
    throttle_classes = (AuthAnonRateThrottle,)

    @extend_schema(request=InviteAcceptSerializer, responses={200: OpenApiTypes.OBJECT})
    @transaction.atomic
    def post(self, request: Request) -> Response:
        serializer = InviteAcceptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        token = serializer.validated_data["token"]
        password = serializer.validated_data["password"]
        full_name = serializer.validated_data.get("full_name", "").strip()

        invite = (
            OrganizationInvite.objects.select_for_update()
            .select_related("organization")
            .filter(token=token, used_at__isnull=True)
            .first()
        )
        if invite is None or invite.expires_at < timezone.now():
            return Response(
                {"detail": "Invite link is invalid or has expired (15 min limit)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = CustomUser.objects.filter(email__iexact=invite.email).first()
        if user is None:
            user = register_user(
                email=invite.email,
                password=password,
                full_name=full_name or invite.full_name,
            )
        else:
            if not user.is_active:
                return Response(
                    {"detail": "This account is deactivated. Contact your administrator."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            if not request.user.is_authenticated:
                return Response(
                    {"detail": "Sign in to this account before accepting the organization invite."},
                    status=status.HTTP_401_UNAUTHORIZED,
                )
            if request.user.pk != user.pk:
                return Response(
                    {"detail": "Sign in with the account that matches the invited email."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        try:
            add_member(
                organization=invite.organization,
                user=user,
                role=invite.role,
                actor=user,
            )
        except MembershipConflictError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

        invite.used_at = timezone.now()
        invite.save(update_fields=["used_at", "updated_at"])

        refresh = RefreshToken.for_user(user)
        refresh["token_version"] = user.token_version
        access = refresh.access_token
        access["token_version"] = user.token_version

        return Response(
            {
                "access": str(access),
                "refresh": str(refresh),
                "organization_id": str(invite.organization_id),
            },
            status=status.HTTP_200_OK,
        )
