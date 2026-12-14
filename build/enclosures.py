"""Moated enclosures from data/layout.json "enclosures", dressed per species from data/species.json
"habitat" (loop 17). Open enclosures with moats, not cages. Each enclosure is two objects:
  - <id> (origin at its layout pos): a low visitor-side kerb wall (stone), a water moat ring of
    moat_width (water top 0.15 m above ground, never coplanar with it), stone retaining walls for the
    pad, a night house with a tiled roof at the back (north-east) corner, pools with a stone rim;
  - floor_<id>: the pad's top as a seeded grid (vertex-coloured terrain material, one draw call) with a
    per-species floor tone (mud, dry, grass, sand) mottled by low-frequency waves, dipped dark mud
    wallows, a worn patch at the house door, and the pad's dressing painted in the same mesh: boulders,
    fallen logs, timber climbing frames (primates) and a raised hay feeder (giraffes).
features() is the one source for where every feature sits; fauna.py places animals clear of it.
Functions only; deterministic (fixed seeds from the layout seed and the enclosure id)."""
import math
import random
import zlib

import bmesh
from mathutils import Matrix

from meshkit import bmesh_object, box, cone, ring

KERB_W, KERB_H = 0.5, 1.1
WATER_TOP = 0.15
PAD_TOP = 1.0
SOIL = 0.5                 # floor skirt depth: retaining walls stop at PAD_TOP - SOIL (below the deepest wallow)
CELL = 2.0                 # floor grid spacing, metres
COL_ATTR = "Col"
M_STONE, M_WATER, M_PLASTER, M_ROOF = range(4)
HOUSE_H, ROOF_T, ROOF_OVER = 3.2, 0.4, 0.6

FLOORS = {   # linear RGB: base tone, second tone mixed in by the mottle waves
    "mud": ((0.24, 0.16, 0.10), (0.15, 0.115, 0.07)),
    "dry": ((0.43, 0.31, 0.17), (0.29, 0.28, 0.13)),
    "grass": ((0.12, 0.20, 0.055), (0.25, 0.24, 0.10)),
    "sand": ((0.50, 0.42, 0.28), (0.39, 0.35, 0.23)),
}
WORN = (0.30, 0.22, 0.14)
WALLOW = (0.09, 0.065, 0.04)
ROCK = (0.17, 0.155, 0.135)
TIMBER = (0.24, 0.15, 0.075)
HAY = (0.34, 0.29, 0.11)
WALLOW_DEPTH = 0.3


def habitat_of(en, species):
    """Habitat block of the enclosure's first species that has one (species: data/species.json)."""
    by_id = {s["id"]: s for s in species.get("species", [])}
    for sp in en.get("species", []):
        if "habitat" in by_id.get(sp, {}):
            return by_id[sp]["habitat"]
    return {"floor": "dry"}


def pad_local(en):
    w, d = en["size"]
    moat = en.get("moat_width", 6)
    ix, iy = w / 2 - KERB_W, d / 2 - KERB_W
    return (-ix + moat, -iy + moat, ix - moat, iy - moat)


def house_local(en, hab):
    """Night house walls (x0, y0, x1, y1, height) in the pad's north-east corner."""
    x0, y0, x1, y1 = pad_local(en)
    w, d = en["size"]
    h = hab.get("house", {})
    hw = h.get("w", min(10.0, max(5.0, w * 0.14)))
    hd = h.get("d", min(6.0, max(4.0, d * 0.12)))
    hx1, hy1 = x1 - 2.0, y1 - 2.0
    return (hx1 - hw, hy1 - hd, hx1, hy1, h.get("h", HOUSE_H))


