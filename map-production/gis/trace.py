from pathlib import Path
import cv2, numpy as np, rasterio, geopandas as gp
from shapely.geometry import LineString
from rasterio.transform import from_origin

root = Path(__file__).parent
records = []
for name, x0, y0, scale, lines in [
    (
        "P38",
        140,
        1025,
        118,
        [
            ("Klusek", [(661, 346), (716, 352), (762, 362)]),
            ("road", [(465, 200), (462, 262), (443, 312), (481, 356), (518, 390)]),
            ("road", [(206, 254), (362, 302), (443, 312), (560, 300), (760, 346)]),
            ("road", [(343, 752), (358, 915), (366, 1025)]),
            ("road", [(158, 951), (358, 915), (729, 873)]),
            (
                "Narew",
                [
                    (978, 30),
                    (917, 162),
                    (926, 297),
                    (852, 367),
                    (838, 551),
                    (845, 628),
                    (780, 669),
                    (820, 798),
                    (780, 945),
                    (771, 1025),
                ],
            ),
        ],
    ),
    (
        "P39",
        594,
        269,
        118,
        [
            ("road", [(1079, 269), (1038, 335), (990, 407), (941, 510)]),
            ("bank", [(1188, 269), (1180, 312), (1170, 349), (1151, 389), (1139, 474)]),
            ("bank", [(1255, 269), (1228, 325), (1210, 384), (1188, 502)]),
        ],
    ),
]:

    def pt(x, y):
        return (21 + (x - x0) / scale / 67.9, 52.5 + (y0 - y) / scale / 111.25)

    for k, line in lines:
        records.append(
            dict(kind=k, sheet=name, geometry=LineString([pt(*p) for p in line]))
        )
    im = cv2.imread(str(root / (name + ".jpg")))
    h, w = im.shape[:2]
    with rasterio.open(
        root / (name + ".tif"),
        "w",
        driver="GTiff",
        crs=4326,
        transform=from_origin(*pt(0, 0), 1 / (scale * 67.9), 1 / (scale * 111.25)),
        height=h,
        width=w,
        count=3,
        dtype="uint8",
        compress="deflate",
    ) as f:
        f.write(im[:, :, ::-1].transpose(2, 0, 1))
gp.GeoDataFrame(records, crs=4326).to_file(root / "historical.geojson")
