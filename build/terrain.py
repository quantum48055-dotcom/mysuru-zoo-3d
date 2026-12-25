"""Terrain: one gridded ground per zone (5 m cells), a Karanji Lake basin with its water surface,
and a flat context ground around the zones (no overlap with them), reaching far past the horizon.

The shoreline is the layout ellipse scaled per angle by shore_scale(): a few seeded low harmonics,
pulled back (soft-min, so the joins are rounded) with a parabolic notch wherever a landmark or enclosure footprint (plus DRY_MARGIN)
would fall in the water, so the aviary and the watch tower stand on dry shore. Banks slope down
from the shoreline (sloped beach, then a steeper drop to the basin floor). Lake-zone grounds use one
vertex-coloured terrain material: each vertex blends grass to mud by its height, so the bank edge is a
smooth gradient instead of 5 m per-face material steps. The water surface follows the shoreline just inside it, so its rim hides under the bank.
"""
import math
import random

import bpy

from materials import PRESETS, TERRAIN_ATTR
from meshkit import link_object

GRID_M = 5.0
LAKE_DEPTH = 3.5      # basin floor
WATER_Z = -0.35       # water surface: 0.35 m below the shore, above the first basin ring
CONTEXT_TUCK = 3.0       # loop 28: the context ground runs this far under the zone edges ...
CONTEXT_Z = -0.06        # ... just below them, so 16-bit positions in the web GLB leave no crack
CONTEXT_RECT = (-25000.0, -25000.0, 25000.0, 25000.0)   # edge far below the horizon from every camera
SHORE_HARMONICS = ((2, 0.05), (3, 0.04), (4, 0.03), (5, 0.02), (7, 0.015))   # (k, amplitude)
SHORE_SAMPLES = 720
DRY_MARGIN = 8.0      # metres of dry ground kept around every footprint near the lake
NOTCH = 2.5           # parabolic notch stiffness (normalised radius per rad^2)
BANK_RR = 0.9         # normalised radius where the beach slope ends (z = -BANK_Z)
BANK_Z = 1.0
FLOOR_RR = 0.7        # normalised radius where the basin floor starts
WATER_RR = 0.985      # water rim, just inside the shoreline, below the bank surface
MUD_Z = -0.3          # vertex colour: grass at z >= 0, mud at z <= MUD_Z, smooth blend between
WET_D = (0.5, -10.5)   # loop 21: bank darkens to wet mud from this distance to the shoreline (m, inside < 0)
                        # down to full wet mud; 11 m ramp, wider than a 5 m grid cell (loop 20's z band made teeth)
WET_MUD = (0.075, 0.058, 0.038)   # loop 20: dark wet mud along the lake waterline (shoreline edge)
NOTCH_K = 0.06        # soft-min width (normalised radius) where a dry notch meets the shoreline
# Loop 23: zone/context seam. Every zone ground is vertex-coloured: the lawn colour gets a faint seeded
# mottle and, within a noise-varied band along the outer edge of the zone union, blends to the context
# colour, so it matches the context ground exactly where they meet (no colour step, no straight band).
EDGE_BAND = 70.0      # metres from the outer zone edge where the lawn starts to turn into the context ground
EDGE_JITTER = 0.55    # band width varies by +-55 % along the edge (seeded noise), so the blend line is ragged
GRID_FLAT_M = 5.0     # loop 31: back to 5 m so the lawn noise reads (meshopt pays for it)


def lake_of(layout):
    for lm in layout["landmarks"]:
        if lm.get("kind") == "lake":
            return lm
    return None


def lake_polar(x, y, lake):
    """(normalised radius, angle) of a point in the lake ellipse frame."""
    (cx, cy), (rx, ry) = lake["pos"], lake["radii"]
    u, v = (x - cx) / rx, (y - cy) / ry
    return math.hypot(u, v), math.atan2(v, u)


