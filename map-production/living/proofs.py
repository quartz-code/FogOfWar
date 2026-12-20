"""Lossless render proofs. All crops come from the actual Blender cameras."""

from pathlib import Path
import cv2 as cv, numpy as np, os, json

cv.setNumThreads(1)
root = Path(__file__).resolve().parents[2]
src = root / "map-production" / os.getenv("WORK", "work")
out = root.parent / "views"
out.mkdir(exist_ok=True)


def save(file, im):
    assert cv.imwrite(str(out / (file + ".png")), im)


def link(file, name):
    target = out / (name + ".png")
    target.unlink(missing_ok=True)
    target.hardlink_to(file)


parts = {}
for i, k in enumerate("ABC"):
    s = src / k
    tag = ["soviet", "german", "frontline"][i]
    link(s / "overview.png", f"0{i + 2}_{tag}_area_overview")
    link(
        s / "detail.png",
        f"0{i + 5}_" + ("damaged" if i == 2 else tag) + "_village_closeup",
    )
    link(s / "angle.png", f"{i + 15}_blender_{tag}_scene")
    a = cv.imread(str(s / "overview.png"))
    im = cv.imread(str(s / "detail.png"))
    x0, y0 = json.load(open(s / "plan.json"))["detail"]
    for x, y, t, l, w, m, state, lot in np.load(s / "site.npz")["houses"]:
        if abs(x) + abs(y) > 910:
            continue
        ix = int(1024 + (x - x0) * 8)
        iy = int(1024 - (y - y0) * 8)
        if 112 < ix < 1936 and 112 < iy < 1936:
            parts[int(m)] = im[iy - 112 : iy + 112, ix - 112 : ix + 112].copy()
        elif int(m) not in parts:
            ix = int(2048 + x * 4)
            iy = int(2048 - y * 4)
            crop = a[iy - 112 : iy + 112, ix - 112 : ix + 112]
            if crop.shape == (224, 224, 3):
                parts[int(m)] = crop.copy()
    if k == "A":
        save("12_fields", a[180:1680, 110:1980])
        save("13_roads", im[370:1650, 290:1790])
    if k == "C":
        save("08_household_details", im[660:1520, 590:1450])
        save("10_forests", a[:1320, 2640:])
        save("11_river", a[2296:, 2396:])
        after = cv.resize(a, (2048, 2048), interpolation=cv.INTER_AREA)
        save("01_after_v011", after)
        save(
            "comparison", np.hstack([cv.imread(str(out / "00_before_v010.png")), after])
        )
print("proofs", sorted(parts))
save(
    "09_architecture_library",
    np.vstack([np.hstack([parts[i] for i in range(j, j + 7)]) for j in [0, 7]]),
)
save(
    "14_ground_materials",
    np.hstack(
        [cv.imread(str(src / k / "land.png"))[705:1810, 550:1170] for k in "ABC"]
    ),
)
