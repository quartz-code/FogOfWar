"""Generate an original relief atlas and independent raster levels."""

from terrain import *
import json, random as r, math
from scipy.interpolate import CubicSpline
from scipy.spatial import Delaunay

cv.setNumThreads(3)
r.seed(1944)
rng = np.random.default_rng(44)
data = json.loads((root / "public/region.json").read_text())
N = 8192
k = N / 680
S = 4096


def scale(a, n=S, mode=cv.INTER_LINEAR):
    return cv.resize(a, (n, n), interpolation=mode)


def noise(n):
    return scale(rng.normal(size=(n, n)).astype("f"), S, cv.INTER_CUBIC)


def blur(a, n):
    return cv.blur(a, (n, n))


def line(a, p, c, w):
    cv.polylines(a, [np.int32(p)], False, c, w, cv.LINE_AA)


def curve(p, j=1):
    p = np.array(p) * k
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    a = CubicSpline(d, p)(np.linspace(0, d[-1], 1 + int(d[-1] / 2)))
    for f, t in [(260, 42), (90, 10), (24, 3), (6, 1.3)]:
        a += j * cv.resize(
            rng.normal(size=(int(d[-1] / f) + 2, 2)),
            (2, len(a)),
            interpolation=cv.INTER_CUBIC,
        )
    return a


