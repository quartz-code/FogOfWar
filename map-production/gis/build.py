from pathlib import Path
import cv2 as cv, numpy as np, rasterio, gzip, json, geopandas as gp
from shapely.geometry import LineString, Polygon
from pyproj import Transformer
from scipy.interpolate import CubicSpline
from scipy.ndimage import map_coordinates, gaussian_filter

root = Path(__file__).resolve().parents[1]
import os

os.chdir(root)
Path("render").mkdir(exist_ok=True)
rng = np.random.default_rng(1944)
N = 2200


def noise(n):
    return cv.resize(
        rng.standard_normal((n, n), dtype="f"), (N, N), interpolation=cv.INTER_CUBIC
    )


X, Y = Transformer.from_crs(4326, 32634, always_xy=True).transform(21.068, 52.498)
T = Transformer.from_crs(32634, 4326, always_xy=True)
a = np.frombuffer(
    gzip.open(os.getenv("HGT", "../../N52E021.hgt.gz")).read(), ">i2"
).reshape(3601, 3601)
y, x = np.mgrid[550:-550:-0.5, -550:550:0.5].astype("f")
lon, lat = T.transform(X + x.astype(float), Y + y.astype(float))
h = map_coordinates(a.astype("f"), [(53 - lat) * 3600, (lon - 21) * 3600], order=1)
del lon, lat


def spline(p):
    return CubicSpline(np.arange(len(p)), p)(np.linspace(0, len(p) - 1, 700))


def coast(xs):
    return (
        CubicSpline(np.linspace(-550, 550, len(xs)), xs)(y).astype("f")
        + noise(66) * 1.6
        + noise(212) * 0.54
    )


west = coast([48, 87, 130, 148, 181, 255, 262, 249, 304, 352, 381, 420])
east = coast([241, 230, 264, 335, 385, 421, 454, 465, 491, 530, 571, 605])
d = np.maximum(west - x, x - east)
d = np.maximum(
    d, (1 - ((x - 324 - 0.22 * y) / 22) ** 2 - ((y - 76) / 103) ** 2) * 13 + noise(50)
)
h = gaussian_filter(h, 8)
h = (
    73
    + np.minimum(np.maximum(1.2 + 0.65 * noise(9), h - 73), d * 0.133)
    + noise(90) * 0.12
    + noise(450) * 0.04
)
h = np.maximum(h, 70)
roads = [
    [
        (-390, -590),
        (-337, -404),
        (-255, -262),
        (-191, -141),
        (-165, -46),
        (-101, 29),
        (-49, 147),
        (30, 251),
        (53, 378),
        (115, 580),
    ],
    [
        (-565, 97),
        (-411, 55),
        (-259, 36),
        (-167, 13),
        (-124, 1),
        (-36, -9),
        (30, -98),
        (83, -139),
        (164, -165),
    ],
    [(-554, -327), (-429, -279), (-308, -249), (-231, -229)],
    [(-480, 567), (-364, 394), (-235, 213), (-137, 95), (-100, 31)],
    [(8, 579), (-92, 404), (-190, 313), (-260, 249)],
    [(319, 566), (245, 385), (213, 293), (184, 211), (85, 128), (-19, 131), (-49, 150)],
]
# Survey hypotheses, metres relative to UTM anchor
lots = [
    (-307, -277, 26),
    (-207, -233, -34),
    (-185, -178, -18),
    (-223, -138, 67),
    (-144, -90, -20),
    (-112, -56, -36),
    (-190, -40, -17),
    (-209, 4, 77),
    (-161, 52, 55),
    (-80, 17, 66),
    (-56, 60, 62),
    (-107, 95, 60),
    (-70, 146, 59),
    (-11, 171, -36),
    (-22, 222, -24),
    (56, 242, -19),
    (21, 314, 80),
    (85, 348, -17),
    (-296, 74, 78),
    (-355, 47, -13),
    (-376, 22, 82),
    (-26, -55, 36),
    (17, -20, 42),
    (57, -79, 38),
]
houses = []
for i, (u, v, t) in enumerate(lots):
    a = np.deg2rad(t)
    for j, (sx, sy) in enumerate(
        [
            (0, 0),
            (rng.choice([-1, 1]) * rng.uniform(14, 24), rng.uniform(-19, 17)),
            (0, 24),
        ]
    ):
        if j == 2 and i % 3:
            continue
        houses.append(
            [
                u + sx * np.cos(a) - sy * np.sin(a),
                v + sy * np.cos(a) + sx * np.sin(a),
                t + (90 if j == 1 else 0),
                rng.uniform(9, 17),
                rng.uniform(5, 8),
                j,
            ]
        )