def footprint_points(item, margin, step=4.0):
    """Points around a rect (size) or circle (radius) footprint grown by margin."""
    (x, y) = item["pos"]
    if "size" in item:
        hx, hy = item["size"][0] / 2 + margin, item["size"][1] / 2 + margin
        n = max(2, int(2 * max(hx, hy) / step))
        pts = []
        for k in range(n + 1):
            t = -1.0 + 2.0 * k / n
            pts += [(x + t * hx, y - hy), (x + t * hx, y + hy), (x - hx, y + t * hy), (x + hx, y + t * hy)]
        return pts
    r = item.get("radius", 0.0) + margin
    return [(x + r * math.cos(2 * math.pi * k / 48), y + r * math.sin(2 * math.pi * k / 48)) for k in range(48)]


def dry_points(layout, lake):
    """Footprint samples that must stay dry: every landmark and enclosure except lake, islands, backdrops."""
    items = [lm for lm in layout["landmarks"] if lm.get("kind") not in ("lake", "island", "backdrop", "path")]
    items += layout.get("enclosures", [])
    pts = []
    for it in items:
        if "pos" not in it:
            continue
        for x, y in footprint_points(it, DRY_MARGIN):
            rho, th = lake_polar(x, y, lake)
            if rho < 1.6:
                pts.append((rho, th))
    return pts


def smin(a, b, k):
    """Polynomial soft minimum (<= min(a, b)), rounding the join over a width k."""
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25


def shore_table(layout, lake):
    """Shoreline scale per angle, sampled at SHORE_SAMPLES angles (deterministic: layout seed)."""
    rng = random.Random(layout.get("seed", 0) * 7 + 1)
    terms = [(k, a, rng.uniform(0.0, 2 * math.pi)) for k, a in SHORE_HARMONICS]
    dry = dry_points(layout, lake)
    table = []
    for i in range(SHORE_SAMPLES):
        th = -math.pi + 2 * math.pi * i / SHORE_SAMPLES
        s = 1.0 + sum(a * math.cos(k * th + ph) for k, a, ph in terms)
        for rho, tp in dry:
            d = math.atan2(math.sin(th - tp), math.cos(th - tp))
            s = smin(s, rho + NOTCH * d * d, NOTCH_K)
        table.append(s)
    return table


def shore_scale(th, table):
    f = (th + math.pi) / (2 * math.pi) * len(table)
    i = int(math.floor(f)) % len(table)
    t = f - math.floor(f)
    return table[i] * (1 - t) + table[(i + 1) % len(table)] * t


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ground_z(x, y, lake):
    if not lake:
        return 0.0
    rho, th = lake_polar(x, y, lake)
    if rho > 1.3:
        return 0.0
    rr = rho / shore_scale(th, lake["shore"])
    if rr >= 1.0:
        return 0.0
    if rr >= BANK_RR:
        return -BANK_Z * smooth((1.0 - rr) / (1.0 - BANK_RR))
    return -(BANK_Z + (LAKE_DEPTH - BANK_Z) * smooth((BANK_RR - rr) / (BANK_RR - FLOOR_RR)))


def shore_stats(lake):
    """Area (m^2) of the shoreline polygon and its scale range, for acceptance checks."""
    rx, ry = lake["radii"]
    tab = lake["shore"]
    area = 0.5 * rx * ry * sum(s * s for s in tab) * (2 * math.pi / len(tab))
    n = len(tab)
    pts = [(rx * s * math.cos(-math.pi + 2 * math.pi * i / n), ry * s * math.sin(-math.pi + 2 * math.pi * i / n))
           for i, s in enumerate(tab)]
    turns = []
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = pts[i - 1], pts[i], pts[(i + 1) % n]
        a1, a2 = math.atan2(by - ay, bx - ax), math.atan2(cy - by, cx - bx)
        turns.append(abs(math.degrees(math.atan2(math.sin(a2 - a1), math.cos(a2 - a1)))))
    return {"area_m2": round(area), "ellipse_m2": round(math.pi * rx * ry),
            "scale_min": round(min(tab), 3), "scale_max": round(max(tab), 3), "max_turn_deg": round(max(turns), 2)}


def mud_blend(z):
    return smooth(z / MUD_Z)