def features(en, hab):
    """Every pad feature in enclosure-local metres: pools/wallows (cx, cy, r), rocks (cx, cy, r, h),
    logs (cx, cy, half_len, r, angle), frames/feeders (cx, cy, r). Seeded, so fauna sees the same list."""
    x0, y0, x1, y1 = pad_local(en)
    sx, sy, short = x1 - x0, y1 - y0, min(x1 - x0, y1 - y0)

    def at(f):
        return x0 + sx * f["at"][0], y0 + sy * f["at"][1]
    out = {"pools": [(*at(p), p["r"] * short) for p in hab.get("pools", [])],
           "wallows": [(*at(p), p["r"] * short) for p in hab.get("wallows", [])],
           "frames": [(*at(f), 3.2) for f in hab.get("frames", [])],
           "feeders": [(*at(f), 1.2) for f in hab.get("feeders", [])],
           "rocks": [], "logs": []}
    hx0, hy0, hx1, hy1, _ = house_local(en, hab)
    taken = [(c[0], c[1], c[2] + 1.0) for k in ("pools", "wallows", "frames", "feeders") for c in out[k]]
    rng = random.Random(zlib.crc32(("habitat:%s" % en["id"]).encode()))

    def free(cx, cy, r):
        if not (x0 + r + 1.5 <= cx <= x1 - r - 1.5 and y0 + r + 1.5 <= cy <= y1 - r - 1.5):
            return False
        if hx0 - r - 2.0 <= cx <= hx1 + r + 2.0 and hy0 - r - 2.0 <= cy <= hy1 + r + 2.0:
            return False
        return all(math.hypot(cx - t[0], cy - t[1]) > r + t[2] + 1.0 for t in taken)
    for _ in range(hab.get("rocks", 0)):   # boulders hug the pad edge, in a loose group
        for _ in range(200):
            edge = rng.random()
            cx = x0 + 2.5 + (sx - 5.0) * (edge if edge < 0.5 else rng.random() * 0.3)
            cy = y0 + 2.5 + (sy - 5.0) * (rng.random() * 0.35)
            r = rng.uniform(0.9, 1.9)
            if free(cx, cy, r):
                out["rocks"].append((cx, cy, r, r * rng.uniform(0.55, 0.85)))
                taken.append((cx, cy, r))
                break
    for _ in range(hab.get("logs", 0)):
        for _ in range(200):
            cx, cy = x0 + sx * rng.uniform(0.15, 0.85), y0 + sy * rng.uniform(0.12, 0.6)
            hl, r, a = rng.uniform(2.2, 3.4), rng.uniform(0.22, 0.32), rng.uniform(0.0, math.pi)
            if free(cx, cy, hl):
                out["logs"].append((cx, cy, hl, r, a))
                taken.append((cx, cy, hl))
                break
    return out


def obstacles_world(en, hab):
    """Plan-view keep-outs for fauna, world coords: circles (x, y, r) and the house rect (with roof)."""
    px, py = en["pos"]
    f = features(en, hab)
    circles = [(px + c[0], py + c[1], c[2]) for k in ("pools", "wallows", "frames", "feeders", "rocks")
               for c in f[k]]
    circles += [(px + lg[0], py + lg[1], lg[2]) for lg in f["logs"]]
    hx0, hy0, hx1, hy1, _ = house_local(en, hab)
    house = (px + hx0 - ROOF_OVER, py + hy0 - ROOF_OVER, px + hx1 + ROOF_OVER, py + hy1 + ROOF_OVER)
    return circles, house


# --- enclosure shell (stone, water, plaster, roof) -------------------------------------------------

def night_house(bm, en, hab):
    hx0, hy0, hx1, hy1, h = house_local(en, hab)
    box(bm, hx0, hy0, PAD_TOP - 0.05, hx1, hy1, PAD_TOP + h, M_PLASTER)
    box(bm, hx0 - ROOF_OVER, hy0 - ROOF_OVER, PAD_TOP + h, hx1 + ROOF_OVER, hy1 + ROOF_OVER, PAD_TOP + h + ROOF_T, M_ROOF)
    if h > 5.0:   # tall (giraffe) house: a tall dark doorway on the south face, proud of the wall
        dw = min(3.0, (hx1 - hx0) * 0.3)
        cx = (hx0 + hx1) / 2
        box(bm, cx - dw / 2, hy0 - 0.12, PAD_TOP, cx + dw / 2, hy0 + 0.05, PAD_TOP + h * 0.78, M_ROOF)


def pool(bm, cx, cy, r):
    cone(bm, cx, cy, PAD_TOP - 0.05, PAD_TOP + 0.12, r + 0.6, r + 0.6, segments=20, mat_index=M_STONE)   # rim
    cone(bm, cx, cy, PAD_TOP - 0.05, PAD_TOP + 0.16, r, r, segments=20, mat_index=M_WATER)              # water


