"""Path verges and grass (loop 31): what grows and wears along the paved lines.

verge_<zone>: a strip of trodden earth beside every kerb, ragged on the outside, lying 1.5 cm above the lawn; its
outer edge dips below the lawn so there is no hard border. grass_<n>: patches of bent
blades (loop 32: instances of four prototypes), along the verges, in loose groups on the lawn and before the low cameras. Both are seeded and keep off paths, water
and footprints.
"""
import math
import random
import zlib

import bmesh
import bpy

import terrain
from meshkit import bmesh_object

EARTH = (0.235, 0.165, 0.095)
VERGE_STEP, VERGE_W = 1.6, (0.35, 1.25)         # metres along the kerb, width range of the worn strip
VERGE_Z, VERGE_TUCK = 0.015, -0.05
PATCH_PER_M_VERGE = 0.30                        # grass patches per metre of kerb and side
LAWN_GROUPS = 260                               # loose groups of 2-6 patches over the zoo lawn
CAMERA_GROUPS, CAMERA_R = 110, 95.0             # extra groups in front of each low camera
FANS = 9                                        # blade fans per patch
BLADES = (7, 11)
BLADE_H, BLADE_W = (0.12, 0.36), (0.014, 0.028)
GREEN, DRY = (0.215, 0.350, 0.080), (0.46, 0.40, 0.17)


def zone_at(p, zones):
    for z in zones:
        x0, y0, x1, y1 = z["rect"]
        if x0 <= p[0] < x1 and y0 <= p[1] < y1:
            return z["id"]
    return None


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / max(1e-9, dx * dx + dy * dy)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def blocker(layout, keep, lake):
    """free(p, margin): not on a path, apron, plaza, footprint or in the lake. Segments are binned for speed."""
    cell, bins = 12.0, {}
    for s in keep["segments"]:
        (a, b), pad = s[:2], s[2] + 2.0
        for i in range(math.floor((min(a[0], b[0]) - pad) / cell), math.floor((max(a[0], b[0]) + pad) / cell) + 1):
            for j in range(math.floor((min(a[1], b[1]) - pad) / cell), math.floor((max(a[1], b[1]) + pad) / cell) + 1):
                bins.setdefault((i, j), []).append(s)
    rects = [tuple(r) for r in keep["rects"]]
    for it in layout["enclosures"] + layout["landmarks"]:
        if "size" in it and it.get("kind") != "backdrop":
            m = it.get("moat_width", 0) + 1.2
            rects.append((it["pos"][0] - it["size"][0] / 2 - m, it["pos"][1] - it["size"][1] / 2 - m,
                          it["pos"][0] + it["size"][0] / 2 + m, it["pos"][1] + it["size"][1] / 2 + m))

    def free(p, margin=0.0):
        if any(r[0] - margin < p[0] < r[2] + margin and r[1] - margin < p[1] < r[3] + margin for r in rects):
            return False
        near = bins.get((math.floor(p[0] / cell), math.floor(p[1] / cell)), ())
        if any(seg_dist(p, a, b) < hw + margin for a, b, hw in near):
            return False
        return terrain.ground_z(p[0], p[1], lake) > -0.02
    return free


def kerb_points(keep, step):
    """(point on the kerb face, outward normal, segment key) along both sides of every path segment."""
    for si, (a, b, hw) in enumerate(keep["segments"]):
        length = math.dist(a, b)
        if length < 0.5:
            continue
        t = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        for side in (-1, 1):
            n = (-t[1] * side, t[0] * side)
            count = max(1, math.ceil(length / step))
            for k in range(count + 1):
                s = length * k / count
                yield (a[0] + t[0] * s + n[0] * hw, a[1] + t[1] * s + n[1] * hw), n, (si, side), k


