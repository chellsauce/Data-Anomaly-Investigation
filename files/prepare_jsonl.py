import json

with open("D:/WORK/Github/API/Pycharm/data/pages.json", encoding="utf-8") as f:
    raw = json.load(f)

def clean_measure(m):
    return {
        "id": m.get("@id"),
        "parameter": m.get("parameter"),
        "qualifier": m.get("qualifier"),
        "period": m.get("period"),
        "unitName": m.get("unitName"),
    }

n = 0
with open("D:/WORK/Github/API/Pycharm/data/results.jsonl", "w", encoding="utf-8") as out:
    for key, items in raw.items():
        page_limit, page_offset = (int(x) for x in key.split("_"))
        for s in items:
            m = s.get("measures")
            m = m if isinstance(m, list) else [m] if isinstance(m, dict) else []
            row = {
                "stationReference": s.get("stationReference"),
                "label": s.get("label"),
                "lat": s.get("lat"),
                "lon": s.get("long"),
                "status": s.get("status"),
                "riverName": s.get("riverName"),
                "page_limit": page_limit,
                "page_offset": page_offset,
                "measures": [clean_measure(x) for x in m],
            }
            out.write(json.dumps(row) + "\n")  # one object per line, no indent
            n += 1
    print(n, "rows written")
