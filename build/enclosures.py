"""Moated enclosures from data/layout.json "enclosures" (P1 blockout). Open enclosures with moats,
not cages: each is one object named by its layout id, origin at its layout pos, built from
  - a low visitor-side kerb wall on the outer edge (stone),
  - a water moat ring of moat_width (water top 0.15 m above ground, never coplanar with it),
  - a raised earth pad with stone retaining walls,
  - a small night house with a tiled roof at the back (north) edge, for scale,
  - a pond on the pad for wading species (hippo, water birds).
Functions only; deterministic (boxes and frustums)."""
import bmesh

from meshkit import bmesh_object, box, box_top, cone, ring

KERB_W, KERB_H = 0.5, 1.1
WATER_TOP = 0.15
PAD_TOP = 1.0
POND_SPECIES = {"hippo", "pelican", "spoonbill"}
M_STONE, M_EARTH, M_WATER, M_PLASTER, M_ROOF = range(5)


def night_house(bm, pad, size):
    """Holding house tucked into the pad's north-east corner; footprint scales with the pad."""
    x0, y0, x1, y1 = pad
    w, d = min(10.0, max(5.0, size[0] * 0.14)), min(6.0, max(4.0, size[1] * 0.12))
    hx1, hy1 = x1 - 2.0, y1 - 2.0
    hx0, hy0 = hx1 - w, hy1 - d
    box(bm, hx0, hy0, PAD_TOP - 0.05, hx1, hy1, PAD_TOP + 3.2, M_PLASTER)
    box(bm, hx0 - 0.6, hy0 - 0.6, PAD_TOP + 3.2, hx1 + 0.6, hy1 + 0.6, PAD_TOP + 3.6, M_ROOF)


def pond(bm, pad):
    x0, y0, x1, y1 = pad
    r = 0.28 * min(x1 - x0, y1 - y0)
    cx, cy = x0 + (x1 - x0) * 0.4, y0 + (y1 - y0) * 0.4
    cone(bm, cx, cy, PAD_TOP - 0.05, PAD_TOP + 0.12, r + 0.6, r + 0.6, segments=16, mat_index=M_STONE)   # rim
    cone(bm, cx, cy, PAD_TOP - 0.05, PAD_TOP + 0.16, r, r, segments=16, mat_index=M_WATER)              # water


def enclosure(en, mats):
    w, d = en["size"]
    moat = en.get("moat_width", 6)
    hx, hy = w / 2, d / 2
    bm = bmesh.new()
    ring(bm, -hx, -hy, hx, hy, KERB_W, -0.5, KERB_H, M_STONE)
    ix, iy = hx - KERB_W, hy - KERB_W
    ring(bm, -ix, -iy, ix, iy, moat, -0.5, WATER_TOP, M_WATER)
    pad = (-ix + moat, -iy + moat, ix - moat, iy - moat)
    box_top(bm, pad[0], pad[1], -0.5, pad[2], pad[3], PAD_TOP, M_STONE, M_EARTH)
    night_house(bm, pad, en["size"])
    if POND_SPECIES & set(en.get("species", [])):
        pond(bm, pad)
    names = ("stone", "earth", "water", "plaster", "roof")
    return bmesh_object(en["id"], bm, [mats[n] for n in names], en["pos"], en["zone"], en["id"])


def build(data, ctx):
    for en in data["layout"].get("enclosures", []):
        if en.get("zone") in ctx["zones"] and en.get("barrier", "moat") == "moat":
            ctx["objects"].append(enclosure(en, ctx["materials"]))
    return ctx
