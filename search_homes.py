import os, json, math, requests
from pathlib import Path
from datetime import datetime, timezone

API_KEY = os.environ["RENTCAST_API_KEY"]
OUT = Path("data/homes.json")

# Walt Disney World / Lake Buena Vista approximate center.
DISNEY_LAT = 28.3772
DISNEY_LON = -81.5707

# Search a broad radius. A 60-minute drive is not the same as a 50-mile circle,
# so candidates near the edge still need route verification.
SEARCH_RADIUS_MILES = 50

MAX_PRICE = 1_000_000
MIN_LOT_SQFT = 43_560       # 1 acre
MIN_TOTAL_BEDS = 5          # broad screen: 3+ main + 2+ secondary
MIN_TOTAL_BATHS = 4         # broad screen: 2+ main + 2+ secondary

def haversine_miles(lat1, lon1, lat2, lon2):
    r = 3958.7613
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2-lat1)
    dl = math.radians(lon2-lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.asin(math.sqrt(a))

def load_old():
    if not OUT.exists():
        return {"updatedAt": None, "homes": []}
    return json.loads(OUT.read_text(encoding="utf-8"))

def fetch_candidates():
    url = "https://api.rentcast.io/v1/listings/sale"
    params = {
        "latitude": DISNEY_LAT,
        "longitude": DISNEY_LON,
        "radius": SEARCH_RADIUS_MILES,
        "status": "Active",
        "price": f"0:{MAX_PRICE}",
        "lotSize": f"{MIN_LOT_SQFT}:",
        "bedrooms": f"{MIN_TOTAL_BEDS}:",
        "bathrooms": f"{MIN_TOTAL_BATHS}:",
        "propertyType": "Single Family|Multi-Family",
        "limit": 500,
    }
    r = requests.get(
        url,
        params=params,
        headers={"Accept": "application/json", "X-Api-Key": API_KEY},
        timeout=45,
    )
    r.raise_for_status()
    return r.json()

def normalize(x, old_by_id):
    lat = x.get("latitude")
    lon = x.get("longitude")
    dist = None
    if lat is not None and lon is not None:
        dist = haversine_miles(DISNEY_LAT, DISNEY_LON, lat, lon)

    previous = old_by_id.get(x.get("id"), {})
    # Preserve manual verification/notes if you edit homes.json by hand.
    verified = previous.get("secondaryDwellingVerified", False)
    manual_note = previous.get("manualNote", "")

    reasons = []
    if (x.get("lotSize") or 0) >= 43560:
        reasons.append(f"{(x.get('lotSize') or 0)/43560:.2f} acres")
    if (x.get("bedrooms") or 0) >= 5 and (x.get("bathrooms") or 0) >= 4:
        reasons.append(f"{x.get('bedrooms')} beds / {x.get('bathrooms')} baths total")
    reasons.append("guest-house/second-residence details still need listing verification")

    return {
        "id": x.get("id"),
        "formattedAddress": x.get("formattedAddress"),
        "city": x.get("city"),
        "state": x.get("state"),
        "zipCode": x.get("zipCode"),
        "latitude": lat,
        "longitude": lon,
        "propertyType": x.get("propertyType"),
        "bedrooms": x.get("bedrooms"),
        "bathrooms": x.get("bathrooms"),
        "squareFootage": x.get("squareFootage"),
        "lotSize": x.get("lotSize"),
        "acres": round((x.get("lotSize") or 0) / 43560, 2),
        "price": x.get("price"),
        "status": x.get("status"),
        "listedDate": x.get("listedDate"),
        "lastSeenDate": x.get("lastSeenDate"),
        "daysOnMarket": x.get("daysOnMarket"),
        "mlsName": x.get("mlsName"),
        "mlsNumber": x.get("mlsNumber"),
        "distanceToDisneyMiles": round(dist, 1) if dist is not None else None,
        "secondaryDwellingVerified": verified,
        "manualNote": manual_note,
        "matchReason": "; ".join(reasons),
    }

def main():
    old = load_old()
    old_by_id = {h.get("id"): h for h in old.get("homes", []) if h.get("id")}
    raw = fetch_candidates()
    homes = [normalize(x, old_by_id) for x in raw]
    homes.sort(key=lambda h: h.get("listedDate") or "", reverse=True)

    payload = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "search": {
            "center": "Walt Disney World Resort",
            "radiusMiles": SEARCH_RADIUS_MILES,
            "maxPrice": MAX_PRICE,
            "minAcres": 1,
            "minTotalBeds": MIN_TOTAL_BEDS,
            "minTotalBaths": MIN_TOTAL_BATHS
        },
        "homes": homes
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {len(homes)} active candidates to {OUT}")

if __name__ == "__main__":
    main()
