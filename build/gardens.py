"""Loop 44: planted beds on the lawns and stone planters on the forecourt, from data/layout.json "gardens".

Each entry: {"kind": "bed" | "planter" | "lamp" | "bench", "pos": [x, y], "size": [length, width], "turn_deg": angle}. The plants are instances
of the flora prototypes, so they add triangles but no draw calls; soil, stones and boxes are one object per zone.
Loop 45 adds shade trees and shrubs inside the pens. A bed that overlaps a path, a footprint, the lake or a trunk fails the build.
"""
import math
import random
import zlib

import bmesh

import fauna
import terrain
import treekit
import verges
from enclosures import PAD_TOP, ROCK, habitat_of, obstacles_world
from flora import seg_dist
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


def lamp(bm, col, g, at, z, rng):
    """Garden lamp: stone foot, dark pole, a pale globe under a small cap."""
    x, y = g["pos"]
    iron = (0.035, 0.04, 0.04)
    block(bm, col, x - 0.22, y - 0.22, z, x + 0.22, y + 0.22, z + 0.35, STONE, 0)
    block(bm, col, x - 0.05, y - 0.05, z + 0.35, x + 0.05, y + 0.05, z + 3.3, iron, 1)
    block(bm, col, x - 0.17, y - 0.17, z + 3.3, x + 0.17, y + 0.17, z + 3.72, (0.85, 0.80, 0.66), 1)
    block(bm, col, x - 0.24, y - 0.24, z + 3.72, x + 0.24, y + 0.24, z + 3.80, iron, 1)
    return []


def bench(bm, col, g, at, z, rng):
    """Stone-ended timber bench along its size[0]."""
    x, y = g["pos"]
    ha, hb = g["size"][0] / 2, g["size"][1] / 2
    along = ha >= hb
    for e in (-0.8, 0.8):
        cx, cy = (x + e * ha, y) if along else (x, y + e * hb)
        block(bm, col, cx - (0.12 if along else ha * 0.9), cy - (hb * 0.9 if along else 0.12), z, cx + (0.12 if along else ha * 0.9), cy + (hb * 0.9 if along else 0.12), z + 0.40, STONE, 0)
    block(bm, col, x - ha, y - hb, z + 0.40, x + ha, y + hb, z + 0.47, (0.26, 0.15, 0.075), 1)
    return []


MAKERS = {"bed": bed, "planter": planter, "lamp": lamp, "bench": bench}


def pen_trees(data, ctx):
    """Loop 45: one to three shade trees and a few shrubs inside every pen, near its edges and clear of the animals,
    their ponds and wallows, the house and the 360 view's line of sight. Same sites in the full and the phone build."""
    layout, species, tour = data["layout"], data.get("species", {}), data["tour"]
    herds = fauna.place_animals(layout, species, data["lighting"])
    count = 0
    for en in layout["enclosures"]:
        if en["zone"] not in ctx["zones"]:
            continue
        x0, y0, x1, y1 = fauna.pad_rect(en)
        circles, house = obstacles_world(en, habitat_of(en, species))
        mine = [a for a in herds if a["en"] == en["id"]]
        eyes = [c["position"] for c in tour["close_cameras"] + tour["hero_stills"] if fauna.rect_dist(c["position"], (x0, y0, x1, y1)) < 25 and c["position"][2] < 30]
        eyes += [en["hotspot"]["pano"]] if en.get("hotspot", {}).get("pano") else []
        rng = random.Random(zlib.crc32(("pen:%s" % en["id"]).encode()))
        placed, hut = [], ((house[0] + house[2]) / 2, (house[1] + house[3]) / 2)
        low = [c["position"][:2] for c in tour["eval_cameras"] if c["position"][2] < 30]

        def ok(p, r, hut=hut, low=low, y0=y0, y1=y1, eyes=eyes, mine=mine, circles=circles, house=house, placed=placed):
            if any(math.dist(p, c[:2]) < c[2] + r for c in circles) or fauna.rect_dist(p, house) < r * 1.6 + 1.0:
                return False
            if any(math.dist(p, a["p"]) < a["rad"] + r + 1.5 for a in mine) or any(math.dist(p, q) < s + r for q, s in placed):
                return False
            if r > 2.0 and (p[1] < y0 + 0.42 * (y1 - y0) or any(seg_dist(p, c, hut) < r + 2.0 for c in low)):
                return False                                           # trees stay off the visitor (south) side and out of cam3's view of the house
            return all(math.dist(p, e[:2]) > (22.0 if r > 2.0 else 5.0) for e in eyes) and all(seg_dist(p, e[:2], a["p"]) > r + 0.6 for e in eyes for a in mine)
        area = (x1 - x0) * (y1 - y0)
        for kind, n, r, inset in (("wide", 1 + (area > 900) + (area > 1900), 2.9, 3.2), ("shrub", 4 + int(area / 400), 0.8, 1.2)):
            for _ in range(n):
                for _ in range(300):
                    p = (rng.uniform(x0 + inset, x1 - inset), rng.uniform(y0 + inset, y1 - inset))
                    edge = min(p[0] - x0, x1 - p[0], p[1] - y0, y1 - p[1])
                    if edge < inset + 4.0 and ok(p, r):
                        placed.append((p, r))
                        h = rng.uniform(6.5, 8.5) if kind == "wide" else rng.uniform(0.8, 1.4)
                        w = h * rng.uniform(0.48, 0.58) if kind == "wide" else rng.uniform(0.7, 1.1)
                        treekit.place(ctx["protos"], f"pen_{en['id']}_{count}", kind, rng.randrange(3), (*p, PAD_TOP - 0.03), h, w, rng.uniform(0, 6.283), en["zone"], ctx["objects"])
                        count += 1
                        break
    return count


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
        reach = max(g.get("size", [0.5])) / 2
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
        z = PLAZA_Z if g["kind"] != "bed" else terrain.ground_z(*g["pos"], lake)
        spots = MAKERS[g["kind"]](bm, col, g, at, z, rng)
        for k, (a, b, top) in enumerate(spots):
            bloom = (k + i) % 5 < 2
            s = rng.uniform(0.30, 0.42) if bloom else rng.uniform(0.40, 0.58)
            treekit.place(ctx["protos"], f"garden_{i}_{k}", "bloom" if bloom else "shrub", rng.randrange(3), (*at(a, b), top - 0.05), s * rng.uniform(1.0, 1.35), s,
                          rng.uniform(0, 6.283), zone, ctx["objects"])
            count += 1
    for zone, (bm, _) in sorted(meshes.items()):
        ctx["objects"].append(bmesh_object("garden_beds_" + zone, bm, [ctx["materials"]["stone"], ctx["materials"]["terrain"]], (0.0, 0.0, 0.0), zone))
    print("GARDEN_REPORT " + str({"gardens": len(layout.get("gardens", [])), "plants": count, "in_pens": pen_trees(data, ctx)}))
    return ctx
