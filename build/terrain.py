"""Terrain: one gridded ground per zone (5 m cells), a Karanji Lake basin with its water surface,
and a flat context ground around the zones (no overlap with them), reaching far past the horizon.

The shoreline is the layout ellipse scaled per angle by shore_scale(): a few seeded low harmonics,
pulled back with a parabolic notch wherever a landmark or enclosure footprint (plus DRY_MARGIN)
would fall in the water, so the aviary and the watch tower stand on dry shore. Banks slope down
from the shoreline (sloped beach, then a steeper drop to the basin floor); bank faces get the bank
(mud) material. The water surface follows the shoreline just inside it, so its rim hides under the bank.
"""
import math
import random

import bpy

from meshkit import link_object

GRID_M = 5.0
LAKE_DEPTH = 3.5      # basin floor
WATER_Z = -0.35       # water surface: 0.35 m below the shore, above the first basin ring
CONTEXT_RECT = (-25000.0, -25000.0, 25000.0, 25000.0)   # edge far below the horizon from every camera
SHORE_HARMONICS = ((2, 0.05), (3, 0.04), (4, 0.03), (5, 0.02), (7, 0.015))   # (k, amplitude)
SHORE_SAMPLES = 720
DRY_MARGIN = 8.0      # metres of dry ground kept around every footprint near the lake
NOTCH = 2.5           # parabolic notch stiffness (normalised radius per rad^2)
BANK_RR = 0.9         # normalised radius where the beach slope ends (z = -BANK_Z)
BANK_Z = 1.0
FLOOR_RR = 0.7        # normalised radius where the basin floor starts
WATER_RR = 0.985      # water rim, just inside the shoreline, below the bank surface
EARTH_Z = -0.02       # ground faces dipping below this get the bank material (beach, bed)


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
            s = min(s, rho + NOTCH * d * d)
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
    return {"area_m2": round(area), "ellipse_m2": round(math.pi * rx * ry),
            "scale_min": round(min(tab), 3), "scale_max": round(max(tab), 3)}


def grid_mesh(name, rect, lake, mat, earth=None):
    x0, y0, x1, y1 = rect
    nx, ny = max(1, round((x1 - x0) / GRID_M)), max(1, round((y1 - y0) / GRID_M))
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
    mesh.materials.append(mat)
    if earth is not None and any(v[2] < EARTH_Z for v in verts):
        mesh.materials.append(earth)
        for poly, f in zip(mesh.polygons, faces):
            if min(verts[k][2] for k in f) < EARTH_Z:
                poly.material_index = 1
    return mesh


def zone_ground(zone, lake, mat, earth=None):
    mesh = grid_mesh("ground_" + zone["id"], zone["rect"], lake, mat, earth)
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


def context_ground(zones, mat):
    verts, faces = [], []
    for x0, y0, x1, y1 in context_rects(zones, CONTEXT_RECT):
        k = len(verts)
        verts += [(x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0), (x0, y1, 0.0)]
        faces.append((k, k + 1, k + 2, k + 3))
    mesh = bpy.data.meshes.new("ground_context")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    return link_object("ground_context", mesh, (0.0, 0.0, 0.0), None)


def lake_water(lake, mat, segments=360):
    """Water surface following the shoreline at WATER_RR, where the bank is still above the water,
    so its rim hides under the bank."""
    rx, ry = lake["radii"]
    verts = []
    for k in range(segments):
        th = -math.pi + 2 * math.pi * k / segments
        s = shore_scale(th, lake["shore"]) * WATER_RR
        verts.append((rx * s * math.cos(th), ry * s * math.sin(th), 0.0))
    mesh = bpy.data.meshes.new(lake["id"])
    mesh.from_pydata(verts, [], [tuple(range(segments))])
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
    ctx["objects"] += [zone_ground(z, lake, ctx["materials"]["ground"], ctx["materials"]["bank"]) for z in zones]
    ctx["objects"].append(context_ground(layout["zones"], ctx["materials"]["context"]))
    if lake and lake["zone"] in ctx["zones"]:
        ctx["objects"].append(lake_water(lake, ctx["materials"]["water"]))
    return ctx
