import bpy as b, numpy as np, math, random as r, os, time
from pathlib import Path

os.chdir(Path(__file__).resolve().parents[1])
import sys, json

key = sys.argv[-1]
out = Path(os.getenv("WORK", "work")) / key
plan = json.load(open(out / "plan.json"))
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


data = np.load(out / "site.npz")
h = data["height"]


def z(x, y):
    return h[min(549, int((550 - y) / 2)), min(549, int((x + 550) / 2))]


ys, xs = np.indices(h.shape)
ids = np.arange(h.size).reshape(h.shape)[:-1, :-1].flatten()
g = mesh(
    "Escarpment",
    np.stack([xs * 2 - 550, 550 - ys * 2, h], 2).reshape(-1, 3).tolist(),
    (ids[:, None] + [0, 550, 551, 1]).tolist(),
    [mat((1, 1, 1), "Soil", "land")],
)
g.polygons.foreach_set("use_smooth", np.ones(len(ids), bool))
put(g)
if key == "C":
    put(
        mesh(
            "Narew",
            [(-550, -550, 73), (550, -550, 73), (550, 550, 73), (-550, 550, 73)],
            [(0, 1, 2, 3)],
            [mat((0, 0, 0), "Channel", "river")],
        )
    )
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


trees = []
for variant in range(48):
    species = variant % 8
    green = species in [2, 3]
    col = (
        np.array(
            r.choice(
                [
                    (0.37, 0.19, 0.035),
                    (0.26, 0.26, 0.06),
                    (0.47, 0.32, 0.052),
                    (0.32, 0.107, 0.026),
                    (0.16, 0.18, 0.046),
                ]
            )
        )
        if not green
        else np.array([0.037, 0.091, 0.044])
    )
    v = []
    f = []
    idx = []
    beam([0, 0, 0], [0.1, 0, 13], 0.27, 0)
    for j in range(40):
        a = j * 2.4
        level = j / 40
        rad = (1 - level) * 3.3 if green else 4 * math.sin(1.05 + level * 2)
        rad *= r.uniform(0.45, 1.1)
        p = np.array(
            [
                rad * math.sin(a),
                rad * math.cos(a),
                4 + level * 12 if green else 7 + level * 7,
            ]
        )
        beam((0, 0, p[2] - 2), p, 0.084, 0)
        p[2] *= [1, 1.3, 1.18, 1.25, 1.25, 0.78, 0.57, 0.99][species]
        p[:2] *= [1.29, 0.75, 1.12, 0.87, 0.61, 0.92, 0.79, 0.9][species]
        for k in range([31, 17, 26, 34, 19, 21, 17, 2][species]):
            center = p + np.array(
                [r.gauss(0, 0.66), r.gauss(0, 0.69), r.gauss(0, 0.73)]
            )
            face(
                [
                    center
                    + [
                        r.uniform(-0.91, 0.91),
                        r.uniform(-0.91, 0.91),
                        r.uniform(-0.91, 0.91),
                    ]
                    for l in range(3)
                ],
                r.randint(1, 4),
            )
    trees.append(
        mesh(
            ["Oak", "Birch", "Pine", "Spruce", "Aspen", "Alder", "Orchard", "Snag"][
                species
            ],
            v,
            f,
            [timber] + [mat(col * t) for t in [0.5, 0.86, 1.23, 1.55]],
            idx,
        )
    )
