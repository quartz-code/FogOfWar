import os, bpy as b, json, math
from pathlib import Path

out = Path(b.data.filepath).parent
s = b.context.scene
kind = os.getenv("SHOT", "overview")
size = int(os.getenv("SIZE", 4096))
s.render.resolution_x = s.render.resolution_y = size
s.cycles.samples = int(os.getenv("SAMPLES", 4))
s.camera.data.ortho_scale = 1024
if kind == "detail":
    s.camera.location = (*json.load(open(out / "plan.json"))["detail"], 500)
    s.camera.data.ortho_scale = 256
if kind == "angle":
    x, y = json.load(open(out / "plan.json"))["detail"]
    s.camera.location = (x, y - 310, 552)
    s.camera.rotation_euler = (0.601, 0, 0)
    s.camera.data.ortho_scale = 320
s.render.filepath = str(out / (kind + ".png"))
b.ops.render.render(write_still=True)