def untwisted(a, b):
    """True when all four triangles of the strip piece wind the same way (not folded over on a tight bend)."""
    def area(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    tri = [area(*t) for i in (0, 1) for t in ((a[i], a[i + 1], b[i + 1]), (a[i], b[i + 1], b[i]))]
    return min(tri) > 0.01 or max(tri) < -0.01


def verge_mesh(layout, keep, lake, free, mats, zones):
    """Quads between neighbouring kerb points whose outer corners are free; three rows: kerb, crest, sunk edge."""
    bms, prev = {}, None
    for p, n, key, k in kerb_points(keep, VERGE_STEP):
        rng = random.Random(zlib.crc32(b"verge:%d:%d" % (round(p[0] * 10), round(p[1] * 10))))
        w = VERGE_W[0] + (VERGE_W[1] - VERGE_W[0]) * (0.5 + 0.5 * terrain.value_noise(p[0], p[1], 9.0, 21)) * rng.uniform(0.7, 1.2)
        row = [(p[0] - 0.05 * n[0], p[1] - 0.05 * n[1]), (p[0] + 0.55 * w * n[0], p[1] + 0.55 * w * n[1]), (p[0] + w * n[0], p[1] + w * n[1])]
        ok = free((p[0] + 0.3 * n[0], p[1] + 0.3 * n[1])) and free(row[2])
        cur = (key, k, row, ok)
        if prev and prev[0] == key and prev[3] and ok and untwisted(prev[2], row):
            zone = zone_at(p, layout["zones"])
            if zone in zones:
                if zone not in bms:
                    bm = bmesh.new()
                    bms[zone] = (bm, bm.verts.layers.float_color.new("Col"))
                bm, col = bms[zone]
                vs, lift = [], 0.004 * (key[0] % 3)   # strips of neighbouring segments overlap on bends: never coplanar
                for r in (prev[2], row):
                    line = []
                    for q, dz, blend in zip(r, (VERGE_Z + lift, VERGE_Z + lift, VERGE_TUCK), (0.0, 0.25, 1.0)):
                        v = bm.verts.new((q[0], q[1], terrain.ground_z(q[0], q[1], lake) + dz))
                        lawn = terrain.lawn_colour(q[0], q[1], None)
                        shade = 1.0 + 0.10 * terrain.value_noise(q[0], q[1], 2.5, 22)
                        v[col] = (*(min(1.0, (e + (g - e) * blend * 0.7) * shade) for e, g in zip(EARTH, lawn)), 1.0)
                        line.append(v)
                    vs.append(line)
                for i in range(2):
                    f = bm.faces.new((vs[0][i], vs[0][i + 1], vs[1][i + 1], vs[1][i]))
                    f.normal_update()
                    if f.normal.z < 0:
                        f.normal_flip()
        prev = cur
    return [bmesh_object("verge_" + z, bm, [mats["terrain"]], (0.0, 0.0, 0.0), z, smooth=True) for z, (bm, _) in sorted(bms.items())]


def patch_sites(layout, tour, keep, free, lake):
    """Seeded patch centres with a size: along kerbs, loose groups on the lawn, and groups before the low cameras."""
    rng = random.Random(zlib.crc32(b"grass"))
    out = []

    def group(cx, cy, n, spread, size):
        for _ in range(n):
            q = (cx + rng.gauss(0, spread), cy + rng.gauss(0, spread))
            if free(q, 0.55):
                out.append((q, rng.uniform(*size)))
    for p, n, _, _ in kerb_points(keep, 1.0 / PATCH_PER_M_VERGE):
        off = rng.uniform(0.7, 1.9)
        q = (p[0] + n[0] * off, p[1] + n[1] * off)
        if free(q, 0.45):
            out.append((q, rng.uniform(0.7, 1.2)))
    x0, y0, x1, y1 = layout["zoo_boundary"]["rect"]
    for _ in range(LAWN_GROUPS * 2):
        c = (rng.uniform(x0, x1 + 110), rng.uniform(y0, y1))
        if terrain.value_noise(c[0], c[1], 34.0, 31) > 0.0:
            group(*c, rng.randint(2, 6), 1.5, (0.9, 1.9))
    for cam in tour["eval_cameras"]:
        if cam["position"][2] > 40:
            continue
        c, t = cam["position"], cam["target"]
        mid, half = math.atan2(t[1] - c[1], t[0] - c[0]), math.radians(cam["fov_deg"] / 2 + 14)
        for _ in range(CAMERA_GROUPS):
            r, a = 5.0 + CAMERA_R * rng.random(), mid + rng.uniform(-half, half)
            q = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
            if zone_at(q, layout["zones"]):                     # not on the dry strip outside the gate
                group(*q, rng.randint(3, 8), 1.3, (0.8, 1.7))
    return [(q, s, terrain.ground_z(q[0], q[1], lake)) for q, s in out]


def patch_mesh(name, k, mat):
    """Prototype: a loose cluster of blade fans about 1 m across, denser in the middle; k picks lush or dry."""
    rng = random.Random(zlib.crc32(b"patch:%d" % k))
    dry = (0.0, 0.25, 0.1, 0.75)[k % 4]
    base = [g + (d - g) * dry for g, d in zip(GREEN, DRY)]
    verts, faces, cols = [], [], []
    for _ in range(FANS):
        fr, fa, fs = 0.62 * rng.random() ** 0.8, rng.uniform(0, 6.283), rng.uniform(0.6, 1.0)
        fx, fy, tone = fr * math.cos(fa), fr * math.sin(fa), rng.uniform(0.85, 1.15)
        for _ in range(rng.randint(*BLADES)):
            a, h, w = rng.uniform(0, 2 * math.pi), rng.uniform(*BLADE_H) * fs * (1.15 - 0.6 * fr), rng.uniform(*BLADE_W)
            r0, lean, face = rng.uniform(0.0, 0.10), rng.uniform(0.15, 0.6) * h, rng.uniform(0, math.pi)
            ox, oy, px, py = math.cos(a), math.sin(a), math.cos(face) * w, math.sin(face) * w
            n = len(verts)
            verts += [(fx + ox * r0 + px, fy + oy * r0 + py, -0.03), (fx + ox * r0 - px, fy + oy * r0 - py, -0.03),
                      (fx + ox * (r0 + lean), fy + oy * (r0 + lean), h)]
            faces.append((n, n + 1, n + 2))
            v = tone * rng.uniform(0.85, 1.2)
            cols += [(*(min(1.0, b * v * s) for b in base), 1.0) for s in (0.75, 0.75, 1.3)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    mesh.color_attributes.new("Col", "FLOAT_COLOR", "CORNER").data.foreach_set("color", [c for rgba in cols for c in rgba])
    return mesh


def build(data, ctx):
    layout, lake, keep = data["layout"], ctx.get("lake"), ctx["path_keepout"]
    free = blocker(layout, keep, lake)
    ctx["objects"] += verge_mesh(layout, keep, lake, free, ctx["materials"], ctx["zones"])
    if ctx["lite"]:
        return ctx
    patches = [patch_mesh(f"patch_{k}", k, ctx["materials"]["foliage_vc"]) for k in range(4)]
    sites = patch_sites(layout, data["tour"], keep, free, lake)
    for i, (p, s, z) in enumerate(sites):
        rng = random.Random(zlib.crc32(b"patch:%d:%d" % (round(p[0] * 100), round(p[1] * 100))))
        dry = terrain.value_noise(p[0], p[1], 28.0, 12) + rng.uniform(-0.5, 0.5) > 0.55
        obj = bpy.data.objects.new(f"grass_{i}", patches[3 if dry else rng.randrange(3)])
        obj.location, obj.scale, obj.rotation_euler = (p[0], p[1], z), (s, s, s * rng.uniform(0.8, 1.15)), (0, 0, rng.uniform(0, 6.283))
        bpy.context.scene.collection.objects.link(obj)
        ctx["objects"].append(obj)
    print("VERGE_REPORT " + str({"patches": len(sites), "patch_tris": [len(m.polygons) for m in patches]}))
    return ctx