def enclosure(en, hab, mats):
    w, d = en["size"]
    moat = en.get("moat_width", 6)
    hx, hy = w / 2, d / 2
    bm = bmesh.new()
    ring(bm, -hx, -hy, hx, hy, KERB_W, -0.5, KERB_H, M_STONE)
    ix, iy = hx - KERB_W, hy - KERB_W
    ring(bm, -ix, -iy, ix, iy, moat, -0.5, WATER_TOP, M_WATER)
    pad = pad_local(en)
    box(bm, pad[0], pad[1], -0.5, pad[2], pad[3], PAD_TOP - SOIL, M_STONE)
    night_house(bm, en, hab)
    for p in features(en, hab)["pools"]:
        pool(bm, *p)
    names = ("stone", "water", "plaster", "roof")
    return bmesh_object(en["id"], bm, [mats[n] for n in names], en["pos"], en["zone"], en["id"])


# --- floor and dressing (one vertex-coloured mesh) --------------------------------------------------

def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def mottle(x, y, phase):
    """Smooth 0..1 field from three seeded waves (deterministic, no noise library)."""
    v = (math.sin(x * 0.21 + phase[0]) * math.cos(y * 0.18 + phase[1])
         + 0.7 * math.sin((x + y) * 0.43 + phase[2]) + 0.45 * math.sin((x - y) * 0.87 + phase[3]))
    return max(0.0, min(1.0, 0.5 + v / 3.2))


def floor_grid(bm, col, en, hab, f, rng):
    x0, y0, x1, y1 = pad_local(en)
    hx0, hy0, hx1, hy1, _ = house_local(en, hab)
    door = ((hx0 + hx1) / 2, hy0 - 1.0)
    base, alt = FLOORS[hab.get("floor", "dry")]
    phase = [rng.uniform(0.0, 6.283) for _ in range(4)]
    nx, ny = max(2, round((x1 - x0) / CELL)), max(2, round((y1 - y0) / CELL))
    grid = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
            z, c = PAD_TOP, mix(base, alt, max(0.0, min(1.0, mottle(x, y, phase) + rng.uniform(-0.12, 0.12))))
            dd = math.hypot(x - door[0], y - door[1])
            if dd < 7.0:   # worn track at the house door
                c = mix(c, WORN, 0.55 * (1.0 - dd / 7.0))
            for wx, wy, wr in f["wallows"]:
                t = 1.0 - math.hypot(x - wx, y - wy) / wr
                if t > 0.0:
                    s = t * t * (3 - 2 * t)
                    z -= WALLOW_DEPTH * s
                    c = mix(c, WALLOW, min(1.0, s * 1.6))
                elif t > -0.6:   # splashed rim
                    c = mix(c, WALLOW, 0.35 * (1.0 + t / 0.6))
            on_edge = i in (0, nx) or j in (0, ny)
            v = bm.verts.new((x, y, PAD_TOP if on_edge else z))
            v[col] = (*c, 1.0)
            row.append(v)
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    # soil skirt down to the retaining walls
    edges = ([grid[0][i] for i in range(nx + 1)] + [grid[j][nx] for j in range(1, ny + 1)]
             + [grid[ny][i] for i in range(nx - 1, -1, -1)] + [grid[j][0] for j in range(ny - 1, 0, -1)])
    low = []
    for v in edges:
        u = bm.verts.new((v.co.x, v.co.y, PAD_TOP - SOIL))
        u[col] = (*mix(base, WORN, 0.5), 1.0)
        low.append(u)
    n = len(edges)
    for k in range(n):
        bm.faces.new((low[k], low[(k + 1) % n], edges[(k + 1) % n], edges[k]))


def paint(verts, col, c):
    for v in verts:
        v[col] = (*c, 1.0)


def part_verts(faces):
    return {v for fc in faces for v in fc.verts}


