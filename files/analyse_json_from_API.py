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

#The Checks

# 1. Inspect the two L08015 measures in full
for offset in (0, 50):
    for s in pages[(50, offset)]:
        if s["stationReference"] == "L08015":
            m = s["measures"]
            for x in (m if isinstance(m, list) else [m]):
                print(offset, x)

# 2. Which stations have no measures?
no_measures = {s["stationReference"] for items in pages.values()
               for s in items if not s.get("measures")}
print(no_measures)

# 3. Who owns row 99?
last = pages[(100, 0)][-1]
print(last["stationReference"], last.get("measures"))

for (limit, offset), items in sorted(pages.items()):
    for i, s in enumerate(items):
        if s["stationReference"] == "067027_TG 127":
            print(f"limit={limit} offset={offset}: station is item {i} of {len(items)}")

items = pages[(100, 0)]
before = sum(len(s["measures"]) if isinstance(s["measures"], list) else 1
             for s in items[:52])
print(before)   # 75 would confirm row 75
