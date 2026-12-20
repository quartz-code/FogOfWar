"""Optional untonemapped layers for post-production, using the packed scene."""

import bpy
import os
from pathlib import Path

s = bpy.context.scene
layer = s.view_layers[0]
for k in (
    "normal",
    "z",
    "ambient_occlusion",
    "diffuse_color",
    "diffuse_direct",
    "diffuse_indirect",
    "shadow",
):
    if hasattr(layer, "use_pass_" + k):
        setattr(layer, "use_pass_" + k, True)
layer.use_pass_ambient_occlusion = True
s.cycles.samples = int(os.getenv("PASS_SAMPLES", 4))
s.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
s.render.image_settings.color_depth = "16"
s.render.image_settings.exr_codec = "ZIP"
s.render.filepath = str(Path(bpy.data.filepath).with_name("layers.exr"))
bpy.ops.render.render(write_still=True)
