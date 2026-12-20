"""Decode the XYZ pyramid and compare neighbour differences with internal pixel differences."""

import json, os, sys, cv2 as cv, numpy as np
from pathlib import Path
from pyproj import Transformer

root = Path(__file__).resolve().parents[2]
base = root / "map-production" / os.getenv("WORK", "work")
results = {}
for k in "ABC":
    src = base / k
    report = results[k] = json.load(open(src / "checks.json"))
    report["scene"] = json.load(open(src / (k + ".audit.json")))
    plan = json.load(open(src / "plan.json"))
    cfg = json.load(open(root / "src/areas.json"))[k]
    report["models_used"] = sorted(
        set(np.load(src / "site.npz")["houses"][:, 5].astype(int).tolist())
    )
    report["styles_used"] = sorted(set(i[1] for i in plan["lots"]))
    ll = Transformer.from_crs(32634, 4326, always_xy=True).transform(*plan["anchor"])
    report["anchor_error_deg"] = max(abs(x - y) for x, y in zip(ll, cfg["center"]))
    assert report["anchor_error_deg"] < 1e-8
    for z in range(14, 20):
        data = {}
        for path in (root / "public/landscape" / k / str(z)).glob("*/*.webp"):
            a = cv.imread(str(path))
            assert a.shape == (512, 512, 3)
            data[int(path.parent.name), int(path.stem)] = a
        edges = []
        control = []
        xs, ys = zip(*data)
        assert len(data) == (max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1)
        for (x, y), a in data.items():
            for i, j, axis in [(1, 0, 1), (0, 1, 0)]:
                if (x + i, y + j) not in data:
                    continue
                last = a.take(-1, axis).astype("f")
                edges.append(abs(last - data[x + i, y + j].take(0, axis)).mean())
                control.append(abs(last - a.take(-2, axis)).mean())
        if edges:
            ratio = float(np.mean(edges) / np.mean(control))
            report[z] = [len(data), len(edges), round(ratio, 3)]
            if ratio > 1.5:
                report["errors"].append(["tile", z])
        else:
            report[z] = [len(data), 0, None]
    print(k, report)
json.dump(results, open(root / "docs/validation.json", "w"), indent=2)
assert not any(r["errors"] for r in results.values())
