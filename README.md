# Django Fuel Route Assessment

A Django REST API that accepts a start and finish location in the USA, fetches a route, and returns fuel stops optimized by price with estimated total fuel cost.

## Features
- Django + Django REST Framework
- Imports attached CSV fuel price data
- Optional one-time geocoding of truckstop addresses with caching
- Uses free public APIs:
  - Nominatim for geocoding
  - OSRM for routing
- Keeps route API usage low: one OSRM call per route request
- Assumes:
  - Vehicle range = 500 miles
  - Mileage = 10 miles per gallon

## Setup

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate
python manage.py import_fuel_prices data/fuel-prices-for-be-assessment.csv

# Optional but recommended: geocode truckstops once and cache coordinates.
# This can take time because Nominatim is rate-limited.
python manage.py geocode_stations --limit 500

python manage.py runserver
```

## API Usage

POST:

```http
http://127.0.0.1:8000/api/route/
```

Body:

```json
{
  "start": "New York, NY",
  "finish": "Chicago, IL"
}
```

## Response

The API returns:
- Start and finish coordinates
- Route distance
- Estimated gallons needed
- Selected fuel stops
- Estimated total fuel cost
- Map URLs for route and selected stops

## Loom Video Flow
1. Show README and explain the objective.
2. Show models.py and explain the FuelStation table.
3. Show import_fuel_prices command and explain CSV import.
4. Show services.py and explain:
   - geocoding
   - OSRM route call
   - route distance
   - station selection
   - fuel cost calculation
5. Test the API in Postman.
6. Explain output fields: stops, total cost, route map URL.
