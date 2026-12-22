"""Authoritative business logic for user registration and token lifecycle."""

from __future__ import annotations

from django.db import transaction
from django.db.models import F
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import CustomUser


@transaction.atomic
def register_user(*, email: str, password: str, full_name: str = "") -> CustomUser:
    """Create a new active non-staff user."""
    return CustomUser.objects.create_user(
        email=email,
        password=password,
        full_name=full_name.strip(),
    )


@transaction.atomic
def revoke_user_tokens(user: CustomUser) -> None:
    """Immediately invalidate all active access & refresh tokens for a user.

    Increments token_version (invalidating existing access & refresh tokens)
    and blacklists all outstanding SimpleJWT refresh tokens.
    """
    CustomUser.objects.filter(pk=user.pk).update(token_version=F("token_version") + 1)
    user.refresh_from_db(fields=["token_version"])

    outstanding_tokens = OutstandingToken.objects.filter(user=user)
    for token in outstanding_tokens:
        BlacklistedToken.objects.get_or_create(token=token)


@transaction.atomic
def change_user_password(*, user: CustomUser, new_password: str) -> None:
    """Update user password and revoke all existing tokens."""
    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])
    revoke_user_tokens(user)


def logout_refresh_token(*, refresh_token_str: str) -> None:
    """Blacklist a single refresh token."""
    try:
        token = RefreshToken(refresh_token_str)
        token.blacklist()
    except TokenError as exc:
        raise ValueError("Invalid or already blacklisted refresh token.") from exc
