import os

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User
from shuttle.models import Shuttle
from warehouse.models import Pallet, WarehouseLocation


DEMO_ACCOUNT_ENV = (
    ("ADMIN", "EVAL_ADMIN_USERNAME", "EVAL_ADMIN_PASSWORD"),
    ("AUDITOR", "EVAL_AUDITOR_USERNAME", "EVAL_AUDITOR_PASSWORD"),
    ("TECHNICIAN", "EVAL_TECHNICIAN_USERNAME", "EVAL_TECHNICIAN_PASSWORD"),
)

DEMO_PALLETS = (
    ("DEMO-PALLET-001", "DEMO-BARCODE-001", "Demo Widget", 12),
    ("DEMO-PALLET-002", "DEMO-BARCODE-002", "Demo Cable", 24),
    ("DEMO-PALLET-003", "DEMO-BARCODE-003", "Demo Component", 8),
)


class Command(BaseCommand):
    help = "Idempotently seed demo accounts and warehouse data"

    def _account_specs(self):
        specs = []
        seen_usernames = set()

        for role, username_env, password_env in DEMO_ACCOUNT_ENV:
            username = os.environ.get(username_env, "").strip()
            password = os.environ.get(password_env, "")
            if not username or len(username) > 150 or any(
                character.isspace() for character in username
            ):
                raise CommandError(
                    f"{username_env} must be a non-empty username without whitespace."
                )
            if not 12 <= len(password) <= 128 or any(
                character.isspace() for character in password
            ):
                raise CommandError(
                    f"{password_env} must be 12-128 characters with no whitespace."
                )
            if username in seen_usernames:
                raise CommandError(
                    "Each demo role must have a different username."
                )
            seen_usernames.add(username)

            existing_user = User.objects.filter(username=username).first()
            if existing_user and not existing_user.is_demo:
                raise CommandError(
                    f"{username_env} matches an existing non-demo account."
                )
            if existing_user and existing_user.role != role:
                raise CommandError(
                    f"{username_env} belongs to a demo account with a different role."
                )

            managed_user = User.objects.filter(
                is_demo=True,
                role=role,
            ).order_by("pk").first()
            if (
                managed_user
                and existing_user
                and managed_user.pk != existing_user.pk
            ):
                raise CommandError(
                    f"{username_env} is already assigned to another demo account."
                )

            specs.append((role, username, password, managed_user))

        return specs

    def _seed_demo_pallets(self):
        created_count = 0
        for pallet_number, barcode, product_name, quantity in DEMO_PALLETS:
            existing_pallet = Pallet.objects.filter(
                pallet_number=pallet_number
            ).first()
            barcode_pallet = Pallet.objects.filter(barcode=barcode).first()

            if existing_pallet or barcode_pallet:
                if (
                    existing_pallet
                    and barcode_pallet
                    and existing_pallet.pk == barcode_pallet.pk
                ):
                    continue
                raise CommandError(
                    f"Demo pallet identifiers conflict for {pallet_number}."
                )

            location = WarehouseLocation.objects.filter(
                location_type="STORAGE",
                pallet__isnull=True,
            ).order_by("row_number", "column_letter").first()
            if location is None:
                break

            Pallet.objects.create(
                pallet_number=pallet_number,
                barcode=barcode,
                product_name=product_name,
                quantity=quantity,
                location=location,
            )
            created_count += 1
        return created_count

    @transaction.atomic
    def handle(self, *args, **options):
        account_specs = self._account_specs()

        call_command("initialize_warehouse", verbosity=0)

        created_accounts = 0
        for role, username, password, managed_user in account_specs:
            user = managed_user or User(username=username)
            if not user.pk:
                created_accounts += 1
            user.username = username
            user.role = role
            user.is_active = True
            user.is_demo = True
            user.is_staff = False
            user.is_superuser = False
            user.set_password(password)
            user.save()

        _, shuttle_created = Shuttle.objects.get_or_create(
            identifier="SHUTTLE-001",
            defaults={
                "status": "AVAILABLE",
                "battery_percentage": 100,
            },
        )
        created_pallets = self._seed_demo_pallets()
        call_command("seed_occupancy_history", verbosity=0)

        self.stdout.write(self.style.SUCCESS(
            "Demo data is ready: "
            f"{created_accounts} accounts created, "
            f"{created_pallets} pallets created, "
            f"{int(shuttle_created)} shuttle created."
        ))
