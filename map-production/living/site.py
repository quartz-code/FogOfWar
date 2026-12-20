"""Generate a georeferenced parcel and density model, with coordinates in local metres."""

from pathlib import Path
import cv2 as cv, numpy as np, rasterio, gzip, json, geopandas as gp, sys, os
from shapely.geometry import LineString, Polygon, Point, box
from shapely.ops import unary_union, nearest_points
from shapely.affinity import translate, rotate
from pyproj import Transformer
from scipy.interpolate import CubicSpline
from scipy.ndimage import map_coordinates, gaussian_filter

root = Path(__file__).resolve().parents[1]
os.chdir(root)
key = sys.argv[1]
site = json.load(open("living/areas.json"))[key]
out = Path(os.environ.get("WORK", "work")) / key
out.mkdir(exist_ok=True, parents=True)
rng = np.random.default_rng(site["seed"])
N = 2200


def noise(n):
    return cv.resize(
        rng.standard_normal((n, n), dtype="f"), (N, N), interpolation=cv.INTER_CUBIC
    )


X, Y = Transformer.from_crs(4326, 32634, always_xy=True).transform(*site["center"])
T = Transformer.from_crs(32634, 4326, always_xy=True)
a = np.frombuffer(
    gzip.open(os.getenv("HGT", "../../N52E021.hgt.gz")).read(), ">i2"
).reshape(3601, 3601)
y, x = np.mgrid[550:-550:-0.5, -550:550:0.5].astype("f")
lon, lat = T.transform(X + x.astype(float), Y + y.astype(float))
h = gaussian_filter(
    map_coordinates(a.astype("f"), [(53 - lat) * 3600, (lon - 21) * 3600], order=1), 9
)
del lon, lat


def spline(p):
    return LineString(
        CubicSpline(np.arange(len(p)), p)(np.linspace(0, len(p) - 1, 400))
    )


def coast(xs):
    return (
        CubicSpline(np.linspace(-550, 550, len(xs)), xs)(y).astype("f")
        + noise(27) * 3
        + noise(83) * 1.3
        + noise(334) * 0.55
    )


west = coast([150, 190, 228, 287, 282, 353, 372, 359, 399, 422, 451, 456])
east = coast([498, 473, 496, 518, 540, 584, 598, 615, 681, 696, 720, 750])
d = np.maximum(west - x, x - east) if key == "C" else np.full_like(h, 500)
if key == "C":
    h = 73 + np.minimum(np.maximum(1.5 + noise(12) * 0.55, h - 73), d * 0.16)
    h = np.maximum(h, 69)
    h += np.clip(1 - abs(d) / 22, 0, 1) * noise(200) * 0.19
h += noise(59) * 0.14 + noise(395) * 0.028
roads = {
    "A": [
        [(-580, 74), (-396, 32), (-126, -51), (12, -32), (190, -11), (556, -64)],
        [
            (177, 565),
            (115, 299),
            (44, 151),
            (-5, 12),
            (21, -98),
            (272, -375),
            (420, -565),
        ],
        [(-565, -316), (-288, -197), (-124, -96), (-99, -30)],
        [(396, 562), (335, 263), (373, 101), (395, -46)],
    ],
    "B": [
        [(-36, 566), (-28, 257), (-7, 60), (10, -260), (66, -576)],
        [(-568, -138), (-396, -104), (-40, -39), (344, 6), (555, 45)],
        [(-546, 405), (-280, 328), (-42, 285), (123, 268), (549, 326)],
        [(278, -546), (190, -307), (119, -183), (80, -7)],
    ],
    "C": [
        [(-565, -225), (-475, -65), (-385, 86), (-251, 301), (-90, 570)],
        [(-470, -90), (-245, -59), (-113, 11), (18, 72), (212, 75), (374, 55)],
        [(-135, -555), (-182, -317), (-193, -87), (-99, 77), (-86, 376), (-118, 555)],
        [(121, -560), (65, -323), (-21, -102), (-83, 30)],
        [(-553, 400), (-322, 244), (-257, 193), (-85, 138)],
    ],
}[key]
lines = [spline(p) for p in roads]
# Join branch ends to the actual curve before generating any lot.
for i in range(1, len(lines)):
    for end in [0, -1]:
        p = Point(lines[i].coords[end])
        if max(map(abs, p.coords[0])) > 530 or key == "C" and i == 1 and end == -1:
            continue
        q = nearest_points(p, unary_union(lines[:i]))[1]
        if q.distance(p) < 75:
            lines[i] = LineString(
                ([q.coords[0]] if end == 0 else [])
                + list(lines[i].coords)
                + ([q.coords[0]] if end == -1 else [])
            )