def shore_dist(x, y, lake):
    """Signed distance in metres from the shoreline along the lake radius (negative inside the lake)."""
    rho, th = lake_polar(x, y, lake)
    rx, ry = lake["radii"]
    return (rho - shore_scale(th, lake["shore"])) * math.hypot(rx * math.cos(th), ry * math.sin(th))


def wet_blend(x, y, lake):
    if not lake:
        return 0.0
    return smooth((shore_dist(x, y, lake) - WET_D[0]) / (WET_D[1] - WET_D[0]))


def noise2(x, y, seed):
    """Smooth deterministic value around 0 (about -1..1) from a few sine products."""
    return (0.5 * math.sin(x / 47.0 + seed) * math.cos(y / 61.0 + 0.7 * seed)
            + 0.3 * math.sin((x - y) / 29.0 + 1.9 * seed) + 0.2 * math.cos((x + 0.6 * y) / 17.0 + 2.3 * seed))


def rect_dist(x, y, r):
    dx = max(r[0] - x, 0.0, x - r[2])
    dy = max(r[1] - y, 0.0, y - r[3])
    return math.hypot(dx, dy)


def hashed(i, j, seed):
    """Lattice value in [0, 1) from an integer hash (same on every platform)."""
    h = (i * 374761393 + j * 668265263 + seed * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / 0x1000000


def value_noise(x, y, cell, seed):
    """Smooth seeded noise in [-1, 1] with features about `cell` metres wide."""
    u, v = x / cell, y / cell
    i, j = math.floor(u), math.floor(v)
    fu, fv = smooth(u - i), smooth(v - j)
    a = hashed(i, j, seed) * (1 - fu) + hashed(i + 1, j, seed) * fu
    b = hashed(i, j + 1, seed) * (1 - fu) + hashed(i + 1, j + 1, seed) * fu
    return 2.0 * (a + (b - a) * fv) - 1.0


LUSH, STRAW = (0.100, 0.200, 0.040), (0.330, 0.290, 0.120)   # loop 31: ends of the lawn's colour range


def lawn_colour(x, y, outside):
    """Lawn tone at (x, y). Loop 31: three noise scales (90, 28 and 11 m) push it between lush green and straw,
    with +-12 % brightness; then the loop 23 blend to the context colour near the outer zone edge."""
    lawn, ctx = PRESETS["ground"]["base_color"], PRESETS["context"]["base_color"]
    n = 0.5 * value_noise(x, y, 90.0, 11) + 0.32 * value_noise(x, y, 28.0, 12) + 0.18 * value_noise(x, y, 11.0, 13)
    to, k = (LUSH, min(1.0, -1.7 * n)) if n < 0 else (STRAW, min(1.0, 1.35 * n))
    v = 1.0 + 0.12 * value_noise(x, y, 17.0, 14) + 0.06 * value_noise(x, y, 7.0, 15)
    c = [(a + (b - a) * k) * v for a, b in zip(lawn, to)]
    d = min(rect_dist(x, y, r) for r in outside) if outside else 1e9
    w = EDGE_BAND * (1.0 + EDGE_JITTER * noise2(x, y, 5.3))
    t = smooth(1.0 - d / w)
    return [a + (b - a) * t for a, b in zip(c, ctx)]


def grid_mesh(name, rect, lake, mat, terrain=None, grass=None, mud=None, outside=None):
    """Zone ground on a GRID_M grid (GRID_FLAT_M where it stays flat). With a terrain material it gets a
    per-vertex "Col" attribute: mottled lawn blending to the context colour at the outer zone edge
    (loop 23), then to mud by height and to wet mud by shoreline distance (smooth bank edge)."""
    x0, y0, x1, y1 = rect
    nx, ny = max(1, round((x1 - x0) / GRID_M)), max(1, round((y1 - y0) / GRID_M))
    if not any(ground_z(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, lake) < 0.0
               for j in range(ny + 1) for i in range(nx + 1)):
        nx, ny = max(1, round((x1 - x0) / GRID_FLAT_M)), max(1, round((y1 - y0) / GRID_FLAT_M))
    verts = []
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * j / ny
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            verts.append((x, y, ground_z(x, y, lake)))
    faces = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i)
             for j in range(ny) for i in range(nx)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    if terrain is not None:
        mesh.materials.append(terrain)
        attr = mesh.color_attributes.new(TERRAIN_ATTR, "FLOAT_COLOR", "POINT")
        for k, v in enumerate(verts):
            t, w = mud_blend(v[2]), wet_blend(v[0], v[1], lake)
            g0 = lawn_colour(v[0], v[1], outside)
            c = [g + (m - g) * t for g, m in zip(g0, mud)]
            attr.data[k].color = tuple(a + (b - a) * w for a, b in zip(c, WET_MUD)) + (1.0,)
    else:
        mesh.materials.append(mat)
    return mesh


