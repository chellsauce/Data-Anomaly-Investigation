import requests
import json
from pathlib import Path

URL = "https://environment.data.gov.uk/flood-monitoring"
session = requests.Session()

def get_page(limit, offset, retries=3):
    for attempt in range(1, retries + 1):
        try:
            r = session.get(
                f"{URL}/id/stations",
                params={"_limit": limit, "_offset": offset},
                timeout=(10, 60),   # (connect, read)
            )

            if r.status_code != 200:
                print(f"limit={limit} offset={offset} -> {r.status_code} {r.text[:200]}")
                return None
            return r.json()["items"]
        except requests.exceptions.RequestException as e:
            print(f"limit={limit} offset={offset} attempt {attempt}: {type(e).__name__}")
            time.sleep(2 * attempt)
    return None

fetch_data = []
pages = {}   # (limit, offset) -> items, kept so you don't need to re-request

for limit in (25, 50, 100):
    seen = {}
    for page in range(4):
        offset = page * limit
        items = get_page(limit, offset)
        time.sleep(0.5)
        if items is None:
            continue

        pages[(limit, offset)] = items
        n_measures = 0
        for s in items:
            m = s.get("measures")
            if isinstance(m, list):
                n_measures += len(m)
            elif isinstance(m, dict):
                n_measures += 1
            seen.setdefault(s.get("stationReference"), []).append(offset)

        fetch_data.append({"limit": limit, "offset": offset,
                           "stations": len(items), "measures": n_measures})

    dupes = {k: v for k, v in seen.items() if len(v) > 1}
    print(f"limit={limit}: {len(seen)} unique stations, {len(dupes)} on more than one page", list(dupes.items())[:3])

for row in fetch_data:
    print(row)

# Save
Path("data").mkdir(exist_ok=True)
with open("data/pages.json", "w", encoding="utf-8") as f:
    json.dump(
        {f"{limit}_{offset}": items for (limit, offset), items in pages.items()},
        f,
        indent=2,
    )
print("Saved", len(pages), "pages to data/pages.json")
