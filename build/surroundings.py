"""Everything outside the zoo zones (loop 33): the plain with its fields, a road, the edge of the city, far trees and
low ridges on the horizon. Invented, not mapped: only the palace and Chamundi Hills keep their layout positions.

ground_context: the near plain on a CELL grid (field plots, scrub, bare laterite), tucked under the zone edges.
ground_far: a coarse skirt to 25 km with low ridges, its colour fading to haze.
bg_town: flat-roofed blocks between the zoo and the palace. bg_road: the city road past the forecourt.
flora_far_<n>: instances of coarse tree prototypes in hedgerows, clumps and along the road.
"""
import math
import random
import zlib

import bmesh
import bpy

import terrain
from materials import PRESETS
from meshkit import bmesh_object, box, link_object

NEAR = (-1960.0, -1500.0, 2040.0, 1700.0)      # near plain, metres
CELL = 26.0
FAR_R = 25000.0
HAZE = (0.46, 0.46, 0.43)
ROAD_X, ROAD_W, ROAD_Y = -474.0, 9.0, (-1300.0, 1450.0)
PLOT = (150.0, 105.0)                          # field size
CROPS = ((0.200, 0.240, 0.070), (0.130, 0.215, 0.050), (0.340, 0.290, 0.120), (0.300, 0.190, 0.105), (0.240, 0.255, 0.095),
         (0.260, 0.150, 0.080), (0.165, 0.200, 0.065), (0.370, 0.320, 0.150))
FAR_TREES, TOWN, FRONT = 1020, 330, 90
WALLS = ((0.62, 0.57, 0.47), (0.66, 0.62, 0.55), (0.55, 0.42, 0.30), (0.60, 0.50, 0.36), (0.50, 0.53, 0.52), (0.58, 0.36, 0.26))
ROOFS = ((0.42, 0.40, 0.37), (0.36, 0.15, 0.09), (0.48, 0.45, 0.40), (0.33, 0.31, 0.29))


def zone_gap(x, y, zones):
    return min(terrain.rect_dist(x, y, z["rect"]) for z in zones)


def height(x, y, zones):
    """Plain level: dead flat beside the zones, gentle swells further out."""
    d = zone_gap(x, y, zones)
    if abs(x - ROAD_X) < 40 or x < -900 and abs(y - 340) < 260:
        return terrain.CONTEXT_Z
    rise = terrain.smooth(min(1.0, max(0.0, (d - 160.0) / 500.0)))
    return terrain.CONTEXT_Z + rise * (5.0 * terrain.value_noise(x, y, 420.0, 51) + 2.0 * terrain.value_noise(x, y, 160.0, 52))


def plot_of(x, y):
    """(plot id, distance to the plot's edge) in a grid of fields that turns and staggers by district."""
    dist = (math.floor(x / 700.0 + 0.37), math.floor(y / 640.0 + 0.61))
    turn = 0.5 * (terrain.hashed(*dist, 61) - 0.5)
    u, v = x * math.cos(turn) + y * math.sin(turn), -x * math.sin(turn) + y * math.cos(turn)
    j = math.floor(v / PLOT[1])
    u += PLOT[0] * terrain.hashed(j, dist[0], 62)
    i = math.floor(u / PLOT[0])
    edge = min(u - i * PLOT[0], (i + 1) * PLOT[0] - u, v - j * PLOT[1], (j + 1) * PLOT[1] - v)
    return (i, j, *dist), edge


def colour(x, y, zones):
    base = PRESETS["context"]["base_color"]
    (i, j, a, b), edge = plot_of(x, y)
    crop = CROPS[int(terrain.hashed(i * 7 + a, j * 13 + b, 63) * len(CROPS)) % len(CROPS)]
    scrub = terrain.value_noise(x, y, 260.0, 64)
    if scrub > 0.25:                                                  # unfarmed scrubland
        crop = tuple(p + (q - p) * 0.6 for p, q in zip(crop, (0.215, 0.205, 0.085)))
    k = 1.0 + 0.13 * terrain.value_noise(x, y, 60.0, 65) + 0.08 * terrain.value_noise(x, y, 27.0, 66)
    c = [v * k * (0.72 if edge < 7.0 else 1.0) for v in crop]
    if -1950 < x < -500 and -820 < y < 1380:                          # loop 47: town ground, trodden earth, yards and weeds instead of crops
        n = terrain.value_noise(x, y, 70.0, 75) + 0.5 * terrain.value_noise(x, y, 31.0, 76)
        yard = (0.235, 0.165, 0.095) if n > 0.15 else (0.135, 0.165, 0.055)
        c = [p + (q - p) * 0.9 * min(1.0, abs(n) * 3.5) for p, q in zip(c, yard)]
    d = zone_gap(x, y, zones)
    t = terrain.smooth(min(1.0, max(0.0, (d - 8.0) / 90.0)))
    c = [p + (q - p) * t for p, q in zip(base, c)]
    far = min(1.0, math.hypot(x - 150, y) / 9000.0)
    return tuple(p + (q - p) * 0.75 * far for p, q in zip(c, HAZE))