mask = data["trees"]
trunks = []
for i in range(14200):
    x, y = r.uniform(-544, 544), r.uniform(-544, 544)
    ix = int((550 - y) / 1.5), int((550 + x) / 1.5)
    m = mask[ix]
    if m < r.random():
        continue
    wet = data["wet"][ix]
    sp = r.choice(
        [5, 1, 5, 4]
        if wet > 0.62 or data["marsh"][ix] > 0.1
        else [0, 0, 1, 1, 2, 2, 3, 4, 6]
    )
    if r.random() < (0.065 if key == "C" else 0.016):
        sp = 7
    k = r.uniform(0.48, 1.27) if m > 0.58 else r.uniform(0.17, 0.79)
    put(trees[sp + r.randrange(6) * 8], (x, y, z(x, y) - 0.48), r.random() * 6.28, k)
    trunks.append([x, y, float(z(x, y)), k])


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
roofs = []
for c in [
    (0.275, 0.083, 0.045),
    (0.185, 0.14, 0.093),
    (0.31, 0.22, 0.11),
    (0.155, 0.157, 0.147),
    (0.39, 0.141, 0.064),
    (0.092, 0.077, 0.063),
    (0.24, 0.26, 0.24),
    (0.48, 0.316, 0.145),
]:
    roofs.append([mat(tuple(np.array(c) * s), "Roof") for s in [0.62, 0.86, 1, 1.16]])


def wing(x, y, L, W, H, hip, damage, wall, rot=False):
    def q(a, d, c):
        return np.array([x - d if rot else x + a, y + a if rot else y + d, c])

    A = L / 2 + 0.46
    D = W / 2 + 0.41
    Z = H + W * 0.36
    block(x, y, -1, W if rot else L, L if rot else W, H + 1, wall)
    for sign in [-1, 1]:
        face(
            [q(sign * A, -D, H), q(sign * A, D, H), q(sign * (A - hip), 0, Z)],
            wall if hip == 0 else 8,
        )
        for m in np.arange(-L / 2 + 1.4, L / 2 - 0.6, 2.7):
            beam(q(m, sign * W / 2, 1), q(m, sign * W / 2, 2.2), 0.59, 3)
        for i in range(19):
            u = i / 19
            v1 = (i + 1) / 19

            def strip(u, t):
                return q(
                    (A - hip * t) * (2 * u - 1), sign * D * (1 - t), H + (Z - H) * t
                )

            if damage and 0.21 < u < 0.71:
                beam(strip(u, 0), strip(u, r.uniform(0.36, 1)), 0.064, 3)
                if r.random() < 0.66:
                    continue
            for j in range(7):
                t = j / 7
                end = (j + 1) / 7
                face(
                    [strip(u, t), strip(v1, t), strip(v1, end), strip(u, end)],
                    r.choice([8, 9, 9, 9, 10]) if not damage else r.choice([3, 7, 8]),
                )
            if i % 2 == 0:
                beam(strip(u, 0), strip(u, 1), 0.035, 7)
        beam(q(-A, sign * D, H), q(A, sign * D, H), 0.1, 0)
    beam(q(-A + hip, 0, Z), q(A - hip, 0, Z), 0.146, 7)
    if H >= 3:
        for m in [-L * 0.22, L * 0.22] if L > 13 else [-L * 0.19]:
            p = q(m, 0.9, H)
            block(*p, 0.79, 0.72, Z - H + 1, 5)
            block(*q(m, 0.9, Z + 0.85), 1, 0.86, 0.24, 1)


