import geopandas as gp, json, numpy as np, sys
from shapely import unary_union, get_parts
from pathlib import Path

out = (
    Path(__file__).resolve().parents[1]
    / __import__("os").getenv("WORK", "work")
    / sys.argv[1]
)
g = gp.read_file(out / "site.geojson").to_crs(32634)
plan = json.load(open(out / "plan.json"))


def group(n):
    return list(g[g.kind == n].geometry)


roads = unary_union(group("road"))
errors = []


def check(ok, category, i):
    if not ok:
        errors.append([category, i])


build = group("building")
for i, p in enumerate(build):
    check(not any(p.intersects(q) for q in build[:i]), "building", i)
    check(p.distance(roads) > 3, "road", i)
    check(any(l.contains(p) for l in group("parcel")), "parcel", i)
for i, e in enumerate(group("entry")):
    check(e.distance(roads) < 0.02, "isolated", i)
    check(e.distance(unary_union(group("fence"))) > 1.1, "gate", i)
    check(e.distance(unary_union(build)) > 1, "blocked", i)
check(len(list(get_parts(roads.buffer(0.05)))) == 1, "network", 0)
check(
    len(
        set(
            tuple(round(p.area, 1) for p in build if l.contains(p))
            for l in group("parcel")
        )
    )
    == len(group("parcel")),
    "repeated",
    0,
)
a = np.load(out / "site.npz")
for i, (x, y, *_) in enumerate(a["houses"]):
    check(a["height"][int((550 - y) / 2), int((550 + x) / 2)] > 73, "water", i)
report = dict(lots=len(group("parcel")), buildings=len(build), errors=errors)
print(sys.argv[1], report)
json.dump(report, open(out / "checks.json", "w"))
if errors:
    sys.exit(1)
if (out / "trees.npy").exists():
    from shapely import contains_xy

    trunks = np.load(out / "trees.npy")
    pts = trunks[trunks[:, 3] > 0.55]
    inside = contains_xy(
        unary_union(build), pts[:, 0] + plan["anchor"][0], pts[:, 1] + plan["anchor"][1]
    )
    check(not inside.any(), "tree", int(inside.sum()))
    heights = a["height"][
        np.int32((550 - trunks[:, 1]) / 2), np.int32((trunks[:, 0] + 550) / 2)
    ]
    check(np.all(np.abs(heights - trunks[:, 2]) < 0.51), "ground", 0)
    report.update(trees=len(trunks), models=json.load(open(out / "stats.json")))
    json.dump(report, open(out / "checks.json", "w"))
    if errors:
        raise RuntimeError(errors)
