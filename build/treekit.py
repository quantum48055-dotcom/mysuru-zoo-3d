"""Plant prototypes (loop 32). Each kind has a few seeded variants; every plant in the scene is an instance of one,
scaled to its own height and radius and turned about Z (scripts/optimize.mjs turns them into GPU instances).

A crown is a dark lumpy core (displaced spheres, one per lobe) wearing leaf cards: small quads from the leaf atlas
(textures.leaf_atlas) that break up the silhouette. Card and core normals point out from the crown's middle, so the crown
shades as one soft volume. lite=True (phone build) uses coarser cores and few or no cards.
Prototypes are 1 m high with a 1 m crown radius for lathe-like kinds; instances scale by (r, r, h).
"""
import math
import random
import zlib

import bmesh
import bpy
from mathutils import Matrix, Vector

import terrain

# (dark, light) linear greens per variant: hue differs between variants, value within one
TINTS = {
    "round": (((0.050, 0.120, 0.022), (0.150, 0.270, 0.050)), ((0.075, 0.130, 0.020), (0.210, 0.300, 0.050)),
              ((0.034, 0.098, 0.030), (0.105, 0.230, 0.062)), ((0.085, 0.118, 0.026), (0.225, 0.262, 0.066))),
    "wide": (((0.055, 0.115, 0.022), (0.170, 0.270, 0.055)), ((0.070, 0.120, 0.020), (0.215, 0.290, 0.050)),
             ((0.045, 0.108, 0.030), (0.140, 0.245, 0.070))),
    "column": (((0.024, 0.078, 0.022), (0.085, 0.190, 0.045)), ((0.032, 0.088, 0.020), (0.110, 0.210, 0.045))),
    "bamboo": (((0.090, 0.125, 0.022), (0.260, 0.300, 0.060)), ((0.075, 0.120, 0.025), (0.220, 0.290, 0.065))),
    "palm": (((0.065, 0.115, 0.022), (0.190, 0.260, 0.055)), ((0.080, 0.118, 0.020), (0.230, 0.265, 0.050))),
    "shrub": (((0.040, 0.105, 0.022), (0.130, 0.240, 0.050)), ((0.065, 0.110, 0.020), (0.190, 0.250, 0.050)),
              ((0.034, 0.090, 0.034), (0.110, 0.205, 0.075))),
    "bloom": (((0.150, 0.030, 0.050), (0.560, 0.070, 0.190)), ((0.170, 0.055, 0.020), (0.640, 0.230, 0.050))),
}
BARK = {"round": (0.20, 0.145, 0.10), "wide": (0.17, 0.125, 0.09), "column": (0.21, 0.17, 0.13), "palm": (0.30, 0.25, 0.19)}
# atlas cells (u0, v0, u1, v1): see textures.leaf_atlas
CELL = {"broad": (0.0, 0.5, 0.5, 1.0), "fine": (0.5, 0.5, 1.0, 1.0), "narrow": (0.0, 0.0, 0.5, 0.5),
        "solid": (0.5, 0.25, 1.0, 0.5), "bark": (0.5, 0.0, 1.0, 0.25)}
LEAF_CELL = {"round": "broad", "wide": "fine", "column": "narrow", "bamboo": "narrow", "shrub": "fine", "bloom": "fine"}


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def cell_uv(cell, u, v):
    u0, v0, u1, v1 = CELL[cell]
    m = 0.004
    return (u0 + m + (u1 - u0 - 2 * m) * u, v0 + m + (v1 - v0 - 2 * m) * v)


def new_part():
    """Accumulator: vertices, faces (index tuples), per-corner uv, colour and normal."""
    return {"v": [], "f": [], "uv": [], "c": [], "n": []}


def add_face(part, pts, uvs, cols, nrms):
    k = len(part["v"])
    part["v"] += [tuple(p) for p in pts]
    part["f"].append(tuple(range(k, k + len(pts))))
    part["uv"] += uvs
    part["c"] += cols
    part["n"] += [tuple(n) for n in nrms]