# Trim overruns: branches that already cross a parent must end at that junction.
from shapely.ops import substring
from shapely import get_parts

for i in range(1, len(lines)):
    parent = unary_union(lines[:i])
    path = lines[i]
    cuts = sorted(
        path.project(p)
        for p in get_parts(path.intersection(parent))
        if p.geom_type == "Point"
    )
    head = max([p for p in cuts if p < 70] + [0])
    tail = min([p for p in cuts if path.length - p < 70] + [path.length])
    lines[i] = substring(path, head, tail)
network = unary_union(lines)
features = []


def feature(kind, g, lot=""):
    features.append(
        dict(
            kind=kind,
            lot=str(lot),
            certainty="reconstruction",
            geometry=translate(g, X, Y),
        )
    )


def canvas():
    return np.zeros((N, N), "uint8")


def pixels(points):
    return np.int32((np.array(points) * [1, -1] + 550) * 2)


def paint(mask, poly, n=1):
    cv.fillPoly(mask, [pixels(poly.exterior.coords)], n)


def stroke(mask, l, n=1, w=1):
    cv.polylines(mask, [pixels(l.coords)], False, n, w)


def distance(m):
    return cv.distanceTransform(np.uint8(m == 0), cv.DIST_L2, 5) * 0.5


def at(p):
    return (int((550 - p[1]) * 2), int((550 + p[0]) * 2))


rd = np.full_like(h, 999)
edge = rd.copy()
for i, l in enumerate(lines):
    m = canvas()
    stroke(m, l)
    feature("road", l)
    dist = distance(m)
    rd = np.minimum(rd, dist)
    edge = np.minimum(edge, dist - [3.55, 2.4, 1.92, 1.42, 1.12][i])
lots = []
buildings = []
paths = []
fences = []
props = []
gardens = []
yards = []
entries = []
used = []
blocked = network.buffer(4)
lotmask = canvas()
building = canvas()
drive = canvas()
yard = canvas()
garden = canvas()
hedges = canvas()
walk = canvas()


def route(points, mask):
    l = LineString(points)
    stroke(mask, l)
    paths.append(l)


