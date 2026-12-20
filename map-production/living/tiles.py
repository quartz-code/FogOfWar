"""Warp orthographic images at true pixel centres. Detail feather is in metres."""

import os, math, json, sys
import cv2 as cv, numpy as np
from pathlib import Path
from pyproj import Transformer

root = Path(__file__).resolve().parents[2]
key = sys.argv[1]
src = root / "map-production" / os.getenv("WORK", "work") / key
dest = root / "public/landscape" / key
dest.mkdir(exist_ok=True, parents=True)
plan = json.load(open(src / "plan.json"))
X, Y = plan["anchor"]
cx, cy = plan["detail"]
T = Transformer.from_crs(3857, 32634, always_xy=True)
geo = Transformer.from_crs(32634, 4326, always_xy=True).transform
U, V = Transformer.from_crs(32634, 3857, always_xy=True).transform(X, Y)
R = 20037508.342789244
a = cv.imread(str(src / "overview.png"))
detail = cv.imread(str(src / "detail.png"))
height = np.load(src / "site.npz")["height"]
cv.imwrite(str(dest / "mask.png"), cv.imread(str(src / "mask.png")))
for z in [19] if os.getenv("ONLY_DETAIL") else range(14, 20):
    step = R * 2 / 2**z
    sigma = step / 512 * 0.61 * len(a) / 1024 * 0.46
    base = cv.GaussianBlur(a, (0, 0), sigma) if sigma > 0.57 else a
    half = 850
    if z == 19:
        if detail is None or len(detail) < 2048:
            continue
        U, V = Transformer.from_crs(32634, 3857, always_xy=True).transform(
            X + cx, Y + cy
        )
        half = 218
    v, u = np.mgrid[0:512, 0:512] + 0.5
    for i in range(
        math.floor((U + R - half) / step), math.floor((U + R + half) / step) + 1
    ):
        for j in range(
            math.floor((R - V - half) / step), math.floor((R - V + half) / step) + 1
        ):
            uu, vv = np.meshgrid(np.linspace(0, 512, 9), np.linspace(0, 512, 9))
            E, N = T.transform((i + uu / 512) * step - R, R - (j + vv / 512) * step)

            def interp(arr):
                row = np.linspace(0, 8, 512, endpoint=False) + 1 / 128
                s = row.astype(int)
                t = row - s
                grid = arr[:, s] * (1 - t) + arr[:, s + 1] * t
                return np.float32((grid[s, :].T * (1 - t) + grid[s + 1, :].T * t).T)

            e, n = interp(E - X), interp(N - Y)

            def sample(im, l, d, r):
                return cv.remap(
                    im,
                    (e - l) * r + len(im) / 2 - 0.5,
                    (d - n) * r + len(im) / 2 - 0.5,
                    cv.INTER_CUBIC,
                    borderMode=cv.BORDER_REFLECT,
                )

            tile = sample(base, 0, 0, len(a) / 1024)
            if z >= 17 and detail is not None:
                wt = np.clip((127 - np.maximum(abs(e - cx), abs(n - cy))) / 18, 0, 1)[
                    :, :, None
                ]
                if wt.max() > 0:
                    tile = np.uint8(
                        tile * (1 - wt) + sample(detail, cx, cy, len(detail) / 256) * wt
                    )
            path = dest / str(z) / str(i)
            path.mkdir(parents=True, exist_ok=True)
            cv.imwrite(str(path / f"{j}.webp"), tile, [cv.IMWRITE_WEBP_QUALITY, 91])
            if z == 15:
                m = cv.resize(
                    sample(height, 0, 0, 0.5), (256, 256), interpolation=cv.INTER_AREA
                )
                code = np.int32(100000 + m * 10)
                cv.imwrite(
                    str(path / f"{j}.png"),
                    np.uint8(
                        np.stack([code % 256, code // 256 % 256, code // 65536], 2)
                    ),
                )