def coloured_mesh(name, verts, faces, cols, mat):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", [c for rgb in cols for c in (*rgb, 1.0)])
    return link_object(name, mesh, (0.0, 0.0, 0.0), None, smooth=True)


def near_plain(zones, mat, cell):
    """CELL grid over NEAR without the cells that lie fully inside the (tucked) zone rects; vertices next to a zone snap
    to its tucked edge so nothing pokes through."""
    hole = [[z[0] + terrain.CONTEXT_TUCK, z[1] + terrain.CONTEXT_TUCK, z[2] - terrain.CONTEXT_TUCK, z[3] - terrain.CONTEXT_TUCK]
            for z in (m["rect"] for m in terrain.merged_rects(zones))]
    xs = sorted({NEAR[0] + cell * i for i in range(int((NEAR[2] - NEAR[0]) / cell) + 1)} | {v for h in hole for v in (h[0], h[2])})
    ys = sorted({NEAR[1] + cell * i for i in range(int((NEAR[3] - NEAR[1]) / cell) + 1)} | {v for h in hole for v in (h[1], h[3])})
    index, verts, cols, faces = {}, [], [], []

    def vert(i, j):
        if (i, j) not in index:
            x, y = xs[i], ys[j]
            index[(i, j)] = len(verts)
            verts.append((x, y, height(x, y, zones)))
            cols.append(colour(x, y, zones))
        return index[(i, j)]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            mx, my = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            if any(h[0] < mx < h[2] and h[1] < my < h[3] for h in hole):
                continue
            faces.append((vert(i, j), vert(i + 1, j), vert(i + 1, j + 1), vert(i, j + 1)))
    return coloured_mesh("ground_context", verts, faces, cols, mat)


def ridge(a, r):
    """Height of the horizon at bearing a (radians) and distance r: a few long low hills 5-14 km out."""
    f = max(0.0, math.sin(math.pi * min(1.0, max(0.0, (r - 4200.0) / 10500.0))))
    n = 0.55 * math.sin(3 * a + 0.7) + 0.35 * math.sin(7 * a + 2.1) + 0.22 * math.sin(17 * a + 0.4) + 0.12 * math.sin(41 * a + 1.0)
    return -6.0 + 190.0 * f * max(0.0, n) ** 1.2