for li, l in enumerate(lines):
    if li > 2:
        continue
    for side in [-1, 1]:
        t = rng.uniform(30, 90)
        while t < l.length - 35:
            p = np.array(l.interpolate(t).coords[0])
            u = np.array(l.interpolate(t + 5).coords[0]) - p
            u = u / np.linalg.norm(u) * side
            t += rng.uniform(52, 101)
            if max(abs(p)) > 439 or rng.random() > (
                0.92 if max(abs(p)) < 214 else 0.44
            ):
                continue
            if key == "C" and li == 0:
                continue
            n = np.array([-u[1], u[0]])
            az = np.degrees(np.arctan2(*u[::-1]))

            def pt(a, b):
                return p + a * u + b * n

            def rect(a, b, w, j):
                return Polygon(
                    [
                        pt(a + dx, b + dy)
                        for dx, dy in [
                            (-w / 2, -j / 2),
                            (w / 2, -j / 2),
                            (w / 2, j / 2),
                            (-w / 2, j / 2),
                        ]
                    ]
                )

            style = len(lots) % 6
            if style == 5 and key != "C":
                style = 1
            width = [39, 51, 63, 49, 43, 53][style] + rng.uniform(-1, 6)
            dep = rng.uniform(60, 85)
            parcel = rect(0, (dep + 8) / 2, width, dep - 8)
            if (
                parcel.intersects(blocked)
                or any(parcel.intersects(q) for q in used)
                or any(
                    max(abs(a), abs(b)) > 503 or d[at([a, b])] < 16
                    for a, b in parcel.exterior.coords
                )
            ):
                continue
            lot = len(lots)
            used.append(parcel)
            lots.append([lot, style, *pt(0, 30), az])
            feature("parcel", parcel, lot)
            paint(lotmask, parcel)
            flip = rng.choice([-1, 1])
            L = rng.uniform(11, 15)
            structures = [
                (-flip * (width * 0.5 - 10), 17 + lot % 5, L, 7, lot % 8),
                (flip * (width * 0.5 - 7), 32, 13, 6, 8 + lot % 5),
            ]
            if style in [1, 2, 3, 5]:
                structures.append(
                    (-4 * flip, 45, rng.uniform(14, 19), 8, 8 + (lot + 2) % 5)
                )
            if style == 3:
                structures[1] = (flip * (width * 0.5 - 7), 32, 9, 5, 11)
            if style == 2:
                structures.append((-flip * 24, 32, 8, 5, 13))
            court = rect(0, 29, width - 9, 35)
            paint(yard, court)
            entry = LineString([p, pt(0, 8), pt(1, 21), pt(0, 31)])
            entries.append(entry)
            stroke(drive, entry)
            feature("entry", entry, lot)
            for a, b, w, j, model in structures:
                poly = rect(a, b, j, w) if b == 32 else rect(a, b, w, j)
                paint(building, poly)
                feature("building", poly, lot)
                cx, cy = pt(a, b)
                buildings.append([cx, cy, az + 90 * (b == 32), w, j, model, style, lot])
                route([pt(0, 30), pt(a * 0.6, b * 0.75 + 7), pt(a, b)], walk)
                mask = canvas()
                paint(mask, poly.buffer(1.4))
                inds = mask > 0
                h[inds] = h[at([cx, cy])]
            for edgepts in [
                [(-3, 8), (-width / 2, 8), (-width / 2, dep)],
                [(3, 8), (width / 2, 8), (width / 2, dep)],
            ]:
                line = LineString([pt(*a) for a in edgepts])
                stroke(hedges, line)
                feature("fence", line, lot)
                fences.append(list(line.coords))
            if style != 4:
                g = rect(-flip * 6, (dep + 52) / 2, width * 0.48, dep - 53)
                paint(garden, g, lot + 1)
                feature("garden", g, lot)
                route([pt(flip * 10, 30), pt(flip * 10, 53), pt(0, 55)], walk)
            for a, b, kind in [
                (5 * flip, 24, "well"),
                (-flip * 10, 32, "wood"),
                (flip * 9, 13, "cart"),
                (width * 0.31 * flip, dep - 6, "hay"),
            ]:
                if style in [4, 5] and kind == "hay" or rng.random() < 0.19:
                    continue
                props.append([*pt(a, b), az, kind])
                route([pt(0, 29), pt(a, b)], walk)
            for b in range(55, int(dep), 8):
                props.append([*pt(flip * (width / 2 - 5), b), az, "apple"])
bd = distance(building)
gd = distance(drive)
foot = distance(walk)
# Agricultural strips follow road tangents and stop at forest edges and yards.
slope = np.hypot(*np.gradient(h))
n = noise(9) * 0.26 + noise(41) * 0.19 + noise(145) * 0.11
density = {
    "A": np.maximum((-y - 310 + x * 0.24) / 114, (x - 385 + 0.2 * y) / 118),
    "B": np.maximum((-x - 365 - 0.28 * y) / 86, (y - 396 + x * 0.1) / 70),
    "C": np.maximum((x - 155 - y * 0.22) / 61, (-y - 322 - 0.25 * x) / 86),
}[key]
marsh = np.clip(1 - abs(d - 7) / 16, 0, 1)
tree = np.clip(density + n + 0.18 + slope * 1.3, 0, 1)
field = canvas()
ground = np.full((N, N, 3), [135, 126, 76], "f")


