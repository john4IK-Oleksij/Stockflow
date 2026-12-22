"""Idempotent demo dataset seeder for local development and testing."""

import os
from decimal import Decimal
from typing import Any

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import CustomUser
from apps.catalog.models import Category, Product
from apps.organizations.models import Membership, Organization
from apps.warehouses.models import Warehouse


class Command(BaseCommand):
    help = "Seed two isolated demo organizations, users, warehouses, and catalog (idempotent)."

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

        # Wine Bar Lviv warehouses & catalog
        Warehouse.objects.get_or_create(
            organization=wine_bar, code="CELLAR", defaults={"name": "Cellar"}
        )
        Warehouse.objects.get_or_create(
            organization=wine_bar, code="BAR-01", defaults={"name": "Bar"}
        )
        wine_cat, _ = Category.objects.get_or_create(organization=wine_bar, name="Wine")
        snacks_cat, _ = Category.objects.get_or_create(organization=wine_bar, name="Snacks")
        for sku, name, cat, min_lvl, cost in [
            ("WINE-001", "Cabernet Sauvignon Reserve", wine_cat, "6.000", "420.00"),
            ("WINE-002", "Pinot Grigio Friuli", wine_cat, "6.000", "380.00"),
            ("SNK-001", "Aged Gouda Cheese Plate", snacks_cat, "4.000", "160.00"),
        ]:
            Product.objects.get_or_create(
                organization=wine_bar,
                sku=sku,
                defaults={
                    "name": name,
                    "category": cat,
                    "unit": Product.Unit.PCS,
                    "min_stock_level": Decimal(min_lvl),
                    "default_cost_price": Decimal(cost),
                },
            )

        # Coffee Roastery Kyiv warehouses & catalog
        Warehouse.objects.get_or_create(
            organization=coffee_kyiv, code="WH-MAIN", defaults={"name": "Main Warehouse"}
        )
        Warehouse.objects.get_or_create(
            organization=coffee_kyiv, code="POINT-01", defaults={"name": "Coffee Point"}
        )
        beans_cat, _ = Category.objects.get_or_create(organization=coffee_kyiv, name="Beans")
        milk_cat, _ = Category.objects.get_or_create(organization=coffee_kyiv, name="Milk")
        for sku, name, cat, unit, min_lvl, cost in [
            ("BEAN-001", "Ethiopia Yirgacheffe", beans_cat, Product.Unit.KG, "5.000", "750.00"),
            ("MILK-001", "Barista Oat Milk", milk_cat, Product.Unit.L, "12.000", "95.00"),
        ]:
            Product.objects.get_or_create(
                organization=coffee_kyiv,
                sku=sku,
                defaults={
                    "name": name,
                    "category": cat,
                    "unit": unit,
                    "min_stock_level": Decimal(min_lvl),
                    "default_cost_price": Decimal(cost),
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Seeded demo organizations (wine-bar-lviv, coffee-kyiv), "
                "users, warehouses, and catalog."
            )
        )
