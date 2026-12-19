from pathlib import Path
from qgis.core import (
    QgsApplication,
    QgsProject,
    QgsRasterLayer,
    QgsVectorLayer,
    QgsCoordinateReferenceSystem,
)

app = QgsApplication([], False)
app.setPrefixPath("/usr", True)
app.initQgis()
root = Path(__file__).resolve().parents[1]
p = QgsProject.instance()
p.setCrs(QgsCoordinateReferenceSystem("EPSG:32634"))
for file, name in [("Serock", "Ортоплан"), ("masks", "Рельеф и маски")]:
    layer = QgsRasterLayer(str(root / "render" / (file + ".tif")), name)
    assert layer.isValid()
    p.addMapLayer(layer)
    p.layerTreeRoot().findLayer(layer.id()).setItemVisibilityChecked(file == "Serock")
for kind, geom in [
    ("building", "Polygon"),
    ("field", "Polygon"),
    ("road", "LineString"),
    ("bank", "LineString"),
]:
    layer = QgsVectorLayer(
        str(root / "gis/site.geojson") + "|geometrytype=" + geom, kind, "ogr"
    )
    assert layer.isValid()
    layer.setSubsetString(f"kind = '{kind}'")
    p.addMapLayer(layer)
    print(kind, layer.featureCount())
    p.layerTreeRoot().findLayer(layer.id()).setItemVisibilityChecked(False)
assert p.write(str(root / "gis/Serock.qgz"))
p.clear()
app.exitQgis()