def zone_ground(zone, lake, mats, outside):
    mesh = grid_mesh("ground_" + zone["id"], zone["rect"], lake, mats["ground"], mats["terrain"],
                     PRESETS["ground"]["base_color"], PRESETS["bank"]["base_color"], outside)
    return link_object("ground_" + zone["id"], mesh, (0.0, 0.0, 0.0), zone["id"], smooth=True)


def context_rects(zones, outer):
    """Cover outer minus the union of zone rects with rectangles, by vertical strips between x breaks."""
    xs = sorted({outer[0], outer[2]} | {v for z in zones for v in (z["rect"][0], z["rect"][2])})
    rects = []
    for xa, xb in zip(xs, xs[1:]):
        xm = (xa + xb) / 2
        spans = sorted((z["rect"][1], z["rect"][3]) for z in zones if z["rect"][0] <= xm <= z["rect"][2])
        y = outer[1]
        for ya, yb in spans:
            if ya > y:
                rects.append((xa, y, xb, ya))
            y = max(y, yb)
        if y < outer[3]:
            rects.append((xa, y, xb, outer[3]))
    return rects


def merged_rects(zones):
    """Bounding rect of touching zones that share a y range, so tucking the context under the zones
    leaves no slits between neighbours."""
    rows = {}
    for z in zones:
        x0, y0, x1, y1 = z["rect"]
        if (y0, y1) in rows:
            r = rows[(y0, y1)]
            rows[(y0, y1)] = [min(r[0], x0), y0, max(r[2], x1), y1]
        else:
            rows[(y0, y1)] = [x0, y0, x1, y1]
    return [{"rect": r} for r in rows.values()]


def context_ground(zones, mat):
    verts, faces = [], []
    shrunk = [{"rect": [z["rect"][0] + CONTEXT_TUCK, z["rect"][1] + CONTEXT_TUCK, z["rect"][2] - CONTEXT_TUCK,
                        z["rect"][3] - CONTEXT_TUCK]} for z in merged_rects(zones)]
    for x0, y0, x1, y1 in context_rects(shrunk, CONTEXT_RECT):
        k = len(verts)
        verts += [(x0, y0, CONTEXT_Z), (x1, y0, CONTEXT_Z), (x1, y1, CONTEXT_Z), (x0, y1, CONTEXT_Z)]
        faces.append((k, k + 1, k + 2, k + 3))
    mesh = bpy.data.meshes.new("ground_context")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    return link_object("ground_context", mesh, (0.0, 0.0, 0.0), None)


# Loop 16: water colour by fake depth, from a lighter shallow rim to a deep centre (radial fraction, colour).
# Enclosure pools still use these fractions; the lake uses LAKE_SHELF (loop 20).
WATER_RINGS = ((1.0, (0.140, 0.190, 0.150)), (0.90, (0.065, 0.120, 0.110)), (0.74, (0.026, 0.068, 0.074)),
               (0.50, (0.016, 0.048, 0.060)), (0.0, (0.012, 0.038, 0.052)))
