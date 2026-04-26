import math
import time
import requests
from django.core.cache import cache
from .models import FuelStation

VEHICLE_RANGE_MILES = 500
MILES_PER_GALLON = 10
ROUTE_CORRIDOR_MILES = 25
USER_AGENT = "django-fuel-route-assessment/1.0"

def haversine_miles(lat1, lon1, lat2, lon2):
    radius = 3958.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * radius * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def geocode_location(query):
    cache_key = f"geocode:{query.lower()}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": query, "format": "json", "limit": 1, "countrycodes": "us"}
    response = requests.get(url, params=params, headers={"User-Agent": USER_AGENT}, timeout=20)
    response.raise_for_status()
    data = response.json()

    if not data:
        raise ValueError(f"Could not geocode location: {query}")

    result = {
        "input": query,
        "latitude": float(data[0]["lat"]),
        "longitude": float(data[0]["lon"]),
        "display_name": data[0].get("display_name", query),
    }
    cache.set(cache_key, result, 60 * 60 * 24 * 30)
    time.sleep(1)
    return result

def get_osrm_route(start_coord, finish_coord):
    # OSRM expects lon,lat
    url = (
        "https://router.project-osrm.org/route/v1/driving/"
        f"{start_coord['longitude']},{start_coord['latitude']};"
        f"{finish_coord['longitude']},{finish_coord['latitude']}"
    )
    params = {"overview": "full", "geometries": "geojson", "steps": "false"}
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()

    if data.get("code") != "Ok" or not data.get("routes"):
        raise ValueError("Could not calculate route from OSRM")

    route = data["routes"][0]
    coordinates = route["geometry"]["coordinates"]  # [lon, lat]
    miles = route["distance"] / 1609.344
    return {"distance_miles": miles, "coordinates": coordinates}

def min_distance_to_route_miles(station_lat, station_lon, route_coordinates, sample_every=25):
    # Sampling keeps it fast. For production, spatial index can be used.
    sampled = route_coordinates[::sample_every] or route_coordinates
    return min(
        haversine_miles(station_lat, station_lon, lat, lon)
        for lon, lat in sampled
    )

def select_fuel_stops(route):
    distance = route["distance_miles"]
    needed_stops = max(1, math.ceil(distance / VEHICLE_RANGE_MILES))

    stations = FuelStation.objects.exclude(latitude__isnull=True).exclude(longitude__isnull=True).order_by("retail_price")
    route_candidates = []

    for station in stations[:3000]:
        d = min_distance_to_route_miles(station.latitude, station.longitude, route["coordinates"])
        if d <= ROUTE_CORRIDOR_MILES:
            route_candidates.append((d, station))
        if len(route_candidates) >= 200:
            break

    route_candidates.sort(key=lambda item: (float(item[1].retail_price), item[0]))

    selected = []
    used_ids = set()
    for distance_from_route, station in route_candidates:
        if station.id in used_ids:
            continue
        selected.append({
            "id": station.id,
            "name": station.truckstop_name,
            "address": station.address,
            "city": station.city,
            "state": station.state,
            "retail_price_per_gallon": float(station.retail_price),
            "latitude": station.latitude,
            "longitude": station.longitude,
            "distance_from_route_miles": round(distance_from_route, 2),
        })
        used_ids.add(station.id)
        if len(selected) >= needed_stops:
            break

    if not selected:
        raise ValueError("No geocoded fuel stations found near route. Run: python manage.py geocode_stations --limit 500")

    return selected

def build_google_maps_url(start, finish, stops):
    waypoint_text = "|".join([f"{s['latitude']},{s['longitude']}" for s in stops])
    base = "https://www.google.com/maps/dir/?api=1"
    return f"{base}&origin={start}&destination={finish}&travelmode=driving&waypoints={waypoint_text}"

def build_route_plan(start, finish):
    start_coord = geocode_location(start)
    finish_coord = geocode_location(finish)
    route = get_osrm_route(start_coord, finish_coord)

    stops = select_fuel_stops(route)

    gallons_needed = route["distance_miles"] / MILES_PER_GALLON
    average_stop_price = sum(s["retail_price_per_gallon"] for s in stops) / len(stops)
    total_cost = gallons_needed * average_stop_price

    return {
        "start": start_coord,
        "finish": finish_coord,
        "assumptions": {
            "vehicle_range_miles": VEHICLE_RANGE_MILES,
            "miles_per_gallon": MILES_PER_GALLON,
            "route_corridor_miles": ROUTE_CORRIDOR_MILES,
        },
        "route_distance_miles": round(route["distance_miles"], 2),
        "estimated_gallons_needed": round(gallons_needed, 2),
        "fuel_stops": stops,
        "estimated_total_fuel_cost": round(total_cost, 2),
        "map_url": build_google_maps_url(start, finish, stops),
        "note": "Route is fetched with one OSRM API call. Fuel station coordinates should be geocoded once and stored in DB.",
    }
