from pathlib import Path
import cv2 as cv, numpy as np, json, rasterio, math
from pyproj import Transformer
from rasterio.transform import from_origin

root = Path(__file__).resolve().parents[1]
s = json.loads((root / "site.json").read_text())
X, Y = s["anchor"]
T = Transformer.from_crs(3857, 32634, always_xy=True)
a = cv.imread(str(root / "map-production/render/orthographic.png"))
im = a[76:-76, 76:-76]
with rasterio.open(
    root / "map-production/render/Serock.tif",
    "w",
    driver="GTiff",
    crs=32634,
    width=2048,
    height=2048,
    count=3,
    dtype="uint8",
    transform=from_origin(X - 512, Y + 512, 0.5, 0.5),
) as f:
    f.write(im[:, :, ::-1].transpose(2, 0, 1))
screens = root / "docs/screens"
for name, t in zip(
    [
        "03_terrain_render",
        "04_village_closeup",
        "05_forest_closeup",
        "06_river_closeup",
    ],
    [im, im[480:1330, 310:1160], im[1150:1970, 960:1780], im[570:1390, 1228:]],
):
    cv.imwrite(str(screens / (name + ".png")), t)
R = 20037508.342789244
for z in range(14, 18):
    step = R * 2 / 2**z
    x, y = Transformer.from_crs(32634, 3857, always_xy=True).transform(X, Y)
    r = math.ceil(900 / step)
    base = cv.GaussianBlur(a, (0, 0), max(0.01, step / 1024))
    for i in range(int((x + R) / step) - r, int((x + R) / step) + r + 1):
        for j in range(int((R - y) / step) - r, int((R - y) / step) + r + 1):
            v, u = np.mgrid[0:512, 0:512] + 0.5
            e, n = T.transform((i + u / 512) * step - R, R - (j + v / 512) * step)
            rgba = cv.remap(
                base,
                np.float32((e - X + 550) * 2),
                np.float32((550 + Y - n) * 2),
                cv.INTER_CUBIC,
            )
            path = root / "public/tiles" / str(z) / str(i)
            path.mkdir(parents=True, exist_ok=True)
            cv.imwrite(str(path / f"{j}.webp"), rgba, [cv.IMWRITE_WEBP_QUALITY, 94])
# Terrain-RGB auxiliary tiles. Same pixel-centre convention as the beauty pass.
with rasterio.open(root / "map-production/render/masks.tif") as src:
    height = src.read(1)
step = 2 * R / 32768
for i in range(int((x + R) / step) - 2, int((x + R) / step) + 3):
    for j in range(int((R - y) / step) - 2, int((R - y) / step) + 3):
        v, u = np.mgrid[0:256, 0:256] + 0.5
        e, n = T.transform((i + u / 256) * step - R, R - (j + v / 256) * step)
        h = cv.remap(
            height,
            np.float32((e - X + 550) * 2),
            np.float32((550 + Y - n) * 2),
            cv.INTER_LINEAR,
            borderMode=cv.BORDER_REPLICATE,
        )
        code = np.int32(100000 + h * 10)
        path = root / "public/height/15" / str(i)
        path.mkdir(parents=True, exist_ok=True)
        cv.imwrite(
            str(path / f"{j}.png"),
            np.uint8(np.stack([code % 256, code // 256 % 256, code // 65536], 2)),
        )