def far_plain(mat):
    """Polar skirt from under the near plain out to FAR_R."""
    cx, cy = (NEAR[0] + NEAR[2]) / 2, (NEAR[1] + NEAR[3]) / 2
    radii, segs = (1450.0, 2300.0, 3300.0, 4500.0, 5800.0, 7200.0, 8800.0, 10500.0, 12500.0, 15000.0, 19000.0, FAR_R), 180
    verts, cols, faces = [], [], []
    for r in radii:
        for k in range(segs):
            a = 2 * math.pi * k / segs
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            verts.append((x, y, ridge(a, r) if r > 2000 else -9.0))
            base = CROPS[int(terrain.hashed(k // 3, int(r), 67) * len(CROPS))]
            t = min(0.88, 0.25 + r / 11000.0)
            cols.append(tuple(p * 0.9 + (q - p * 0.9) * t for p, q in zip(base, HAZE)))
    for i in range(len(radii) - 1):
        for k in range(segs):
            n = (k + 1) % segs
            faces.append((i * segs + k, (i + 1) * segs + k, (i + 1) * segs + n, i * segs + n))
    return coloured_mesh("ground_far", verts, faces, cols, mat)


def road(mats):
    bm = bmesh.new()
    x0, x1 = ROAD_X - ROAD_W / 2, ROAD_X + ROAD_W / 2
    box(bm, x0 - 1.8, ROAD_Y[0], -0.2, x0, ROAD_Y[1], 0.10, 1)
    box(bm, x1, ROAD_Y[0], -0.2, x1 + 1.8, ROAD_Y[1], 0.10, 1)
    box(bm, x0, ROAD_Y[0], -0.2, x1, ROAD_Y[1], 0.03, 0)
    y = ROAD_Y[0] + 4
    while y < ROAD_Y[1] - 4:                                           # dashed centre line
        box(bm, ROAD_X - 0.09, y, 0.0, ROAD_X + 0.09, y + 3.0, 0.045, 2)
        y += 9.0
    return bmesh_object("bg_road", bm, [mats["asphalt"], mats["paving"], mats["plaster"]], (0.0, 0.0, 0.0), "bg")


def facade(bm, col, x, y, w, d, z, h, wall, rng):
    """Loop 45: window and door quads a hand's width off the walls that face the zoo and the road, and a tank or stair room on the roof."""
    floors = max(1, round((h - 0.8) / 3.3))
    glass, frame = (0.05, 0.06, 0.07), tuple(min(1.0, c * 1.25) for c in wall)
    for side, (a, b) in ((0, (y - d / 2, y + d / 2)), (1, (x - w / 2, x + w / 2)), (2, (x - w / 2, x + w / 2))):
        n = max(2, int((b - a) / 3.4))
        for f in range(floors):
            for k in range(n):
                c, zb = a + (b - a) * (k + 0.5) / n, z + 1.1 + 3.3 * f
                tall = f == 0 and k == n // 2
                for grow, off, colour in ((0.18, 0.06, frame), (0.0, 0.12, glass if not tall else (0.20, 0.11, 0.06)))[0 if side == 0 else 1:]:
                    s0, s1, z0, z1 = c - 0.65 - grow, c + 0.65 + grow, (zb if not tall else z + 0.1) - grow, zb + 1.35 + grow
                    if side == 0:
                        pts = [(x + w / 2 + off, s0, z0), (x + w / 2 + off, s1, z0), (x + w / 2 + off, s1, z1), (x + w / 2 + off, s0, z1)]
                    elif side == 1:
                        pts = [(s0, y - d / 2 - off, z0), (s1, y - d / 2 - off, z0), (s1, y - d / 2 - off, z1), (s0, y - d / 2 - off, z1)]
                    else:
                        pts = [(s1, y + d / 2 + off, z0), (s0, y + d / 2 + off, z0), (s0, y + d / 2 + off, z1), (s1, y + d / 2 + off, z1)]
                    vs = [bm.verts.new(p) for p in pts]
                    for v in vs:
                        v[col] = (*colour, 1.0)
                    bm.faces.new(vs)
    ax, ay = x + rng.uniform(-0.25, 0.25) * w, y + rng.uniform(-0.25, 0.25) * d
    for f in box(bm, ax - 1.3, ay - 1.1, z + h + 0.35, ax + 1.3, ay + 1.1, z + h + 2.4):
        for v in f.verts:
            v[col] = (*(c * 0.9 for c in wall), 1.0)


def streets(bm, col, houses, zones):
    """Loop 48: a dusty street grid between the house rows, drawn only where houses stand near."""
    def strip(x, y, dx, dy, half):
        ax, ay, bx, by = x - dx, y - dy, x + dx, y + dy
        px, py = (0.0, half) if dx else (half, 0.0)
        vs = []
        for qx, qy in ((ax - px, ay - py), (bx - px, by - py), (bx + px, by + py), (ax + px, ay + py)):
            v = bm.verts.new((qx, qy, height(qx, qy, zones) + (0.24 if dx else 0.28)))
            t = 0.85 + 0.3 * terrain.hashed(round(qx), round(qy), 77)
            v[col] = (0.150 * t, 0.128 * t, 0.105 * t, 1.0)
            vs.append(v)
        f = bm.faces.new(vs)
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()

    def near(x, y):
        return sum(abs(x - h[0]) < 60 and abs(y - h[1]) < 50 for h in houses) >= 2
    for i in range(-57, -16):                                          # house rows stand on multiples of 34 x 27 m
        for j in range(-29, 50):
            x, y = 34.0 * i, 27.0 * j
            if i % 3 == 0 and near(x + 17, y):
                strip(x + 17.0, y, 0.0, 13.5, 3.2)
            if j % 4 == 0 and near(x, y + 13.5):
                strip(x, y + 13.5, 17.0, 0.0, 2.8)


def town(palace, mats, zones, ctx_lite):
    """Seeded blocks of 1-4 floors in rows between the road and beyond the palace, with a clear park around it."""
    rng = random.Random(zlib.crc32(b"town"))
    bm = bmesh.new()
    col = bm.verts.layers.float_color.new("Col")
    placed = []
    for _ in range(TOWN * 9 + 900):
        front = len(placed) >= TOWN                                    # loop 48: then low houses near the road
        if len(placed) >= TOWN + FRONT:
            break
        x, y = (rng.uniform(-820, -525), rng.uniform(-420, 760)) if front else (rng.uniform(-1900, -560), rng.uniform(-760, 1320))
        x, y = round(x / 34.0) * 34.0 + rng.uniform(-4, 4), round(y / 27.0) * 27.0 + rng.uniform(-3, 3)
        if math.hypot(x - palace[0], y - palace[1]) < 235 or (x > palace[0] and abs(y - 150 - (x + 330) * -0.178) < 34):
            continue                                                   # park and the avenue toward the zoo stay open
        if not front and terrain.value_noise(x, y, 210.0, 71) < -0.25 or any(abs(x - p[0]) < 17 and abs(y - p[1]) < 15 for p in placed):
            continue
        w, d, h = rng.uniform(8, 15), rng.uniform(8, 13), 3.3 * rng.choice((1, 1, 1, 2) if front else (1, 1, 2, 2, 2, 3, 4)) + 0.8
        z = height(x, y, zones)
        wall, roof = rng.choice(WALLS), rng.choice(ROOFS)
        for part, c in (((x - w / 2, y - d / 2, z - 2, x + w / 2, y + d / 2, z + h), wall),
                        ((x - w / 2 - 0.4, y - d / 2 - 0.4, z + h, x + w / 2 + 0.4, y + d / 2 + 0.4, z + h + 0.35), roof)):
            for f in box(bm, *part):
                for v in f.verts:
                    v[col] = (*c, 1.0)
        if not ctx_lite:
            facade(bm, col, x, y, w, d, z, h, wall, rng)
        placed.append((x, y))
    streets(bm, col, placed, zones)
    return bmesh_object("bg_town", bm, [mats["terrain"]], (0.0, 0.0, 0.0), "bg"), placed


def hedges(zones, mat):
    """Loop 46: low uneven hedges along about half of the field edges within 1.1 km of the zoo, so the fields have crisp borders."""
    bm = bmesh.new()
    col = bm.verts.layers.float_color.new("Col")
    count, step = 0, 9.0

    def open_ground(x, y):
        return (zone_gap(x, y, zones) > 40 and x > ROAD_X + 150 and y > -260)
    for di in range(-3, 3):
        for dj in range(-3, 3):
            turn = 0.5 * (terrain.hashed(di, dj, 61) - 0.5)
            c, s = math.cos(turn), math.sin(turn)
            cx, cy = (di - 0.37 + 0.5) * 700.0, (dj - 0.61 + 0.5) * 640.0
            u0, v0 = cx * c + cy * s, -cx * s + cy * c
            lines = []
            for j in range(math.floor((v0 - 480) / PLOT[1]), math.floor((v0 + 480) / PLOT[1]) + 1):
                off = PLOT[0] * terrain.hashed(j, di, 62)
                for i in range(math.floor((u0 + off - 520) / PLOT[0]), math.floor((u0 + off + 520) / PLOT[0]) + 1):
                    a = (i * PLOT[0] - off, j * PLOT[1])
                    if terrain.hashed(i * 3 + di, j * 5 + dj, 67) < 0.55:
                        lines.append((a, (a[0] + PLOT[0], a[1])))
                    if terrain.hashed(i * 7 + di, j * 3 + dj, 68) < 0.5:
                        lines.append((a, (a[0], a[1] + PLOT[1])))
            for a, b in lines:
                n = round(math.dist(a, b) / step)
                prev = None
                for k in range(n + 1):
                    t = k / n
                    wob = 1.6 * (terrain.hashed(k, round(a[0] + a[1]), 72) - 0.5)
                    u, v = a[0] + (b[0] - a[0]) * t + wob, a[1] + (b[1] - a[1]) * t + wob
                    x, y = u * c - v * s, u * s + v * c
                    if (math.floor(x / 700.0 + 0.37), math.floor(y / 640.0 + 0.61)) != (di, dj) or math.hypot(x - 150, y - 100) > 1100 or not open_ground(x, y) or terrain.hashed(k, round(a[0] * 3 + a[1]), 73) < 0.12:   # gaps
                        prev = None
                        continue
                    z, tall = height(x, y, zones), 0.9 + 2.0 * terrain.hashed(round(x), round(y), 69)
                    dx, dy = (b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)
                    px, py = -(dx * s + dy * c) * 1.6, (dx * c - dy * s) * 1.6
                    wide = 0.7 + 0.7 * terrain.hashed(round(y), round(x), 74)
                    px, py = px * wide, py * wide
                    tone = 0.75 + 0.6 * terrain.hashed(round(x), round(y), 70)
                    row = [((x + px, y + py, z - 0.3), 0.6), ((x + px * 0.1, y + py * 0.1, z + tall), 1.25), ((x - px, y - py, z - 0.3), 0.6)]
                    if prev:
                        for m in (0, 1):
                            vs = []
                            for (p, g), tn in ((prev[0][m], prev[1]), (row[m], tone), (row[m + 1], tone), (prev[0][m + 1], prev[1])):
                                w = bm.verts.new(p)
                                w[col] = (0.085 * g * tn, 0.150 * g * tn, 0.038 * g * tn, 1.0)
                                vs.append(w)
                            f = bm.faces.new(vs)
                            f.normal_update()
                            if f.normal.z < 0:
                                f.normal_flip()
                        count += 1
                    prev = (row, tone)
    return bmesh_object("bg_hedges", bm, [mat], (0.0, 0.0, 0.0), "bg"), count


def far_tree_sites(zones, houses, palace, cams):
    rng = random.Random(zlib.crc32(b"far trees"))
    out = []

    def ok(x, y):
        return (zone_gap(x, y, zones) > 34 and abs(x - ROAD_X) > ROAD_W and math.hypot(x - palace[0], y - palace[1]) > 95
                and all(math.hypot(x - c[0], y - c[1]) > 80 for c in cams) and not (x < -330 and abs(y - 120) < 26 and x > -470)
                and all(abs(x - h[0]) > 9.5 or abs(y - h[1]) > 8.5 for h in houses))
    y = ROAD_Y[0]
    while y < ROAD_Y[1]:                                               # avenue trees
        for s in (-1, 1):
            p = (ROAD_X + s * (ROAD_W / 2 + 4.2), y + rng.uniform(-3, 3))
            if rng.random() < 0.8 and ok(*p):
                out.append(p)
        y += 22.0
    for hx, hy in houses:                                             # loop 45: gardens and street trees in town
        for _ in range(2):
            p = (hx + rng.choice((-1, 1)) * rng.uniform(10.5, 15.5), hy + rng.uniform(-13, 13))
            if rng.random() < 0.6 and ok(*p):
                out.append(p)
    limit = FAR_TREES + len(out)
    while len(out) < limit:
        r = rng.random()
        x, y = 150 + 1150 * rng.gauss(0, 0.75), 100 + 1000 * rng.gauss(0, 0.75)
        if not (NEAR[0] + 30 < x < NEAR[2] - 30 and NEAR[1] + 30 < y < NEAR[3] - 30):
            continue
        _, edge = plot_of(x, y)
        if r < 0.6 and edge > 9.0 or r >= 0.6 and terrain.value_noise(x, y, 260.0, 64) < 0.2:
            continue                                                   # hedgerows, or clumps on the scrubland
        if ok(x, y):
            out.append((x, y))
    return out


def build(data, ctx):
    layout, zones, mats = data["layout"], data["layout"]["zones"], ctx["materials"]
    palace = next(lm["pos"] for lm in layout["landmarks"] if lm["id"] == "lm_mysore_palace")
    houses_obj, houses = town(palace, mats, zones, ctx["lite"])
    ctx["objects"] += [near_plain(zones, mats["terrain"], CELL * (2 if ctx["lite"] else 1)), far_plain(mats["terrain"]), road(mats), houses_obj]
    if not ctx["lite"]:
        hedge_obj, n = hedges(zones, mats["terrain"])
        ctx["objects"].append(hedge_obj)
        print(f"HEDGES {n} pieces")
    cams = [c["position"] for c in data["tour"]["eval_cameras"] + data["tour"]["check_cameras"]]
    ctx["far_trees"] = [(x, y, height(x, y, zones)) for x, y in far_tree_sites(zones, houses, palace, cams)]
    print("SURROUND_REPORT " + str({"houses": len(houses), "far_trees": len(ctx["far_trees"])}))
    return ctx