def sphere(level):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=level, radius=1.0)
    out = [v.co.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return out


def shade(tint, z01, out01, jitter):
    """Leaf colour: darker low and inside, lighter at the top; jitter moves it along the variant's range."""
    c = lerp(tint[0], tint[1], 0.15 + 0.60 * z01 + 0.25 * out01 + jitter)
    ao = 0.55 + 0.45 * min(1.0, 0.35 + z01)
    return tuple(min(1.0, x * ao) for x in c) + (1.0,)


CORE_DARK = 0.26        # loop 44: the solid core sits in the shade of the leaf cards


def lobe(part, rng, c, r, mid, zr, tint, level, bump=0.16):
    """One displaced sphere of the core. c centre, r = (rx, ry, rz), mid crown middle, zr = (z low, z high)."""
    vs, fs = sphere(level)
    seed = rng.randint(0, 9999)
    pts = []
    for v in vs:
        n = terrain.value_noise(v.x * 1.7 + 9.1 * v.z, v.y * 1.7 - 5.3 * v.z, 1.0, seed)
        k = 1.0 + bump * n
        pts.append(Vector((c[0] + v.x * r[0] * k, c[1] + v.y * r[1] * k, c[2] + v.z * r[2] * k)))
    jit = rng.uniform(-0.12, 0.12)
    for f in fs:
        p = [pts[i] for i in f]
        uv = [cell_uv("solid", 0.5 + 0.49 * math.sin(2.4 * vs[i].x + 1.3 * vs[i].y), 0.5 + 0.49 * math.sin(2.1 * vs[i].z + 0.9 * vs[i].y)) for i in f]
        nrm = [((q - mid).normalized() * 0.6 + vs[i] * 0.4).normalized() for q, i in zip(p, f)]
        col = [shade(tint, (q.z - zr[0]) / (zr[1] - zr[0]), 0.0, jit - CORE_DARK) for q in p]
        add_face(part, p, uv, col, nrm)


def card(part, rng, p, n, size, mid, zr, tint, cell, tall=1.0, down=False):
    """A leaf-cluster quad at p facing roughly n."""
    n = (n + Vector((rng.uniform(-.75, .75), rng.uniform(-.75, .75), rng.uniform(-.4, .6)))).normalized()
    side = n.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 0.05 else Vector((1, 0, 0))
    up = side.cross(n).normalized()
    a = rng.uniform(-0.35, 0.35) if down else rng.uniform(0, 2 * math.pi)
    side, up = side * math.cos(a) + up * math.sin(a), up * math.cos(a) - side * math.sin(a)
    q = [p - side * size - up * size * tall, p + side * size - up * size * tall, p + side * size + up * size * tall, p - side * size + up * size * tall]
    flip = rng.random() < 0.5
    uv = [cell_uv(cell, (1 - u) if flip else u, v) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]
    if (q[1] - q[0]).cross(q[2] - q[0]).dot(n) < 0:
        q, uv = q[::-1], uv[::-1]
    jit = rng.uniform(-0.22, 0.26)
    col = [shade(tint, (v.z - zr[0]) / (zr[1] - zr[0]), 1.0, jit) for v in q]
    nrm = [((v - mid).normalized() * 0.8 + n * 0.35).normalized() for v in q]
    add_face(part, q, uv, col, nrm)


def tube(part, pts, radii, color, segments=6, cell="bark"):
    """Tapered tube through pts (trunks, branches, culms)."""
    rings = []
    for k, p in enumerate(pts):
        t = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        a = t.cross(Vector((0.3, 0.9, 0.1))).normalized()
        b = t.cross(a)
        rings.append([(p + (a * math.cos(2 * math.pi * i / segments) + b * math.sin(2 * math.pi * i / segments)) * radii[k],
                       a * math.cos(2 * math.pi * i / segments) + b * math.sin(2 * math.pi * i / segments)) for i in range(segments)])
    for k in range(len(rings) - 1):
        for i in range(segments):
            j = (i + 1) % segments
            quad = [rings[k][i], rings[k + 1][i], rings[k + 1][j], rings[k][j]]
            if (quad[1][0] - quad[0][0]).cross(quad[2][0] - quad[0][0]).dot(quad[0][1]) < 0:
                quad = quad[::-1]
            v = k / (len(rings) - 1)
            uv = [cell_uv(cell, (i + d) / segments, min(1.0, (k + e) / (len(rings) - 1))) for d, e in ((0, 0), (0, 1), (1, 1), (1, 0))]
            dark = 0.75 + 0.35 * v
            add_face(part, [q[0] for q in quad], uv, [tuple(c * dark for c in color) + (1.0,)] * 4, [q[1] for q in quad])


def lobes_for(kind, rng):
    """[(centre, (rx, ry, rz))] in the unit plant: crown radius 1, height 1."""
    out = []
    if kind == "round":
        out.append(((0, 0, 0.64), (0.70, 0.70, 0.25)))
        turn = rng.uniform(0, 6.28)
        for k in range(6):
            a = turn + k * 1.047 + rng.uniform(-0.3, 0.3)
            d, s = rng.uniform(0.42, 0.58), rng.uniform(0.40, 0.52)
            out.append(((d * math.cos(a), d * math.sin(a), rng.uniform(0.50, 0.72)), (s, s, s * 0.36)))
        out.append(((rng.uniform(-.2, .2), rng.uniform(-.2, .2), 0.83), (0.44, 0.44, 0.16)))
    elif kind == "wide":
        out.append(((0, 0, 0.76), (0.62, 0.62, 0.17)))
        turn = rng.uniform(0, 6.28)
        for k in range(7):
            a = turn + k * 0.898 + rng.uniform(-0.25, 0.25)
            d, s = rng.uniform(0.52, 0.66), rng.uniform(0.33, 0.42)
            out.append(((d * math.cos(a), d * math.sin(a), rng.uniform(0.64, 0.80)), (s, s, s * 0.34)))
        out.append(((rng.uniform(-.25, .25), rng.uniform(-.25, .25), 0.88), (0.40, 0.40, 0.11)))
    elif kind == "column":
        for k, (z, s, hz) in enumerate(((0.20, 0.80, 0.13), (0.36, 0.92, 0.14), (0.53, 0.78, 0.14), (0.70, 0.56, 0.13), (0.86, 0.32, 0.13))):
            out.append(((rng.uniform(-.08, .08), rng.uniform(-.08, .08), z), (s, s, hz)))
    elif kind == "bamboo":
        turn = rng.uniform(0, 6.28)
        for k in range(6):
            a = turn + k * 1.047 + rng.uniform(-0.3, 0.3)
            d, s = rng.uniform(0.35, 0.65), rng.uniform(0.26, 0.38)
            out.append(((d * math.cos(a), d * math.sin(a), rng.uniform(0.52, 0.74)), (s, s, rng.uniform(0.16, 0.24))))
        out.append(((0, 0, 0.80), (0.30, 0.30, 0.18)))
    else:                                       # shrubs: low mound touching the ground
        out.append(((0, 0, 0.38), (0.72, 0.72, 0.50)))
        turn = rng.uniform(0, 6.28)
        for k in range(3):
            a = turn + k * 2.09 + rng.uniform(-0.4, 0.4)
            out.append(((0.45 * math.cos(a), 0.45 * math.sin(a), rng.uniform(0.28, 0.42)), (0.5, 0.5, rng.uniform(0.34, 0.5))))
    return out


CARDS = {"round": (148, 0.255), "wide": (155, 0.225), "column": (140, 0.25), "bamboo": (110, 0.26), "shrub": (26, 0.36), "bloom": (30, 0.34)}
ASPECT = {"round": 3.1, "wide": 2.0, "column": 5.9, "bamboo": 3.4, "shrub": 0.75, "bloom": 0.75}   # typical h / r


def crown_plant(kind, rng, tint, lite):
    part, lobes = new_part(), lobes_for(kind, rng)
    if lite:
        lobes = lobes[:2 if kind in ("shrub", "bloom") else 6]
    zr = (min(c[2] - r[2] for c, r in lobes), max(c[2] + r[2] for c, r in lobes))
    asp = ASPECT[kind]
    # work in even proportions (z times asp) so cards stay square; to_mesh squashes back to unit height
    mid = Vector((0, 0, (zr[0] + 0.35 * (zr[1] - zr[0])) * asp))
    real = [(Vector((c[0], c[1], c[2] * asp)), (r[0], r[1], r[2] * asp)) for c, r in lobes]
    zz = (zr[0] * asp, zr[1] * asp)
    low = kind in ("shrub", "bloom")
    for c, r in real:
        lobe(part, rng, c, [v * (1.0 if lite else 0.95 if low else 0.86) for v in r], mid, zz, tint, 1)
    n_cards, size = CARDS[kind]
    n_cards = 0 if lite and low else n_cards // 12 if lite else n_cards
    size *= 1.35 if lite else 1.0
    got = 0
    for _ in range(n_cards * 12):
        if got >= n_cards:
            break
        c, r = real[rng.randrange(len(real))]
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0.25, 1))).normalized()
        p = c + Vector((d.x * r[0], d.y * r[1], d.z * r[2]))
        if any(((p.x - o.x) / q[0]) ** 2 + ((p.y - o.y) / q[1]) ** 2 + ((p.z - o.z) / q[2]) ** 2 < 0.86 for o, q in real) or p.z < 0.06 * asp:
            continue
        n = Vector((d.x / r[0], d.y / r[1], d.z / r[2])).normalized()
        card(part, rng, p, n, size * rng.uniform(0.75, 1.25), mid, zz, tint, LEAF_CELL[kind], tall=1.5 if kind in ("column", "bamboo") else 1.0,
             down=kind in ("column", "bamboo"))
        got += 1
    if kind in BARK:
        segs = 5 if lite else 7
        lean = Vector((rng.uniform(-.05, .05), rng.uniform(-.05, .05), 0))
        top = {"round": 0.55, "wide": 0.62, "column": 0.25}[kind] * asp
        w = {"round": 0.105, "wide": 0.085, "column": 0.15}[kind]
        tube(part, [Vector((0, 0, -0.10)), Vector((0, 0, 0.06 * asp)) + lean, Vector((0, 0, top * 0.6)) + lean * 2, Vector((0, 0, top)) + lean],
             [w * 1.7, w * 1.05, w * 0.85, w * 0.5], BARK[kind], segs)
        if kind != "column" and not lite:
            for c, _ in real[1:6]:
                start = Vector((0, 0, top * rng.uniform(0.62, 0.85))) + lean * 2
                tube(part, [start, start.lerp(c, 0.5) + Vector((0, 0, -0.04)), start.lerp(c, 0.9)], [w * 0.5, w * 0.36, w * 0.2], BARK[kind], 4)
    if kind == "bamboo":
        for _ in range(4 if lite else 12):
            a, d = rng.uniform(0, 6.28), rng.uniform(0.05, 0.42)
            b = Vector((d * math.cos(a), d * math.sin(a), -0.1))
            tip = Vector((b.x * 1.9, b.y * 1.9, rng.uniform(0.62, 0.8) * asp))
            tube(part, [b, b.lerp(tip, 0.5) + Vector((-b.x, -b.y, 0)) * 0.15, tip], [0.040, 0.034, 0.018], (0.20, 0.25, 0.07), 3)
    return part, Matrix.Diagonal((1, 1, 1 / asp))


