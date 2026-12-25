"""Loop 44: planted beds on the lawns and stone planters on the forecourt, from data/layout.json "gardens".

Each entry: {"kind": "bed" | "planter", "pos": [x, y], "size": [length, width], "turn_deg": angle}. The plants are instances
of the flora prototypes, so they add triangles but no draw calls; soil, stones and boxes are one object per zone.
A bed that overlaps a path, a footprint, the lake or a trunk fails the build.
"""
import math
import random
import zlib

import bmesh

import terrain
import treekit
import verges
from enclosures import ROCK
from housekit import block, quad
from materials import TERRAIN_ATTR
from meshkit import bmesh_object

SOIL_TONE, STONE = (0.115, 0.075, 0.045), (1.0, 1.0, 1.0)
PLAZA_Z = 0.16
RINGS = ((1.0, -0.02), (0.86, 0.14), (0.5, 0.26), (0.0, 0.32))   # bed mound: fraction of the radius, height


def mapper(g):
    c, s = math.cos(math.radians(g.get("turn_deg", 0))), math.sin(math.radians(g.get("turn_deg", 0)))
    return lambda a, b: (g["pos"][0] + c * a - s * b, g["pos"][1] + s * a + c * b)


def bed(bm, col, g, at, z, rng):
    """Oval soil mound with a ring of rough stones. Returns plant spots [(a, b, height)]."""
    ha, hb = g["size"][0] / 2, g["size"][1] / 2
    n = 20
    rows = []
    for f, h in RINGS[:-1]:
        row = []
        for k in range(n):
            t = 2 * math.pi * k / n
            w = 1.0 + 0.07 * math.sin(3 * t + ha)
            v = bm.verts.new((*at(ha * f * w * math.cos(t), hb * f * w * math.sin(t)), z + h))
            tone = rng.uniform(0.85, 1.15)
            v[col] = (*(c * tone for c in SOIL_TONE), 1.0)
            row.append(v)
        rows.append(row)
    mid = bm.verts.new((*at(0, 0), z + RINGS[-1][1]))
    mid[col] = (*SOIL_TONE, 1.0)
    for p, q in zip(rows, rows[1:]):
        for k in range(n):
            bm.faces.new((p[k], p[(k + 1) % n], q[(k + 1) % n], q[k])).material_index = 1
    for k in range(n):
        bm.faces.new((rows[-1][k], rows[-1][(k + 1) % n], mid)).material_index = 1
    around = int(math.pi * (ha + hb) / 0.62)
    for k in range(around):                                              # edging stones
        t = 2 * math.pi * (k + rng.uniform(-0.2, 0.2)) / around
        w = 1.0 + 0.07 * math.sin(3 * t + ha)
        a, b, s, tone = ha * w * math.cos(t), hb * w * math.sin(t), rng.uniform(0.17, 0.28), rng.uniform(1.3, 2.0)
        top, low = [at(a + s * 0.6 * i, b + s * 0.6 * j) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [at(a + s * i, b + s * j) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        c = tuple(v * tone for v in ROCK)
        for i in range(4):
            j = (i + 1) % 4
            quad(bm, col, [(*low[i], z - 0.05), (*low[j], z - 0.05), (*top[j], z + s * 0.8), (*top[i], z + s * 0.8)], c, 1)
        quad(bm, col, [(*p, z + s * 0.8) for p in top], c, 1)
    spots = []
    for _ in range(400):
        a, b = rng.uniform(-ha, ha), rng.uniform(-hb, hb)
        r = math.hypot(a / ha, b / hb)
        if r < 0.80 and all(math.dist((a, b), s[:2]) > 0.70 for s in spots):
            spots.append((a, b, z + 0.10 + 0.18 * (1 - r)))
    return spots


def planter(bm, col, g, at, z, rng):
    """Stone box with a coping and soil on top; axis-aligned."""
    ha, hb = g["size"][0] / 2, g["size"][1] / 2
    x, y = g["pos"]
    block(bm, col, x - ha, y - hb, z, x + ha, y + hb, z + 0.55, STONE, 0)
    block(bm, col, x - ha - 0.08, y - hb - 0.08, z + 0.50, x + ha + 0.08, y + hb + 0.08, z + 0.62, STONE, 0)
    quad(bm, col, [(x - ha + 0.18, y - hb + 0.18, z + 0.63), (x + ha - 0.18, y - hb + 0.18, z + 0.63), (x + ha - 0.18, y + hb - 0.18, z + 0.63), (x - ha + 0.18, y + hb - 0.18, z + 0.63)], SOIL_TONE, 1)
    long, n = max(ha, hb), max(2, int(max(ha, hb) * 2 / 0.85))
    line = [(-long + 0.5 + (2 * long - 1.0) * k / (n - 1)) for k in range(n)]
    return [((v, 0.0, z + 0.58) if ha >= hb else (0.0, v, z + 0.58)) for v in line]


def build(data, ctx):
    layout, lake = data["layout"], ctx.get("lake")
    free = verges.blocker(layout, ctx["path_keepout"], lake)
    trunks = [o.location for o in ctx["objects"] if o.name.startswith("flora_") and o.data.name.startswith(("plant_round", "plant_wide", "plant_column", "plant_palm"))]
    meshes, count = {}, 0
    for i, g in enumerate(layout.get("gardens", [])):
        zone = g.get("zone") or verges.zone_at(g["pos"], layout["zones"])
        if zone not in ctx["zones"]:
            continue
        at, rng = mapper(g), random.Random(zlib.crc32(b"garden:%d" % i))
        reach = max(g["size"]) / 2
        if g["kind"] == "bed":
            rim = [at(g["size"][0] / 2 * 1.1 * math.cos(k * 0.52), g["size"][1] / 2 * 1.1 * math.sin(k * 0.52)) for k in range(12)]
            bad = [p for p in rim + [tuple(g["pos"])] if not free(p, 0.3)]
            near = [t for t in trunks if math.dist(t[:2], g["pos"]) < reach + 0.8]
            if bad or near:
                raise ValueError(f"garden {i} at {g['pos']} overlaps {'a path, building or water' if bad else 'a tree'}")
        if zone not in meshes:
            bm = bmesh.new()
            meshes[zone] = (bm, bm.verts.layers.float_color.new(TERRAIN_ATTR))
        bm, col = meshes[zone]
        z = PLAZA_Z if g["kind"] == "planter" else terrain.ground_z(*g["pos"], lake)
        spots = (planter if g["kind"] == "planter" else bed)(bm, col, g, at, z, rng)
        for k, (a, b, top) in enumerate(spots):
            bloom = (k + i) % 5 < 2
            s = rng.uniform(0.30, 0.42) if bloom else rng.uniform(0.40, 0.58)
            treekit.place(ctx["protos"], f"garden_{i}_{k}", "bloom" if bloom else "shrub", rng.randrange(3), (*at(a, b), top - 0.05), s * rng.uniform(1.0, 1.35), s,
                          rng.uniform(0, 6.283), zone, ctx["objects"])
            count += 1
    for zone, (bm, _) in sorted(meshes.items()):
        ctx["objects"].append(bmesh_object("garden_beds_" + zone, bm, [ctx["materials"]["stone"], ctx["materials"]["terrain"]], (0.0, 0.0, 0.0), zone))
    print("GARDEN_REPORT " + str({"gardens": len(layout.get("gardens", [])), "plants": count}))
    return ctx