for x, y, t, L, W, model, state, lot in data["houses"]:
    reset()
    j = int(model)
    damage = state == 5 and (j < 8 or lot % 2)
    hip = [0, 1.4, 0, 2.5, 3, 0.8, 0, 2, 0, 1.1, 0, 2, 0, 0][j]
    wall = [6, 0, 4, 5, 4, 1, 6, 5, 0, 6, 0, 5, 6, 0][j]
    wing(
        0,
        0,
        L,
        W,
        3.55 if j in [3, 4, 7] else 3.08 if j < 8 else 2.67,
        hip,
        damage,
        wall,
    )
    if j in [2, 3, 5, 7, 10]:
        wing(-L * 0.18, W / 2, 4.7, 3.5, 2.48, 1 if j == 3 else 0, False, wall, True)
    if j in [0, 4, 6]:
        wing(1, -W * 0.48, 2.8, 2.5, 2.37, 0, False, 6, True)
    if damage:
        for m in range(90):
            block(
                r.uniform(-L / 2, L / 2),
                r.uniform(-W, W),
                -0.2,
                0.56,
                0.52,
                r.uniform(0.3, 0.98),
                r.choice([1, 3, 5]),
            )
    col = (j + int(lot) // 5) % 8
    put(
        mesh(
            ("Farmhouse" if j < 8 else "Barn") + str(j), v, f, palette + roofs[col], idx
        ),
        (x, y, z(x, y)),
        math.radians(t),
    )
reset()
for line in plan["fences"]:
    for p, q in zip(line, line[1:]):
        prev = None
        for x, y in np.linspace(p, q, int(math.dist(p, q) / 2) + 1):
            a = np.array([x, y, z(x, y)])
            beam(a - [0, 0, 0.4], a + [0, 0, 1.55], 0.15, 0)
            if prev is not None and r.random() > 0.065:
                for k in [0.47, 1.16]:
                    beam(prev + [0, 0, k], a + [0, 0, k], 0.107, 6)
            prev = a
put(mesh("Gates and rails", v, f, palette, idx))


def hoop(x, y, H, R, col, vertical=False):
    def point(t):
        return [
            x + math.sin(t) * R,
            y if vertical else y + math.cos(t) * R,
            H + math.cos(t) * R if vertical else H,
        ]

    for t in range(12):
        beam(point(t * math.pi / 6), point((t + 1) * math.pi / 6), 0.108, col)


for x, y, t, kind in plan["props"]:
    if kind == "apple":
        put(r.choice(trees[6::8]), (x, y, z(x, y) - 0.27), t, 0.39)
        continue
    reset()
    if kind == "well":
        for k in range(7):
            hoop(0, 0, k * 0.135, 0.88, 1)
        for a in [-1, 1]:
            beam((a, 0, -0.3), (a, 0, 2.66), 0.12, 0)
            face(
                [(-1.35, a, 2.24), (1.35, a, 2.24), (1.35, 0, 2.96), (-1.35, 0, 2.96)],
                6,
            )
    elif kind == "cart":
        block(0, 0, 0.7, 2.8, 1.3, 0.19, 6)
        for a in [-1, 1]:
            block(0, 0.63 * a, 0.86, 2.8, 0.12, 0.64, 0)
            hoop(0, 0.83 * a, 0.72, 0.68, 3, True)
            beam((1, 0.52 * a, 0.8), (3, 0.54 * a, 0.28), 0.08, 0)
    elif kind == "wood":
        for m in range(27):
            beam(
                (-2, m % 6 * 0.25, m // 6 * 0.28),
                (r.uniform(1, 2), m % 6 * 0.25, m // 6 * 0.28),
                0.2,
                6,
            )
    else:
        for m in range(110):
            a = m * 2.4
            R = r.uniform(1.7, 2.54)
            beam(
                (R * math.cos(a), R * math.sin(a), 0),
                (0.38 * math.cos(a), 0.38 * math.sin(a), r.uniform(3.2, 4.2)),
                0.24,
                r.choice([2, 2, 6]),
            )
    put(mesh(kind, v, f, palette, idx), (x, y, z(x, y)), math.radians(t))
if key == "C":
    reset()
    for i in range(49000):
        x, y = r.uniform(100, 543), r.uniform(-543, 543)
        if data["marsh"][int((550 - y) / 1.5), int((550 + x) / 1.5)] < r.random():
            continue
        for j in range(5):
            a = r.uniform(-1, 1)
            u = r.uniform(-1, 1)
            face(
                [
                    (x + a, y + u, z(x, y) - 0.4),
                    (x + a + 0.24, y + u, z(x, y)),
                    (x + a + 0.22, y + u + 0.3, z(x, y) + r.uniform(1, 2)),
                ],
                r.choice([0, 2, 2, 6]),
            )
    put(mesh("Reeds", v, f, palette, idx))
for item in pending:
    s.collection.objects.link(item)
json.dump(
    dict(
        objects=len(b.data.objects),
        materials=len(b.data.materials),
        meshes=len(b.data.meshes),
        trees=len(trunks),
    ),
    open(out / "stats.json", "w"),
)
np.save(out / "trees.npy", trunks)
b.ops.file.pack_all()
b.ops.wm.save_as_mainfile(
    filepath=str((out / (key + ".blend")).resolve()), compress=True
)
