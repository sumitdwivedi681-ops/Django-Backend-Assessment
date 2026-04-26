import time
import requests
from django.core.management.base import BaseCommand
from fuel.models import FuelStation

USER_AGENT = "django-fuel-route-assessment/1.0"

class Command(BaseCommand):
    help = "Geocode fuel stations using free Nominatim API and save lat/lon"

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=200)
        parser.add_argument("--state", type=str, default=None)

    def handle(self, *args, **options):
        limit = options["limit"]
        state = options["state"]

        qs = FuelStation.objects.filter(latitude__isnull=True, longitude__isnull=True)
        if state:
            qs = qs.filter(state__iexact=state)

        count = 0
        for station in qs[:limit]:
            query = f"{station.address}, {station.city}, {station.state}, USA"
            try:
                response = requests.get(
                    "https://nominatim.openstreetmap.org/search",
                    params={"q": query, "format": "json", "limit": 1, "countrycodes": "us"},
                    headers={"User-Agent": USER_AGENT},
                    timeout=20,
                )
                response.raise_for_status()
                data = response.json()
                if data:
                    station.latitude = float(data[0]["lat"])
                    station.longitude = float(data[0]["lon"])
                    station.save(update_fields=["latitude", "longitude"])
                    count += 1
                    self.stdout.write(f"Geocoded {station.truckstop_name} => {station.latitude}, {station.longitude}")
                else:
                    self.stdout.write(f"Not found: {query}")
            except Exception as exc:
                self.stdout.write(self.style.WARNING(f"Failed: {query} | {exc}"))

            time.sleep(1)

        self.stdout.write(self.style.SUCCESS(f"Geocoding completed. Updated={count}"))
