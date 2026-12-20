"""Check packed assets and actual object origins against the rendered terrain mesh."""

import bpy, sys, json
from pathlib import Path

out = Path(bpy.data.filepath)
images = [i for i in bpy.data.images if i.source == "FILE"]
bad = [i.name for i in images if not i.packed_file]
assert not bpy.data.libraries and not bad, bad
ground = bpy.data.objects.get("Escarpment")
deltas = []
for ob in bpy.data.objects:
    if ob.type != "MESH":
        continue
    assert ob.data and len(ob.data.polygons), ob.name
    if not ground or not ob.name.startswith(
        (
            "Farmhouse",
            "Barn",
            "Oak",
            "Birch",
            "Pine",
            "Spruce",
            "Aspen",
            "Alder",
            "Orchard",
            "Snag",
        )
    ):
        continue
    x, y, z = ob.location
    hit, point, _, _ = ground.ray_cast((x, y, 300), (0, 0, -1))
    if not hit:
        continue
    deltas.append(z - point.z)
report = dict(
    packed=len(images),
    origins=len(deltas),
    min=min(deltas, default=0),
    max=max(deltas, default=0),
)
print(out.name, report)
out.with_suffix(".audit.json").write_text(json.dumps(report))
if ground:
    assert deltas and min(deltas) > -2 and max(deltas) < 1
