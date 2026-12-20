import geopandas as gp, json
from pathlib import Path
from shapely.geometry import Point, box
from shapely.ops import transform
from pyproj import Transformer

root = Path(__file__).parent
tr = Transformer.from_crs(4326, 32634, always_xy=True).transform
names = "Serock Wierzbica Karniewek Pobyłkowo_Małe Pobyłkowo_Duże Wola_Kiełpińska Dębe Izbica Zegrze Wieliszew Popowo Somianka".split()
points = [
    (21.0691, 52.51036),
    (21.07092, 52.54014),
    (21.12056, 52.59509),
    (21.03568, 52.55451),
    (21.01874, 52.55532),
    (20.99145, 52.49738),
    (20.92286, 52.49428),
    (20.94878, 52.49036),
    (21.03624, 52.46291),
    (20.96827, 52.4513),
    (21.18333, 52.53333),
    (21.29339, 52.56091),
]
data = [
    dict(
        name=n.replace("_", " "),
        geometry=Point(p),
        source="GeoNames PL CC BY 4.0",
        period="modern",
    )
    for n, p in zip(names, points)
]
data.append(
    dict(
        name="Klusek",
        geometry=Point(21.072, 52.5515),
        source="WIG P38 S32",
        period="1936 approximate",
    )
)
gp.GeoDataFrame(data, crs=4326).to_file(root / "towns.geojson")
area = transform(tr, box(20.88, 52.43, 21.294, 52.63).segmentize(0.002))
X, Y = tr(21.068, 52.498)
tiles = []
for i in range(-16, 17):
    for j in range(-10, 18):
        x, y = X + 1024 * i, Y + 1024 * j
        cell = box(x - 512, y - 512, x + 512, y + 512)
        if area.intersects(cell):
            tiles.append(
                dict(name=f"{i}/{j}", order=1 + abs(i) + abs(j), geometry=cell)
            )
gp.GeoDataFrame(tiles, crs=32634).to_crs(4326).to_file(root / "grid.geojson")
gp.GeoDataFrame(
    dict(
        name=["initial", "extended"],
        geometry=[box(20.88, 52.43, 21.28, 52.63), box(20.88, 52.43, 21.294, 52.63)],
    ),
    crs=4326,
).to_file(root / "boundary.geojson")
print(area.area / 1e6, len(tiles))