def palm_plant(rng, tint, lite):
    """Coconut palm: ringed leaning trunk and 11 feathered fronds (folded strips with the narrow-leaf cell on both sides)."""
    part, asp = new_part(), 3.2
    a0, lean = rng.uniform(0, 6.28), rng.uniform(0.10, 0.34)
    pts = [Vector((math.cos(a0) * lean * t * t, math.sin(a0) * lean * t * t, -0.1 + (0.93 * asp + 0.1) * t)) for t in (0, 0.25, 0.5, 0.75, 1.0)]
    tube(part, pts, [0.10, 0.068, 0.058, 0.052, 0.046], BARK["palm"], 5 if lite else 7)
    top, turn = pts[-1], rng.uniform(0, 6.28)
    fronds = 7 if lite else 12
    for n in range(fronds):
        a = turn + 2 * math.pi * n / fronds + rng.uniform(-0.2, 0.2)
        out, length = Vector((math.cos(a), math.sin(a), 0)), rng.uniform(0.85, 1.1)
        side = Vector((-out.y, out.x, 0))
        rise, droop, jit = rng.uniform(0.25, 0.8), rng.uniform(0.75, 1.15), rng.uniform(-0.2, 0.2)
        us = (0.0, 0.5, 1.0) if lite else (0.0, 0.25, 0.5, 0.75, 1.0)
        ridge = [top + out * length * u + Vector((0, 0, length * (rise * u - droop * u * u))) for u in us]
        for k in range(len(us) - 1):
            for s in (1, -1):
                w0, w1 = 0.20 * (1 - 0.35 * us[k]), 0.20 * (1 - 0.35 * us[k + 1])
                drop = Vector((0, 0, -0.10))
                q = [ridge[k], ridge[k + 1], ridge[k + 1] + side * s * w1 + drop, ridge[k] + side * s * w0 + drop]
                uv = [cell_uv("narrow", u, v) for u, v in ((us[k], 0.98), (us[k + 1], 0.98), (us[k + 1], 0.30), (us[k], 0.30))]
                nrm = Vector((side.x * s * 0.35, side.y * s * 0.35, 1)).normalized()
                if (q[1] - q[0]).cross(q[2] - q[0]).z < 0:
                    q, uv = q[::-1], uv[::-1]
                col = [shade(tint, 0.65 - 0.3 * us[k], 0.8, jit)] * 4
                add_face(part, q, uv, col, [nrm] * 4)
    return part, Matrix.Diagonal((1, 1, 1 / asp))