h = blur(scale(height()), 15)
dy, dx = np.gradient(h)
relief = np.clip((dy + dx) * 70, -29, 26) + np.clip(
    (blur(dx, 53) + blur(dy, 53)) * 90, -19, 20
)
contours = cv.Canny(np.uint8(h // 4) * 4, 4, 9) / 255
del dx, dy
rivers = [(curve(data["narew"]), 81), (curve(data["bug"]), 62)]
for p, w in [
    ([(3, 194), (84, 214), (160, 220), (265, 235), (365, 252)], 10),
    ([(210, -4), (247, 58), (283, 91), (353, 102), (419, 130)], 8),
    ([(574, -1), (532, 73), (499, 139), (489, 218), (449, 310)], 13),
    ([(685, 433), (570, 427), (496, 453), (429, 479), (332, 432)], 12),
    ([(340, 686), (309, 586), (339, 529), (311, 460)], 8),
    ([(616, 279), (578, 269), (541, 313), (490, 338), (420, 327)], 14),
    ([(418, 69), (450, 121), (397, 201), (359, 254)], 19),
    ([(355, 350), (381, 315), (357, 267)], 16),
    ([(315, 454), (285, 498), (240, 485), (198, 437)], 17),
]:
    rivers.append((curve(p, 0.68), w))
water = np.zeros((N, N), "uint8")
for a, w in rivers:
    line(water, a, 255, w)
    for i in range(0, len(a), 26):
        line(water, a[i : i + 27], 255, int(w * r.uniform(1, 1.28)))
    if w > 40:
        for i in range(120, len(a) - 70, 180):
            if r.random() < 0.43:
                size = r.randint(18, 65)
                for l in range(size):
                    cv.circle(
                        water,
                        tuple(np.int32(a[i + l])),
                        int(11 * math.sin(math.pi * l / size) * r.uniform(0.6, 1)),
                        0,
                        -1,
                    )
dist = cv.distanceTransform(255 - scale(water), cv.DIST_L2, 3)
# Field blocks with individual furrow bearings, hedges and fallow strips.
fields = np.zeros((S, S), "f")
v = cv.Subdiv2D((0, 0, S, S))
for i in range(2070):
    v.insert((r.randrange(S), r.randrange(S)))
for poly, (x, y) in zip(*v.getVoronoiFacetList([])):
    a = r.uniform(-1.5, 1.5)
    b = r.randrange(9, 33)
    u = poly.astype("int32")
    X, Y, W, H = cv.boundingRect(u)
    if W > 1200 or H > 1200:
        continue
    ys, xs = np.ogrid[Y : Y + H, X : X + W]
    f = xs * np.sin(a) + ys * np.cos(a)
    shade = (
        rng.normal(0, 8, 500)[np.int32(f // b) % 500]
        + r.uniform(-12, 10)
        + np.sin(f * 2.9) * 4
        - 13 * (f % b < 1.6)
    )
    mask = cv.fillPoly(np.zeros((H, W), "uint8"), [np.int32(u - [X, Y])], 1)
    if cv.countNonZero(mask) and X >= 0 and Y >= 0 and X + W <= S and Y + H <= S:
        np.copyto(fields[Y : Y + H, X : X + W], shade, where=mask.astype(bool))
    cv.polylines(fields, [u], True, -23, 1)
grid = np.indices((S, S), dtype="f")
fields = cv.remap(
    fields,
    grid[1] + noise(37) * 5 + noise(280),
    grid[0] + noise(42) * 6 + noise(230),
    cv.INTER_LINEAR,
)
del grid
flood = np.clip((95 - dist + noise(49) * 30 + noise(240) * 7) / 80, 0, 1)
n = (
    noise(12) * 0.77
    + noise(31) * 0.72
    + noise(76) * 0.44
    + noise(208) * 0.24
    + noise(581) * 0.18
)
town = np.zeros((S, S), "uint8")
for name, alt, x, y, size in data["places"]:
    cv.circle(town, (int(x * k / 2), int(y * k / 2)), 32 + size**3 * 4, 255, -1)
woods = np.clip((n - 0.08 - blur(town, 99) / 110 - flood * 0.8) * 3, 0, 1).astype("f")
grain = noise(590) * 3 + noise(170) * 3 + noise(41) * 4 + noise(9) * 5
tone = (
    relief
    + grain
    - contours.astype("f") * 18
    + fields * (1 - woods * 0.9) * (1 - flood * 0.9)
)
img = np.zeros((N, N, 3), "uint8")
for i, c in enumerate([219, 202, 157]):
    img[:, :, i] = scale(
        np.clip(
            c + tone - woods * [107, 79, 74][i] - flood * [38, 17, 14][i], 0, 255
        ).astype("uint8"),
        N,
    )
del fields, tone, h, relief, contours, n, town, grain
# Ink hatching and irregular lifted foliage with a directional underpainting
for i in range(930000):
    x, y = r.randrange(N), r.randrange(N)
    m = woods[y // 2, x // 2]
    if m < 0.08 and r.random() > 0.017:
        continue
    size = r.randint(4, 11)
    val = int(img[y, x, 0]) * 0.25 + 50 + r.uniform(-21, 32)
    color = (val + 9, val + 17, val * 0.67)
    if r.random() < 0.12:
        color = (val + 56, val + 27, val * 0.56)
    p = np.array(
        [
            (
                x + math.sin(t) * size * r.uniform(0.58, 1.2),
                y + math.cos(t) * size * r.uniform(0.6, 1.26),
            )
            for t in np.arange(0, 6.2, 0.52)
        ],
        np.int32,
    )
    cv.fillPoly(img, [p + np.int32([2, 4])], (68, 73, 53))
    cv.fillPoly(img, [p], color)
    line(img, p[6:11], tuple(c + 35 for c in color), 2)
for i in range(19000):
    x, y = r.randrange(N), r.randrange(N)
    if flood[y // 2, x // 2] > 0.5:
        for j in range(5):
            line(
                img,
                [(x + j * 2, y), (x + j * 3 - 3, y - r.randrange(3, 10))],
                (120, 126, 91),
                1,
            )
del flood, woods
for a, w in rivers:
    line(img, a, (113, 113, 83), w + 11)
    line(img, a, (244, 225, 175), w + 6)
bank = cv.distanceTransform(water, cv.DIST_L2, 3)
for y in range(0, N, 512):
    d = bank[y : y + 512]
    wet = img[y : y + 512]
    val = (
        28 * np.exp(-d / 12)
        - 40 * (d <= 2)
        + 21 * ((d % 10 < 1.2) & (d < 30))
        + rng.normal(0, 3, d.shape)
    )
    wet[d > 0] = np.clip([92, 139, 145] + val[d > 0, None], 0, 255)
del bank
# Local routes and town silhouettes
places = np.float32([p[2:4] for p in data["places"]])
roads = []
for a, b in set(
    tuple(sorted((i, j)))
    for t in Delaunay(places).simplices
    for i, j in zip(t, np.roll(t, 1))
):
    p, q = places[[a, b]]
    if np.linalg.norm(p - q) > 159:
        continue
    path = curve([p, q], 0.44)
    if np.any(water[tuple(np.int32(path[:, ::-1]).T)]):
        continue
    roads.append((path, r.choice([3, 5, 7, 9])))
for p in [
    [(-4, 361), (74, 362), (144, 377), (225, 371), (297, 386)],
    [
        (258, 686),
        (281, 512),
        (287, 444),
        (311, 372),
        (322, 322),
        (332, 278),
        (354, 214),
        (373, 143),
        (391, 51),
        (374, -9),
    ],
    [(321, 321), (239, 306), (185, 257), (100, 225), (4, 207)],
    [(355, 214), (411, 240), (501, 270), (554, 249), (687, 216)],
    [(311, 581), (380, 520), (489, 538), (650, 635)],
    [(48, 60), (146, 113), (260, 161), (354, 214)],
]:
    roads.append((curve(p, 0.33), 15))
for a, w in roads:
    if w <= 3:
        for i in range(0, len(a) - 4, 9):
            line(img, a[i : i + 5], (125, 99, 68), 2)
    else:
        line(img, a, (115, 85, 61), w + 3)
        line(img, a, (254, 231, 177), w)
        if w >= 14:
            line(img, a, (199, 135, 80), 6)


def house(p, a, l, w):
    rect = np.int32(cv.boxPoints((tuple(map(float, p)), (l, w), a)))
    cv.fillPoly(img, [rect + np.int32([3, 4])], (114, 91, 67))
    cv.fillPoly(img, [rect], r.choice([(138, 76, 51), (159, 96, 63), (104, 83, 65)]))
    cv.polylines(img, [rect], True, (77, 56, 41), 1)
    line(img, rect[1:3], (234, 177, 112), 2)


for name, alt, x, y, size in data["places"]:
    a = r.randint(-42, 45)
    if size == 3:
        a = 13
    cols = [0, 1, 2, 4][size]
    L = [45, 87, 135, 208][size]

    def pt(i, j):
        t = math.radians(a)
        return np.array(
            [
                x * k + i * math.cos(t) - j * math.sin(t),
                y * k + i * math.sin(t) + j * math.cos(t),
            ]
        )

    for i in range(-cols, cols + 1):
        m = L * r.uniform(0.65, 1.15)
        for t in range(2 if size > 0 else 1):

            def pos(j):
                offset = math.sin(j / 78 + i) * 14
                return pt(i * 52 + offset, j) if t == 0 else pt(j, i * 49 + offset)

            line(img, [pos(j) for j in np.linspace(-m, m, 16)], (143, 107, 74), 9)
            line(img, [pos(j) for j in np.linspace(-m, m, 16)], (252, 226, 171), 6)
            for j in range(-int(m), int(m), 18):
                if r.random() < 0.23:
                    continue
                p = (
                    pos(j)
                    + pt(
                        r.choice([-15, 14]) if not t else 0,
                        r.choice([-14, 15]) if t else 0,
                    )
                    - pt(0, 0)
                )
                if water[int(p[1]), int(p[0])] == 0:
                    house(p, a + 90 * t, r.randint(8, 15), r.randint(5, 9))
    house(pt(0, 0), a, 28, 14)
    house(pt(-3, 0), a + 90, 22, 10)
for y in range(0, N, 512):
    grain = rng.normal(0, 6, (512, N, 1)).astype("int16")
    img[y : y + 512] = np.clip(img[y : y + 512].astype("int16") + grain, 0, 255)
for z in range(4, -1, -1):
    for x in range(2**z):
        path = root / "public/atlas" / str(z) / str(x)
        path.mkdir(parents=True, exist_ok=True)
        for y in range(2**z):
            tile = img[y * 512 : y * 512 + 512, x * 512 : x * 512 + 512]
            cv.imwrite(
                str(path / f"{y}.webp"), tile[:, :, ::-1], [cv.IMWRITE_WEBP_QUALITY, 85]
            )
    if z == 2:
        cv.imwrite("../test.jpg", img[524:1524, 330:1730, ::-1])
    img = scale(img, len(img) // 2, cv.INTER_AREA)
