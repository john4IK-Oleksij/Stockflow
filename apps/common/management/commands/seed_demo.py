"""Idempotent demo dataset seeder for local development and testing."""

import os
from typing import Any

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import CustomUser
from apps.organizations.models import Membership, Organization


class Command(BaseCommand):
    help = "Seed two isolated demo organizations and demo users (idempotent)."

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        demo_password = os.environ.get("SEED_DEMO_PASSWORD", "DemoPass123!")

        wine_bar, _ = Organization.objects.get_or_create(
            slug="wine-bar-lviv",
            defaults={"name": "Wine Bar Lviv", "currency": "UAH"},
        )
        coffee_kyiv, _ = Organization.objects.get_or_create(
            slug="coffee-kyiv",
            defaults={"name": "Coffee Roastery Kyiv", "currency": "UAH"},
        )

        demo_users = [
            ("owner@winebar.demo", "Wine Bar Owner", wine_bar, Membership.Role.OWNER),
            ("manager@winebar.demo", "Wine Bar Manager", wine_bar, Membership.Role.MANAGER),
            ("owner@coffee.demo", "Coffee Roastery Owner", coffee_kyiv, Membership.Role.OWNER),
        ]

        for email, full_name, org, role in demo_users:
            user, created = CustomUser.objects.get_or_create(
                email=email,
                defaults={"full_name": full_name, "is_active": True},
            )
            if created:
                user.set_password(demo_password)
                user.save(update_fields=["password"])

            Membership.objects.get_or_create(
                user=user,
                organization=org,
                defaults={"role": role, "is_active": True},
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Seeded demo organizations (wine-bar-lviv, coffee-kyiv) and demo users."
            )
        )
