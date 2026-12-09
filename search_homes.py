import os, json, math, requests
from pathlib import Path
from datetime import datetime, timezone

API_KEY = os.environ["LISTINGARENA_API_KEY"]
OUT = Path("data/homes.json")

DISNEY_LAT = 28.3772
DISNEY_LON = -81.5707

MAX_PRICE = 1_000_000
MIN_ACRES = 1.0
MIN_TOTAL_BEDS = 5
MIN_TOTAL_BATHS = 4

SEARCH_CITY = "Kissimmee"
SEARCH_STATE = "FL"
LIMIT = 100

def haversine_miles(lat1, lon1, lat2, lon2):
    r = 3958.7613
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2-lat1)
    dl = math.radians(lon2-lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.asin(math.sqrt(a))

def get_first(d, *keys):
    for k in keys:
        if d.get(k) is not None:
            return d.get(k)
    return None

def load_old():
    if not OUT.exists():
        return {"homes": []}
    return json.loads(OUT.read_text(encoding="utf-8"))

def fetch_candidates():
    url = "https://api.listingarena.com/v1/listings/sale"
    params = {"city": SEARCH_CITY, "state": SEARCH_STATE, "limit": LIMIT}
    r = requests.get(
        url,
        params=params,
        headers={"X-Api-Key": API_KEY, "Accept": "application/json"},
        timeout=45,
    )
    r.raise_for_status()
    payload = r.json()
    return payload.get("results", []) if isinstance(payload, dict) else payload

def normalize(x, old_by_id):
    listing_id = str(get_first(x, "id", "listingId", "listing_id") or "")
    previous = old_by_id.get(listing_id, {})

    price = get_first(x, "price", "listPrice", "list_price") or 0
    beds = get_first(x, "bedrooms", "beds") or 0
    baths = get_first(x, "bathrooms", "baths") or 0

    lot_sqft = get_first(x, "lotSize", "lot_size", "lotSquareFeet", "lot_sqft")
    acres = get_first(x, "lotAcres", "lot_acres", "acres")

    if acres is None and lot_sqft:
        try:
            acres = float(lot_sqft) / 43560
        except Exception:
            acres = 0
    acres = acres or 0

    lat = get_first(x, "latitude", "lat")
    lon = get_first(x, "longitude", "lon", "lng")
    dist = None
    try:
        if lat is not None and lon is not None:
            dist = haversine_miles(DISNEY_LAT, DISNEY_LON, float(lat), float(lon))
    except Exception:
        pass

    return {
        "id": listing_id,
        "formattedAddress": get_first(x, "formattedAddress", "formatted_address", "address", "fullAddress", "full_address"),
        "city": get_first(x, "city"),
        "state": get_first(x, "state"),
        "zipCode": get_first(x, "zipCode", "zip", "postalCode", "postal_code"),
        "latitude": lat,
        "longitude": lon,
        "propertyType": get_first(x, "propertyType", "property_type", "type") or "Residential",
        "bedrooms": beds,
        "bathrooms": baths,
        "squareFootage": get_first(x, "squareFootage", "square_feet", "sqft", "livingArea"),
        "lotSize": lot_sqft,
        "acres": round(float(acres), 2) if acres else 0,
        "price": price,
        "status": get_first(x, "status") or "Active",
        "listedDate": get_first(x, "listedDate", "listed_date", "listingDate", "listing_date", "createdAt"),
        "daysOnMarket": get_first(x, "daysOnMarket", "days_on_market", "dom"),
        "distanceToDisneyMiles": round(dist, 1) if dist is not None else None,
        "secondaryDwellingVerified": previous.get("secondaryDwellingVerified", False),
        "manualNote": previous.get("manualNote", ""),
        "matchReason": f"{round(float(acres), 2)} acres; {beds} beds / {baths} baths total; guest-house / second-residence details need verification",
    }

def candidate_ok(h):
    try:
        if float(h.get("price") or 0) > MAX_PRICE: return False
        if float(h.get("acres") or 0) < MIN_ACRES: return False
        if float(h.get("bedrooms") or 0) < MIN_TOTAL_BEDS: return False
        if float(h.get("bathrooms") or 0) < MIN_TOTAL_BATHS: return False
    except Exception:
        return False

    d = h.get("distanceToDisneyMiles")
    return d is None or d <= 55

def main():
    old = load_old()
    old_by_id = {str(h.get("id")): h for h in old.get("homes", []) if h.get("id") is not None}
    raw = fetch_candidates()
    homes = [normalize(x, old_by_id) for x in raw]
    homes = [h for h in homes if candidate_ok(h)]
    homes.sort(key=lambda h: h.get("listedDate") or "", reverse=True)

    payload = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "search": {
            "provider": "ListingArena",
            "city": SEARCH_CITY,
            "state": SEARCH_STATE,
            "maxPrice": MAX_PRICE,
            "minAcres": MIN_ACRES,
            "minTotalBeds": MIN_TOTAL_BEDS,
            "minTotalBaths": MIN_TOTAL_BATHS,
            "note": "Free-tier version uses one ListingArena search request per run."
        },
        "homes": homes
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {len(homes)} filtered candidates to {OUT}")

if __name__ == "__main__":
    main()
