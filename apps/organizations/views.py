"""API views for Organization and Membership management."""

from __future__ import annotations

import uuid

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import CustomUser
from apps.accounts.services import register_user
from apps.organizations.models import Membership, Organization
from apps.organizations.permissions import IsOrgOwner, IsOrgOwnerOrReadOnly
from apps.organizations.serializers import (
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
