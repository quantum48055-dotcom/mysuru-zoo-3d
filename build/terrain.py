"""Terrain: one gridded ground per zone (10 m cells), a Karanji Lake basin with its water surface,
and a flat context ground around the zones (no overlap with them). P1 adds real relief."""
import bpy

from meshkit import link_object

GRID_M = 5.0
SHORE_DROP = 0.9      # ground just inside the shoreline, metres below 0
LAKE_DEPTH = 3.5      # basin floor
WATER_Z = -0.35       # water surface: 0.35 m below the shore, above the first basin ring
CONTEXT_RECT = (-3500.0, -4500.0, 4000.0, 3500.0)


def lake_of(layout):
    for lm in layout["landmarks"]:
        if lm.get("kind") == "lake":
            return lm
    return None


def ground_z(x, y, lake):
    if not lake:
        return 0.0
    (cx, cy), (rx, ry) = lake["pos"], lake["radii"]
    r = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
    if r >= 1.0:
        return 0.0
    t = min(1.0, (1.0 - r) * 4.0)          # full depth from r = 0.75 inwards
    return -(SHORE_DROP + (LAKE_DEPTH - SHORE_DROP) * t)


def grid_mesh(name, rect, lake, mat):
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
    return mesh


def zone_ground(zone, lake, mat):
    mesh = grid_mesh("ground_" + zone["id"], zone["rect"], lake, mat)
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


def lake_water(lake, mat, segments=128):
    """Elliptical water surface, 1 % larger than the shoreline so its rim hides under the shore."""
    import math
    rx, ry = lake["radii"][0] * 1.01, lake["radii"][1] * 1.01
    verts = [(rx * math.cos(2 * math.pi * k / segments), ry * math.sin(2 * math.pi * k / segments), 0.0)
             for k in range(segments)]
    mesh = bpy.data.meshes.new(lake["id"])
    mesh.from_pydata(verts, [], [tuple(range(segments))])
    mesh.materials.append(mat)
    return link_object(lake["id"], mesh, (lake["pos"][0], lake["pos"][1], WATER_Z), lake["zone"], lake["id"])


def build(data, ctx):
    layout = data["layout"]
    lake = lake_of(layout)
    zones = [z for z in layout["zones"] if z["id"] in ctx["zones"]]
    ctx["objects"] += [zone_ground(z, lake, ctx["materials"]["ground"]) for z in zones]
    ctx["objects"].append(context_ground(layout["zones"], ctx["materials"]["context"]))
    if lake and lake["zone"] in ctx["zones"]:
        ctx["objects"].append(lake_water(lake, ctx["materials"]["water"]))
    return ctx