dist = np.zeros_like(h, dtype="uint8")
features = []


def feature(kind, g):
    from shapely.affinity import translate

    features.append(
        dict(kind=kind, certainty="interpretation", geometry=translate(g, X, Y))
    )


for i, p in enumerate(roads):
    line = spline(p)
    feature("road", LineString(line))
    cv.polylines(dist, [np.int32((line * [1, -1] + 550) * 2)], False, 1, 1)
rd = cv.distanceTransform(1 - dist, cv.DIST_L2, 5) * 0.5
for u, v, t, l, w, j in houses:
    k = int(1100 - 2 * v)
    m = int(1100 + 2 * u)
    if rd[k, m] < 10:
        continue
    feature("building", Polygon(cv.boxPoints(((u, v), (l, w), t))))
    dist[k, m] = 2
houses = [p for p in houses if dist[int(1100 - 2 * p[1]), int(1100 + 2 * p[0])] == 2]
bd = cv.distanceTransform(np.uint8(dist != 2), cv.DIST_L2, 5) * 0.5
tree = (
    noise(16) * 0.32
    + noise(48) * 0.24
    + noise(130) * 0.12
    + np.maximum.reduce(
        [
            (-y - 290 + 0.31 * x) / 72,
            (x - 96 - 0.24 * y) / 63,
            (y - 393 - 0.21 * x) / 78,
            (x * -1 + y - 739) / 56,
            np.exp(-(((d - 10) / 11) ** 2)) * 1.24 - 0.6,
        ]
    )
)
tree = np.clip(tree + 0.24, 0, 1) * ((d > 3) & (rd > 7) & (bd > 11))
# hillside terraces and strips following bounds of access tracks
ground = np.zeros((N, N, 3), "f")


def mix(mask, color):
    ground[:] += mask[:, :, None] * (np.array(color, dtype="f") - ground)


ground[:] = [134, 130, 77]
field = np.zeros_like(h)
for i, (p, t) in enumerate(
    [
        ([(-555, -261), (-298, -217), (-192, -23), (-555, 67)], 0.32),
        ([(-555, 112), (-215, 39), (-364, 322), (-555, 492)], -0.28),
        ([(-331, 405), (-121, 128), (19, 399), (-400, 547)], 0.86),
        ([(-170, -240), (-62, -58), (62, -173), (-52, -327)], -0.75),
        ([(6, 172), (181, 235), (225, 398), (94, 432)], 0.46),
    ]
):
    feature("field", Polygon(p))
    mask = cv.fillPoly(
        np.zeros_like(h), [np.int32((np.array(p) * [1, -1] + 550) * 2)], 1
    )
    s = x * np.cos(t) + y * np.sin(t) + noise(6) * 2
    bands = np.searchsorted(np.cumsum(rng.uniform(14, 57, 65)), s + 900)
    cols = np.float32(
        [
            [150, 113, 77],
            [184, 152, 89],
            [111, 101, 71],
            [156, 143, 82],
            [112, 83, 60],
            [174, 139, 92],
        ]
    )
    mix(
        gaussian_filter(mask, 3),
        cols[rng.integers(0, 6, 66)[bands]]
        + (np.sin(s * 3.1) * 8 + np.cos(s * 0.94) * 6)[:, :, None],
    )
    field += mask
