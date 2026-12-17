import json
import tarfile
from datetime import date
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from menu.models import MenuItem


def _unescape_pg_copy(value: str) -> str | None:
    if value == r"\N":
        return None
    return (
        value.replace(r"\t", "\t")
        .replace(r"\n", "\n")
        .replace(r"\r", "\r")
        .replace(r"\\", "\\")
    )


class Command(BaseCommand):
    help = "Import only menu_menuitem records (with images & prices) from 2026-12-13T17_24Z.dir.tar.gz."

    def add_arguments(self, parser):
        parser.add_argument(
            "--archive",
            default=str(Path(settings.BASE_DIR) / "2026-12-13T17_24Z.dir.tar.gz"),
            help="Path to the 2026-12-13 pg_dump .dir.tar.gz archive.",
        )
        parser.add_argument(
            "--keep-existing",
            action="store_true",
            help="Keep existing MenuItem rows instead of replacing them.",
        )

    def handle(self, *args, **options):
        archive_path = Path(options["archive"])
        if not archive_path.exists():
            raise CommandError(f"Archive not found: {archive_path}")

        member_name = "./2026-12-13T17:24Z/hotelmenu/3584.dat"
        with tarfile.open(archive_path, "r:gz") as tf:
            try:
                raw = tf.extractfile(member_name).read()
            except KeyError as exc:
                raise CommandError(f"Expected {member_name} inside {archive_path}") from exc

        lines = [
            line
            for line in raw.decode("utf-8").splitlines()
            if line.strip() and line.strip() != r"\."
        ]

        parsed_items = []
        specials_count = 0

        for line in lines:
            cols = line.split("\t")
            if len(cols) < 16:
                continue

            name = _unescape_pg_copy(cols[1]) or ""
            description = _unescape_pg_copy(cols[2]) or ""
            price = Decimal(_unescape_pg_copy(cols[3]) or "0.00")
            category = (_unescape_pg_copy(cols[4]) or MenuItem.Category.LUNCH).lower()
            raw_tags = _unescape_pg_copy(cols[5]) or "[]"
            try:
                tags = MenuItem.normalize_tags(json.loads(raw_tags))
            except Exception:
                tags = []

            image = _unescape_pg_copy(cols[6]) or ""
            available = cols[7] == "t"
            sort_order = int(_unescape_pg_copy(cols[8]) or 0)
            description_amharic = _unescape_pg_copy(cols[11]) or ""
            image_url = _unescape_pg_copy(cols[12]) or ""
            name_amharic = _unescape_pg_copy(cols[13]) or ""

            unavail_raw = _unescape_pg_copy(cols[14])
            unavailable_today_date = date.fromisoformat(unavail_raw) if unavail_raw else None

            is_todays_special = cols[15] == "t"
            if is_todays_special and available:
                if specials_count >= MenuItem.MAX_TODAYS_SPECIALS:
                    is_todays_special = False
                else:
                    specials_count += 1

            parsed_items.append(
                MenuItem(
                    name=name,
                    name_amharic=name_amharic,
                    description=description,
                    description_amharic=description_amharic,
                    price=price,
                    category=category,
                    tags=tags,
                    image=image,
                    image_url=image_url,
                    available=available,
                    unavailable_today_date=unavailable_today_date,
                    is_todays_special=is_todays_special,
                    sort_order=sort_order,
                )
            )

        with transaction.atomic():
            if not options["keep_existing"]:
                MenuItem.objects.all().delete()
            MenuItem.objects.bulk_create(parsed_items)

        self.stdout.write(
            self.style.SUCCESS(
                f"Imported {len(parsed_items)} menu items from {archive_path.name} "
                f"({MenuItem.objects.count()} total in database)."
            )
        )