def boulder(bm, col, cx, cy, r, h, rng):
    vs = part_verts(cone(bm, cx, cy, PAD_TOP - 0.2, PAD_TOP + h, r, r * 0.45, segments=7, mat_index=0))
    for v in sorted(vs, key=lambda v: (round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4))):
        if v.co.z > PAD_TOP:
            v.co.x += rng.uniform(-0.18, 0.18) * r
            v.co.y += rng.uniform(-0.18, 0.18) * r
            v.co.z += rng.uniform(-0.12, 0.08) * h
    shade = rng.uniform(0.85, 1.12)
    paint(vs, col, tuple(min(1.0, k * shade) for k in ROCK))


def log(bm, col, cx, cy, hl, r, a):
    vs = part_verts(cone(bm, 0.0, 0.0, -hl, hl, r, r * 0.85, segments=8, mat_index=0))
    m = Matrix.Translation((cx, cy, PAD_TOP + r * 0.8)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
    bmesh.ops.transform(bm, matrix=m, verts=list(vs))
    paint(vs, col, TIMBER)


def climbing_frame(bm, col, cx, cy, r):
    """Four poles, two decks and rope-like rails: a plain timber frame for primates."""
    vs = set()
    corners = [(cx - r * 0.7, cy - r * 0.7), (cx + r * 0.7, cy - r * 0.7), (cx + r * 0.7, cy + r * 0.7), (cx - r * 0.7, cy + r * 0.7)]
    for k, (px, py) in enumerate(corners):
        vs |= part_verts(cone(bm, px, py, PAD_TOP - 0.1, PAD_TOP + (6.0 if k % 2 else 5.0), 0.16, 0.13, segments=6))
    vs |= part_verts(box(bm, cx - r * 0.8, cy - r * 0.8, PAD_TOP + 2.4, cx + r * 0.1, cy + r * 0.8, PAD_TOP + 2.6))
    vs |= part_verts(box(bm, cx - r * 0.1, cy - r * 0.8, PAD_TOP + 4.0, cx + r * 0.8, cy + r * 0.8, PAD_TOP + 4.2))
    for z in (3.6, 5.2):
        vs |= part_verts(box(bm, cx - r * 0.75, cy - r * 0.72, PAD_TOP + z, cx + r * 0.75, cy - r * 0.64, PAD_TOP + z + 0.1))
        vs |= part_verts(box(bm, cx - r * 0.75, cy + r * 0.64, PAD_TOP + z, cx + r * 0.75, cy + r * 0.72, PAD_TOP + z + 0.1))
    paint(vs, col, TIMBER)


def feeder(bm, col, cx, cy, r):
    """Raised hay feeder at giraffe browse height (basket 4.0-4.8 m above the pad)."""
    pole = part_verts(cone(bm, cx, cy, PAD_TOP - 0.1, PAD_TOP + 4.0, 0.18, 0.15, segments=8))
    paint(pole, col, TIMBER)
    basket = part_verts(cone(bm, cx, cy, PAD_TOP + 4.0, PAD_TOP + 4.8, r * 0.55, r, segments=8))
    paint(basket, col, HAY)


def floor(en, hab, mats):
    rng = random.Random(zlib.crc32(("floor:%s" % en["id"]).encode()))
    f = features(en, hab)
    bm = bmesh.new()
    col = bm.verts.layers.float_color.new(COL_ATTR)
    floor_grid(bm, col, en, hab, f, rng)
    for b in f["rocks"]:
        boulder(bm, col, *b, rng)
    for lg in f["logs"]:
        log(bm, col, *lg)
    for fr in f["frames"]:
        climbing_frame(bm, col, *fr)
    for fd in f["feeders"]:
        feeder(bm, col, *fd)
    return bmesh_object("floor_" + en["id"], bm, [mats["terrain"]], en["pos"], en["zone"])


def build(data, ctx):
    report = {}
    for en in data["layout"].get("enclosures", []):
        if en.get("zone") in ctx["zones"] and en.get("barrier", "moat") == "moat":
            hab = habitat_of(en, data.get("species", {}))
            ctx["objects"].append(enclosure(en, hab, ctx["materials"]))
            ctx["objects"].append(floor(en, hab, ctx["materials"]))
            f = features(en, hab)
            report[en["id"]] = {"floor": hab.get("floor", "dry"), "house_h": house_local(en, hab)[4],
                                **{k: len(v) for k, v in f.items() if v}}
    ctx["habitats"] = report
    print("HABITAT_REPORT " + str(report))
    return ctx