# Yard approaches and parcel boundaries
hedge = np.zeros_like(dist)
for k, (u, v, t) in enumerate(lots):
    a = int(1100 - 2 * v)
    b = int(1100 + 2 * u)
    rr, cc = np.where(dist == 1)
    ii = np.argmin((rr - a) ** 2 + (cc - b) ** 2)
    cv.polylines(
        hedge,
        [
            np.int32(
                [[b, a], [(b + cc[ii]) / 2 + 7, (a + rr[ii]) / 2 - 5], [cc[ii], rr[ii]]]
            )
        ],
        False,
        1,
        5,
    )
    poly = np.int32(cv.boxPoints(((b, a), (76 + k % 4 * 11, 102), -t)))
    cv.polylines(hedge, [poly], True, 2, 2)
    cv.polylines(hedge, [poly[:2]], False, 3, 7)
paths = cv.distanceTransform(np.uint8(hedge != 1), cv.DIST_L2, 3)
margin = cv.distanceTransform(np.uint8(hedge < 2), cv.DIST_L2, 3)
tree *= 1 - gaussian_filter(field, 9) * 0.95
tree = np.maximum(
    tree,
    np.clip((13 - margin) / 14 + noise(47) * 0.34, 0, 0.66)
    * ((rd > 6) & (bd > 8) & (paths > 6) & (margin < 18)),
)
mix(np.clip(1 - margin / 7, 0, 1), [89, 86, 42])
mix(np.minimum(1, tree * 1.6), [79, 75, 43])
mix(np.clip(1 - bd / 25, 0, 1), [161, 132, 91])
mix(np.clip(1 - d / 12, 0, 1), [173, 151, 110])
mix(np.clip(1 - d / 4, 0, 1), [102, 94, 69])
mix(np.clip(1 - paths / 3, 0, 1), [192, 164, 119])
edge = noise(347) * 0.19 + noise(80) * 0.32
mix(np.clip((4 - rd + edge) * 0.6, 0, 1), [184, 153, 113])
mix(np.exp(-(((rd - 0.86 + edge * 0.18) / 0.47) ** 2)), [112, 89, 61])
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
        (detail - tex.mean()) * 0.68 * [1 - tree, np.maximum(field, rd < 4), tree][i]
    )[:, :, None]
ground += (noise(9) * 6 + noise(64) * 6 + noise(431) * 7 + noise(1511) * 7)[:, :, None]
cv.imwrite("render/land.png", np.uint8(np.clip(ground, 0, 255))[:, :, ::-1])
water = np.clip(-d / 28 + noise(30) * 0.09 + noise(8) * 0.16, 0, 1)
cv.imwrite(
    "render/river.png",
    np.uint8(
        [109, 124, 104]
        + water[:, :, None] * [-64, -50, -32]
        + noise(460)[:, :, None] * 3
    )[:, :, ::-1],
)
np.savez("render/site.npz", height=h[::4, ::4], trees=tree[::3, ::3], houses=houses)
from rasterio.transform import from_origin

with rasterio.open(
    "render/masks.tif",
    "w",
    driver="GTiff",
    crs=32634,
    width=N,
    height=N,
    count=6,
    dtype="float32",
    transform=from_origin(X - 550, Y + 550, 0.5, 0.5),
    compress="deflate",
) as f:
    for i, b in enumerate([h, d < 0, tree, rd < 3, bd < 7, d < 10]):
        f.write(b.astype("f"), i + 1)
feature("bank", LineString(zip(west[:, 0], y[:, 0])).simplify(1))
gp.GeoDataFrame(features, crs=32634).to_crs(4326).to_file("gis/site.geojson")
json.dump(
    dict(
        anchor=[X, Y],
        crs=32634,
        bounds=[T.transform(X - 512, Y - 512), T.transform(X + 512, Y + 512)],
    ),
    open("../site.json", "w"),
)