def mix(mask, color):
    ground[:] += mask[:, :, None] * (np.array(color, dtype="f") - ground)


hedge = canvas()
from shapely import get_parts

blocks = sorted(
    get_parts(box(-550, -550, 550, 550).difference(blocked)), key=lambda b: -b.area
)
for i, block in enumerate(blocks):
    if block.area < 1900:
        continue
    coords = np.array(block.minimum_rotated_rectangle.exterior.coords)
    sides = np.diff(coords, axis=0)
    u = sides[np.linalg.norm(sides, axis=1).argmax()]
    theta = np.arctan2(*u[::-1]) + rng.choice([0, np.pi / 2]) + 0.05
    a = np.degrees(theta)
    b = rotate(block, -a, origin=(0, 0))
    left, bottom, right, top = b.bounds
    q = bottom + 4
    while q < top - 12:
        period = rng.uniform(23, 87)
        skew = rng.uniform(-6, 6)
        patch = Polygon(
            [
                (left + 3, q),
                (right - 3, q + skew),
                (right - 3, q + period + skew),
                (left + 3, q + period),
            ]
        )
        q += period + rng.uniform(1, 4)
        if rng.random() < 0.21:
            continue
        for part in get_parts(rotate(patch.intersection(b), a, origin=(0, 0))):
            if part.area < 360:
                continue
            k = int(rng.integers(1, 6))
            paint(field, part, k)
            feature("crop" + str(k), part)
            if rng.random() < 0.33:
                stroke(hedge, LineString(part.exterior.coords))
    mask = canvas()
    paint(mask, block)
    s = -x * np.sin(theta) + y * np.cos(theta) + noise(6) * 1.7
    ground += (
        (mask > 0)
        * (field > 0)
        * (
            np.sin(s * 3.55) * 9
            + np.cos(s * 0.84) * 5
            - 13 * (np.abs(s % 17 - 8) < 0.7)
        )
    )[:, :, None]
ground += np.float32(
    [
        [0, 0, 0],
        [-38, -53, -22],
        [49, 23, 15],
        [15, -24, -14],
        [-29, -12, -12],
        [21, 10, 7],
    ]
)[field]
wet = np.clip((np.median(h) - h) * 0.03 + 0.27 * noise(13) + 0.18 * noise(48), 0, 1)
ground -= wet[:, :, None] * [24, 21, 9]
field = field.astype("f") * (tree < 0.6)
mix(gaussian_filter(lotmask.astype("f"), 3), [129, 128, 73])
mix(gaussian_filter(yard.astype("f"), 4), [146, 119, 86])
for i, _, a, b, angle in lots:
    rows = garden == i + 1
    direction = np.radians(angle + 90 * (i % 2))
    s = (x[rows] - a) * np.cos(direction) + (y[rows] - b) * np.sin(direction)
    cross = (x[rows] - a) * np.sin(direction) - (y[rows] - b) * np.cos(direction)
    ground[rows] = (
        np.array([[93, 74, 43], [85, 65, 41], [110, 102, 50], [97, 85, 54]][i % 4])
        + np.sin(s[:, None] * (3.2 + i % 4 * 0.37)) * [28, 30, 15]
        + (abs(cross[:, None] % 8 - 4) < 0.62) * [49, 33, 20]
    )
