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
for sheet in ["P39", "P38"]:
    raster = QgsRasterLayer(str(root / "gis" / f"{sheet}.tif"), sheet)
    assert raster.isValid()
    p.addMapLayer(raster)
    p.layerTreeRoot().findLayer(raster.id()).setItemVisibilityChecked(False)
for name in ["boundary", "grid", "historical", "towns"]:
    layer = QgsVectorLayer(str(root / "gis" / f"{name}.geojson"), name, "ogr")
    assert layer.isValid()
    if name in ["grid", "boundary"]:
        symbol = layer.renderer().symbol().symbolLayer(0)
        from qgis.PyQt.QtCore import Qt

        symbol.setBrushStyle(Qt.NoBrush)
    p.addMapLayer(layer)
assert p.write(str(root / "gis/Living.qgz"))
p.clear()
app.exitQgis()