def far_plant(rng, tint):
    """Coarse tree for the surroundings: three lobes and a stub of a trunk, about 70 triangles."""
    part, asp = new_part(), 2.4
    zz, mid = (0.30 * asp, 0.98 * asp), Vector((0, 0, 0.5 * asp))
    turn = rng.uniform(0, 6.28)
    for k in range(3):
        a = turn + k * 2.09
        lobe(part, rng, Vector((0.36 * math.cos(a), 0.36 * math.sin(a), rng.uniform(0.50, 0.70) * asp)), [0.66, 0.66, 0.31 * asp], mid, zz, tint, 1, bump=0.24)
    tube(part, [Vector((0, 0, -0.1)), Vector((0, 0, 0.5 * asp))], [0.13, 0.08], BARK["wide"], 4)
    return part, Matrix.Diagonal((1, 1, 1 / asp))


def to_mesh(name, part, scale, mat, lift_colour):
    """Part -> mesh with custom corner normals, UVs and "Col" (normals are kept through the squash to unit height)."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(scale @ Vector(v)) for v in part["v"]], [], part["f"])
    mesh.materials.append(mat)
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for uv in part["uv"] for c in uv])
    col = mesh.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    col.data.foreach_set("color", [min(1.0, c * g) for rgba in part["c"] for c, g in zip(rgba, (*lift_colour, 1.0))])
    for p in mesh.polygons:
        p.use_smooth = True
    inv = Matrix.Diagonal([1 / scale[i][i] for i in range(3)])
    mesh.normals_split_custom_set([tuple((inv @ Vector(n)).normalized()) for n in part["n"]])
    return mesh


def prototypes(mat, gain, lite, seed):
    """{kind: [mesh, ...]} for every kind in TINTS."""
    out = {}
    for kind, tints in TINTS.items():
        out[kind] = []
        for k, tint in enumerate(tints):
            rng = random.Random(zlib.crc32(b"proto:%s:%d:%d" % (kind.encode(), k, seed)))
            part, scale = palm_plant(rng, tint, lite) if kind == "palm" else crown_plant(kind, rng, tint, lite)
            out[kind].append(to_mesh(f"plant_{kind}_{k}", part, scale.to_3x3(), mat, gain))
    out["far"] = [to_mesh(f"plant_far_{k}", *[(p, s.to_3x3()) for p, s in [far_plant(random.Random(900 + k), TINTS["wide" if k else "round"][k])]][0], mat, gain) for k in range(3)]
    return out


def place(protos, name, kind, pick, pos, h, r, turn, zone, objs):
    """One instance: unit prototype scaled to (r, r, h) at pos."""
    obj = bpy.data.objects.new(name, protos[kind][pick % len(protos[kind])])
    obj.location, obj.scale, obj.rotation_euler = pos, (r, r, h), (0, 0, turn)
    if zone:
        obj["zone"] = zone
    bpy.context.scene.collection.objects.link(obj)
    objs.append(obj)
    return obj