tree = np.maximum(tree, np.clip(1 - distance(hedge) / 4 + n * 0.4, 0, 0.81))
tree = np.maximum(tree, np.clip(1 - distance(hedges) / 6 + n * 0.9, 0, 0.69))
tree = np.maximum(
    tree, np.clip((12 - distance(hedges)) / 11 + n * 0.75, 0, 0.61) * (lotmask == 0)
)
tree *= (d > 3) & (edge > 5) & (bd > 6) & (gd > 5) & (foot > 3) & (garden == 0)
mix(np.minimum(1, tree * 1.5), [81, 70, 44])
mix(marsh, [98, 103, 63])
mix(np.clip(1 - d / 5, 0, 1), [182, 164, 119])
grit = noise(182) * 0.33 + noise(551) * 0.1
mix(np.clip(1.6 - foot + grit, 0, 1), [173, 145, 98])
wear = np.maximum(
    np.clip(0.82 - edge * 0.56 + grit, 0, 1), np.clip(2.4 - gd + grit, 0, 1)
)
mix(wear, [194, 161, 115])
ruts = np.minimum(abs(rd - 0.82 + grit * 0.17), abs(gd - 0.84 + grit * 0.15))
mix(np.exp(-((ruts / 0.39) ** 2)) * 0.94, [100, 76, 51])
mix(wear * wet, [88, 72, 48])
if key == "C":
    for lot, style, a, b, t in lots:
        if style != 5:
            continue
        mix(
            np.clip(1 - np.hypot(x - a, y - b) / 47 + grit * 0.1, 0, 1) * 0.92,
            [43, 33, 26],
        )
        for j in range(7):
            radius = rng.uniform(1.3, 4.1)
            dist = np.hypot(x - a - rng.normal(0, 36), y - b - rng.normal(0, 36))
            mix(np.clip(1.3 - dist / radius + grit * 0.21, 0, 1), [49, 39, 30])
            h -= np.clip(1 - dist / radius, 0, 1) * 1.2 * (bd > 4)
for i, id in enumerate(["aerial_grass_rock", "aerial_ground_rock", "forest_ground_04"]):
    tex = cv.imread("assets/" + id + "_diff_1k.jpg", 0).astype("f")
    detail = cv.remap(
        tex,
        ((x + noise(15) * 3) * 12).astype("f"),
        ((y + noise(18) * 4) * 12).astype("f"),
        1,
        borderMode=cv.BORDER_WRAP,
    )
    ground += (
        (detail - tex.mean())
        * 0.52
        * [1 - tree, np.maximum(field > 0, rd < 4), tree][i]
    )[:, :, None]
ground += (noise(9) * 6 + noise(64) * 6 + noise(431) * 7 + noise(1511) * 7)[:, :, None]
cv.imwrite(str(out / "land.png"), np.uint8(np.clip(ground, 0, 255))[:, :, ::-1])
water = np.clip(
    -d / 43
    + noise(19) * 0.07
    + noise(7) * 0.09
    + 0.035 * np.sin(x * 0.15 - y * 0.035 + noise(33)),
    0,
    1,
)
if key == "C":
    cv.imwrite(
        str(out / "river.png"),
        np.uint8(
            [134, 139, 112]
            + water[:, :, None] * [-92, -76, -48]
            + noise(721)[:, :, None] * 4
        )[:, :, ::-1],
    )
    feature("bank", LineString(zip(west[:, 0], y[:, 0])).simplify(1))
np.savez(
    out / "site.npz",
    height=h[::4, ::4],
    trees=tree[::3, ::3],
    marsh=marsh[::3, ::3],
    wet=wet[::3, ::3],
    houses=buildings,
)
gp.GeoDataFrame(features, crs=32634).to_crs(4326).to_file(out / "site.geojson")
cv.imwrite(
    str(out / "mask.png"),
    cv.resize(
        np.uint8(np.stack([d < 0, wear, 1 - (h - h.min()) / np.ptp(h)], 2) * 255),
        (550, 550),
    ),
)
plan = dict(
    anchor=[X, Y],
    bounds=[T.transform(X - 512, Y - 512), T.transform(X + 512, Y + 512)],
    lots=lots,
    fences=fences,
    props=props,
    detail=min(lots, key=lambda a: np.hypot(a[2], a[3]))[2:4],
)
json.dump(plan, open(out / "plan.json", "w"), default=float)
print(key, len(lots), len(buildings), plan["detail"])
