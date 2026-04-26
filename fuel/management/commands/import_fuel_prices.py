import csv
from decimal import Decimal
from django.core.management.base import BaseCommand
from fuel.models import FuelStation

class Command(BaseCommand):
    help = "Import fuel prices CSV into database"

    def add_arguments(self, parser):
        parser.add_argument("csv_path", type=str)

    def handle(self, *args, **options):
        csv_path = options["csv_path"]
        created = 0
        updated = 0

        with open(csv_path, newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            for row in reader:
                obj, is_created = FuelStation.objects.update_or_create(
                    opis_truckstop_id=int(row["OPIS Truckstop ID"]),
                    truckstop_name=row["Truckstop Name"].strip(),
                    address=row["Address"].strip(),
                    city=row["City"].strip(),
                    state=row["State"].strip(),
                    defaults={
                        "rack_id": int(row["Rack ID"]),
                        "retail_price": Decimal(str(row["Retail Price"])),
                    },
                )
                if is_created:
                    created += 1
                else:
                    updated += 1

        self.stdout.write(self.style.SUCCESS(f"Import completed. Created={created}, Updated={updated}"))
