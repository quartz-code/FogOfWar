import json, math
from pathlib import Path
import numpy as np, cv2 as cv
from pyproj import Transformer


def test_georeference():
    site = json.loads(Path("site.json").read_text())
    t = Transformer.from_crs(4326, 32634, always_xy=True)
    for a, d in zip(site["bounds"], [-512, 512]):
        assert np.max(np.abs(np.array(t.transform(*a)) - site["anchor"] - d)) < 0.001


def test_edges():
    diffs = []
    for z in range(14, 18):
        for f in Path(f"public/tiles/{z}").glob("*/*.webp"):
            a = cv.imread(str(f)).astype(float)
            assert a.shape == (512, 512, 3)
            for j, g in enumerate(
                [
                    f.parent.parent / str(int(f.parent.name) + 1) / f.name,
                    f.with_name(str(int(f.stem) + 1) + ".webp"),
                ]
            ):
                if not g.exists():
                    continue
                b = cv.imread(str(g)).astype(float)
                x = a.swapaxes(0, j ^ 1)
                y = b.swapaxes(0, j ^ 1)
                rows = (x[-1].sum(1) > 0) & (y[0].sum(1) > 0)
                if rows.sum() < 100:
                    continue
                step = np.mean(abs(x[-1, rows] - y[0, rows]))
                near = np.mean(abs(x[-2, rows] - x[-1, rows]))
                diffs.append(step - near)
    assert diffs and np.median(diffs) < 4
    print(len(diffs), np.median(diffs), max(diffs))