# Loop 20: lake colour by distance from the water rim in metres, then the centre. Loop 21: the bank meets the
# water about 7-8 m inside the rim, so the rings start there: warm shallows at the visible edge, a light
# teal-green band over the first ~50 m (strong enough for the high camera), then deeper blue-green water.
LAKE_SHELF = ((0.0, (0.190, 0.190, 0.120)), (7.0, (0.190, 0.190, 0.120)), (16.0, (0.150, 0.250, 0.170)),
              (32.0, (0.110, 0.225, 0.180)), (55.0, (0.072, 0.180, 0.162)), (85.0, (0.046, 0.130, 0.130)),
              (130.0, (0.028, 0.082, 0.094)))
LAKE_CENTRE = (0.016, 0.050, 0.064)
LAKE_SEGMENTS = 240       # loop 20: 240 segments per ring
DRIFT = 0.22              # loop 20: low-frequency colour drift (sediment / sky patches) past the shallow band


def drift(x, y):
    """Seeded smooth colour factor around 1, so open water is not one flat tone (deterministic)."""
    return 1.0 + DRIFT * (0.6 * math.sin(x / 41.0 + 1.3) * math.cos(y / 57.0 + 0.4)
                          + 0.4 * math.sin((x + y) / 23.0 + 2.2))


def lake_water(lake, mat, segments=LAKE_SEGMENTS):
    """Water surface following the shoreline at WATER_RR, where the bank is still above the water,
    so its rim hides under the bank. Rings are set by distance from the rim in metres (LAKE_SHELF):
    a warm shallow band over mud, a teal shelf, then deeper blue-green water, each vertex with a
    gentle seeded drift past the shallow band (COLOR_0 in the GLB)."""
    rx, ry = lake["radii"]
    verts, faces, cols = [], [], []
    for r, (d, col) in enumerate(LAKE_SHELF):
        for k in range(segments):
            th = -math.pi + 2 * math.pi * k / segments
            ex, ey = rx * math.cos(th), ry * math.sin(th)
            rim = shore_scale(th, lake["shore"]) * WATER_RR
            f = max(0.05, 1.0 - d / (rim * math.hypot(ex, ey)))
            x, y = ex * rim * f, ey * rim * f
            verts.append((x, y, 0.0))
            k_drift = drift(x, y) if d > 10.0 else 1.0
            cols.append(tuple(min(1.0, c * k_drift) for c in col))
        if r:
            a, b = (r - 1) * segments, r * segments
            faces += [(a + k, a + (k + 1) % segments, b + (k + 1) % segments, b + k) for k in range(segments)]
    c = len(verts)
    verts.append((0.0, 0.0, 0.0))
    cols.append(LAKE_CENTRE)
    last = (len(LAKE_SHELF) - 1) * segments
    faces += [(last + k, last + (k + 1) % segments, c) for k in range(segments)]
    mesh = bpy.data.meshes.new(lake["id"])
    mesh.from_pydata(verts, [], faces)
    attr = mesh.color_attributes.new(TERRAIN_ATTR, "FLOAT_COLOR", "POINT")
    for i, col in enumerate(cols):
        attr.data[i].color = (*col, 1.0)
    mesh.materials.append(mat)
    return link_object(lake["id"], mesh, (lake["pos"][0], lake["pos"][1], WATER_Z), lake["zone"], lake["id"])


def build(data, ctx):
    layout = data["layout"]
    lake = lake_of(layout)
    if lake:
        lake = dict(lake, shore=shore_table(layout, lake))
        ctx["lake_shore"] = shore_stats(lake)
        ctx["lake"] = lake                                    # paths check walks stay on dry ground
        print("LAKE_SHORE " + str(ctx["lake_shore"]))
    zones = [z for z in layout["zones"] if z["id"] in ctx["zones"]]
    outside = context_rects(layout["zones"], CONTEXT_RECT)
    ctx["objects"] += [zone_ground(z, lake, ctx["materials"], outside) for z in zones]
    ctx["objects"].append(context_ground(layout["zones"], ctx["materials"]["context"]))
    if lake and lake["zone"] in ctx["zones"]:
        ctx["objects"].append(lake_water(lake, ctx["materials"]["water_vc"]))
    return ctx
