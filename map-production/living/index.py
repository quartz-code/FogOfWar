import os
from pathlib import Path
import json
from pyproj import Transformer

base = Path(__file__).resolve().parents[1]
a = json.load(open(base / "living/areas.json"))
geo = Transformer.from_crs(32634, 4326, always_xy=True).transform
for key, s in a.items():
    if not (base / os.getenv("WORK", "work") / key / "plan.json").exists():
        a[key] = json.load(open(base.parent / "src/areas.json"))[key]
        continue
    p = json.load(open(base / os.getenv("WORK", "work") / key / "plan.json"))
    s["bounds"] = p["bounds"]
    s["detail"] = geo(*(x + y for x, y in zip(p["anchor"], p["detail"])))
    x, y = s["detail"]
    s["fine"] = [x - 0.00188, y - 0.001145, x + 0.00188, y + 0.001145]
json.dump(a, open(base.parent / "src/areas.json", "w"), ensure_ascii=False, indent=2)
