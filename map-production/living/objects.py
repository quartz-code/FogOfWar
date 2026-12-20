import os
import bpy as b, numpy as np, math, random as r, os, time
from pathlib import Path

os.chdir(Path(__file__).resolve().parents[1])
import sys, json

key = sys.argv[-1]
out = Path(os.getenv("WORK", "work")) / key

r.seed(1944 + ord(key))
b.context.preferences.filepaths.save_version = 0
b.ops.wm.read_factory_settings(use_empty=True)
s = b.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = int(os.getenv("SAMPLES", "12"))
s.cycles.max_bounces = 2
s.cycles.use_denoising = False
s.render.resolution_x = s.render.resolution_y = int(os.getenv("SIZE", "2200"))
s.render.resolution_percentage = 100
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.world = b.data.worlds.new("Overcast")
s.world.use_nodes = True
s.world.node_tree.nodes.get("Background").inputs[0].default_value = (
    0.57,
    0.69,
    0.85,
    1,
)
s.world.node_tree.nodes.get("Background").inputs[1].default_value = 0.82
b.ops.object.light_add(type="SUN", rotation=(0.83, -0.65, -0.34))
sun = b.context.object
sun.data.energy = 4
sun.data.angle = 0.14
b.ops.object.camera_add(location=(0, 0, 500))
s.camera = b.context.object
s.camera.data.type = "ORTHO"
s.camera.data.ortho_scale = 1100
s.camera.data.clip_end = 1200


def mat(c, name="pigment", tex=None):
    m = b.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes
    link = m.node_tree.links.new
    bs = n.get("Principled BSDF")
    bs.inputs[0].default_value = (*c, 1)
    bs.inputs["Roughness"].default_value = 0.82
    if tex:
        a = n.new("ShaderNodeTexImage")
        a.image = b.data.images.load(str((out / (tex + ".png")).resolve()))
        uv = n.new("ShaderNodeTexCoord")
        link(uv.outputs["Generated"], a.inputs[0])
        link(a.outputs[0], bs.inputs[0])
        if tex == "land":
            mul = n.new("ShaderNodeVectorMath")
            mul.operation = "SCALE"
            mul.inputs["Scale"].default_value = 57
            link(uv.outputs["Generated"], mul.inputs[0])
            for ch in ["disp", "rough"]:
                im = n.new("ShaderNodeTexImage")
                im.image = b.data.images.load(
                    str(Path("assets/aerial_grass_rock_" + ch + "_1k.jpg").resolve())
                )
                im.image.colorspace_settings.name = "Non-Color"
                link(mul.outputs[0], im.inputs[0])
                if ch == "rough":
                    link(im.outputs[0], bs.inputs["Roughness"])
                else:
                    bump = n.new("ShaderNodeBump")
                    bump.inputs["Distance"].default_value = 0.12
                    link(im.outputs[0], bump.inputs["Height"])
                    link(bump.outputs[0], bs.inputs["Normal"])
        else:
            bs.inputs["Roughness"].default_value = 0.31
    return m


def mesh(name, v, f, m, indices=[]):
    g = b.data.meshes.new(name)
    g.from_pydata(v, [], f)
    for a in m:
        g.materials.append(a)
    if len(indices):
        g.polygons.foreach_set("material_index", np.int32(indices))
    return g


pending = []


def put(g, p=(0, 0, 0), angle=0, k=1):
    o = b.data.objects.new(g.name, g)
    pending.append(o)
    o.location = p
    o.rotation_euler.z = angle
    o.scale = (k, k, k)
    return o


timber = mat((0.102, 0.062, 0.032))


def face(points, i):
    j = len(v)
    v.extend(points)
    f.append(tuple(range(j, len(v))))
    idx.append(i)


def beam(p, q, w, i):
    a = np.array(p)
    d = np.array(q) - a
    u = np.cross(d, [0.1, 1, 0.1])
    u *= w / np.linalg.norm(u)
    t = np.cross(d, u)
    t *= w / np.linalg.norm(t)
    ring = [a + u, a + t, a - u, a - t]
    for j, b0 in enumerate(ring):
        c = ring[j - 1]
        face([c, b0, b0 + d, c + d], i)


def reset():
    global v, f, idx
    v = []
    f = []
    idx = []


def block(x, y, z0, a, d, h, j):
    ring = [
        np.array([x + i * a / 2, y + k * d / 2, z0])
        for i, k in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ]
    for i, q in enumerate(ring):
        p = ring[i - 1]
        face([p, q, q + [0, 0, h], p + [0, 0, h]], j)
    face([p + [0, 0, h] for p in ring], j)


