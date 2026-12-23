"""URL routing for /api/v1/organizations/ endpoints."""

from django.urls import path

from apps.organizations.views import (
    CurrentOrganizationView,
    OrganizationInviteAcceptView,
    OrganizationInviteCreateView,
    OrganizationListCreateView,
    OrganizationMemberDetailView,
    OrganizationMemberListCreateView,
)

urlpatterns = [
    path("", OrganizationListCreateView.as_view(), name="organization-list-create"),
    path("current/", CurrentOrganizationView.as_view(), name="organization-current"),
    path(
        "members/",
        OrganizationMemberListCreateView.as_view(),
        name="organization-members",
    ),
    path(
        "members/<uuid:member_id>/",
        OrganizationMemberDetailView.as_view(),
        name="organization-member-detail",
    ),
    path(
        "invites/",
        OrganizationInviteCreateView.as_view(),
        name="organization-invite-create",
    ),
    path(
        "invites/accept/",
        OrganizationInviteAcceptView.as_view(),
        name="organization-invite-accept",
    ),
]