stone = mat((0.33, 0.293, 0.21), "Limestone")
reed = mat((0.31, 0.21, 0.062), "Straw")
iron = mat((0.04, 0.037, 0.028), "Iron")
plaster = mat((0.64, 0.52, 0.33), "Lime")
brick = mat((0.32, 0.102, 0.049), "Brick")
wood = mat((0.24, 0.146, 0.071), "Board")
palette = [timber, stone, reed, iron, plaster, brick, wood]
# Mobile supply yard, illustrative 1940s forms. Alpha includes the contact shadow.
palette.extend(
    [
        mat((0.115, 0.137, 0.076) if key == "A" else (0.185, 0.18, 0.152), "Paint"),
        mat((0.29, 0.265, 0.166), "Canvas"),
        mat((0.72, 0.69, 0.52), "Linen"),
        mat((0.52, 0.04, 0.027), "Signal"),
    ]
)


def done(name, x, y, t):
    put(mesh(name, v, f, palette, idx), (x, y, 0), t)


def lorry(x, y, t, medical=False):
    reset()
    block(0, 0, 0.61, 6.1, 2.1, 0.37, 3)
    for a in [-1, 1]:
        for j in [-1.77, 1.98]:
            block(j, a, 0.04, 1.1, 0.49, 1.12, 3)
        block(2.2, a, 0.91, 1.74, 0.51, 0.23, 7)
    block(1.02, 0, 1.08, 1.48, 2.25, 1.24, 7)
    block(1.63, 0, 1.74, 0.28, 2.26, 0.52, 3)
    block(1, 0, 2.35, 1.49, 2.35, 0.15, 7)
    block(2.34, 0, 1, 1.32, 1.51, 0.74, 7)
    for a in [-1, 1]:
        beam((2.9, 0.7 * a, 1.4), (3.1, 0.7 * a, 1.4), 0.15, 9)
    block(-1.43, 0, 1, 3.54, 2.26, 0.66, 6)
    for i in range(6):
        beam((-3 + i * 0.63, -1.16, 1.2), (-3 + i * 0.63, -1.16, 1.92), 0.08, 0)
    if medical:
        block(-1.43, 0, 1.65, 3.54, 2.26, 1.15, 9)
        for a, d in [(1.5, 0.4), (0.4, 1.5)]:
            block(-1.43, 0, 2.81, a, d, 0.03, 10)
    else:
        for j in range(3):
            block(-2.51 + j * 0.94, 0, 1.67, 0.82, 1.59, 0.48, 0)
    done("Ambulance" if medical else "Lorry", x, y, t)


def tent(x, y, t):
    reset()
    block(0, 0, 0, 6.8, 4.7, 1.54, 8)
    for a in [-1, 1]:
        face(
            [
                (-3.52, 0, 3),
                (3.52, 0, 3),
                (3.52, 2.64 * a, 1.45),
                (-3.52, 2.64 * a, 1.45),
            ],
            8,
        )
        face([(a * 3.48, 0, 3), (a * 3.48, 2.64, 1.45), (a * 3.48, -2.64, 1.45)], 8)
        for xx in [-3.4, 0, 3.4]:
            beam((xx, 2.6 * a, 1.47), (xx, 3.72 * a, 0.1), 0.024, 0)
    beam((-3.52, 0, 3), (3.52, 0, 3), 0.08, 6)
    done("Canvas shelter", x, y, t)


if key == "A":
    tent(-9, 7, 0.21)
    tent(2, 9, 0.21)
    tent(10, 4, -1.4)
    lorry(-8, -5, 0.8, True)
    lorry(4, -9, -0.08)
else:
    tent(-9, 9, -0.14)
    lorry(-9, -7, 1.52)
    lorry(6, 5, -0.4)
    lorry(11, -5, -1.56)
for x, y in [(-9, 0), (1, 0), (0, 3), (-1, -10)]:
    reset()
    for i in range(4):
        block(i * 0.89, 0, 0, 0.79, 1.45, 0.89, 6)
        for k in [-0.27, 0.27]:
            block(i * 0.89 + k, 0, 0.88, 0.065, 1.5, 0.09, 3)
    done("Packing crates", x, y, r.uniform(-0.35, 0.35))
for item in pending:
    s.collection.objects.link(item)
b.ops.mesh.primitive_plane_add(size=70)
b.context.object.is_shadow_catcher = True
s.render.film_transparent = True
s.camera.data.ortho_scale = 42
s.render.resolution_x = s.render.resolution_y = 480
s.cycles.samples = 6
s.render.filepath = str((out / "presence.png").resolve())
b.ops.wm.save_as_mainfile(
    filepath=str((out / "presence.blend").resolve()), compress=True
)
b.ops.render.render(write_still=True)
