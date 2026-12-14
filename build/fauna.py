"""Stylized low-poly signature animals (P2, loop 15). Functions only, deterministic (seeded per enclosure).

One vertex-coloured object per zone (fauna_zNN, material foliage_vc: white base x "Col"), so animals add at
most one draw call per zone and no new material. Every animal is built from frustums (create_cone, fixed
segment counts) and slabs (8-vertex boxes) in a local frame: forward f (heading), side s, up z, standing on
its enclosure's earth pad (enclosures.PAD_TOP). Static standing poses for now; baked idle loops come later.

  - Asiatic elephant: grey, small ears, arched back, no visible tusks; calves at half scale.
  - African elephant: browner grey, large ear flaps, ivory tusks, a little taller.
  - Giraffe: long legs, sloping body, tall neck, ossicones; tan body mottled with dark brown.

HERDS in this file says how many go in which enclosure. place_animals() picks seeded positions and
headings on each pad, clear of the pad edge, the night house and the pond, with room between animals;
check_fauna() fails the build (G1) if an animal leaves its pad, overlaps the house or pond, crowds another,
or is out of scale.
"""
import math
import random
import zlib

import bmesh
from mathutils import Matrix, Vector

from enclosures import KERB_W, PAD_TOP, POND_SPECIES
from flora import COL_ATTR
from meshkit import bmesh_object

GREY_ASIA = (0.140, 0.130, 0.120)
GREY_AFRICA = (0.175, 0.150, 0.125)
EAR_INNER = (0.200, 0.140, 0.120)
IVORY = (0.62, 0.58, 0.48)
TAN = (0.46, 0.27, 0.09)
PATCH = (0.17, 0.075, 0.025)
PALE = (0.58, 0.50, 0.38)
DARK = (0.07, 0.045, 0.025)

# species id -> list of (kind, scale); kind picks the builder and its footprint radius (metres at scale 1)
HERDS = {
    "asiatic_elephant": [("asian", 0.88), ("asian", 0.84), ("asian", 0.50)],
    "african_elephant": [("african", 1.05), ("african", 0.98)],
    "giraffe": [("giraffe", 1.04), ("giraffe", 1.00), ("giraffe", 0.97)],
}
RADIUS = {"asian": 2.7, "african": 2.9, "giraffe": 2.3}   # plan-view radius around the animal origin
PAD_MARGIN = 2.0          # metres between an animal's footprint and its pad edge
HOUSE_MARGIN = 1.5        # and the night house / pond rim
SPACING = 1.5             # x body length (2 x radius) between animal centres
SCALE_CHECK = {"asian": (2.6, 3.0), "african": (3.0, 3.6), "giraffe": (4.6, 5.5)}   # adult heights, metres
ADULT_MIN_SCALE = 0.75


def color_layer(bm):
    return bm.verts.layers.float_color.get(COL_ATTR) or bm.verts.layers.float_color.new(COL_ATTR)


def frame(base, heading):
    """Local -> world mapping for one animal: P(fw, sd, z)."""
    c, s = math.cos(heading), math.sin(heading)
    bx, by, bz = base

    def to_world(fw, sd, z):
        return Vector((bx + c * fw - s * sd, by + s * fw + c * sd, bz + z))
    return to_world


def paint(verts, col, color):
    for v in verts:
        v[col] = (*color, 1.0)


def limb(bm, col, W, a, b, r0, r1, color, segments=8, caps=True):
    """Frustum from local point a (radius r0) to b (radius r1)."""
    pa, pb = W(*a), W(*b)
    d = pb - pa
    rot = Vector((0.0, 0.0, 1.0)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    m = Matrix.Translation((pa + pb) / 2) @ rot
    res = bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segments,
                                radius1=r0, radius2=r1, depth=d.length, matrix=m)
    paint(res["verts"], col, color)
    return res["verts"]


def slab(bm, col, W, c, hf, hs, hz, color, tilt=0.0):
    """Box centred on local c with half extents along forward, side and up; tilt leans its top forward."""
    verts = {}
    for i in (-1, 1):
        for j in (-1, 1):
            for k in (-1, 1):
                verts[(i, j, k)] = bm.verts.new(W(c[0] + i * hf + k * hz * tilt, c[1] + j * hs, c[2] + k * hz))
    quads = [((-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)), ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)),
             ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)), ((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)),
             ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)), ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1))]
    for q in quads:
        bm.faces.new([verts[k] for k in q])
    paint(verts.values(), col, color)
    return list(verts.values())


def elephant(bm, col, W, k, african, rng):
    """Elephant at scale k (adult Asiatic at k=1 is 3.2 m at the shoulder)."""
    skin = GREY_AFRICA if african else GREY_ASIA
    out = []
    for fw, sd in ((1.05, 0.55), (1.05, -0.55), (-1.05, 0.55), (-1.05, -0.55)):
        lean = rng.uniform(-0.08, 0.08)
        out += limb(bm, col, W, (k * (fw + lean), k * sd, 0.0), (k * fw, k * sd, k * 1.85), k * 0.36, k * 0.31, skin)
    out += limb(bm, col, W, (k * -1.55, 0, k * 2.0), (k * 1.25, 0, k * 2.1), k * 1.02, k * 1.15, skin, segments=10)
    if not african:   # Asiatic: domed back (a second, shorter barrel over the shoulders)
        out += limb(bm, col, W, (k * -0.6, 0, k * 2.25), (k * 0.9, 0, k * 2.25), k * 0.85, k * 0.95, skin, segments=10)
    out += limb(bm, col, W, (k * 1.15, 0, k * 2.35), (k * 1.95, 0, k * 2.5), k * 0.82, k * 0.62, skin)
    out += limb(bm, col, W, (k * 1.95, 0, k * 2.25), (k * 2.35, 0, k * 1.35), k * 0.30, k * 0.19, skin)
    out += limb(bm, col, W, (k * 2.35, 0, k * 1.35), (k * 2.45, 0, k * 0.30), k * 0.19, k * 0.11, skin)
    out += limb(bm, col, W, (k * -1.6, 0, k * 2.2), (k * -1.8, 0, k * 1.15), k * 0.07, k * 0.04, skin, segments=4)
    if african:
        for sd in (0.86, -0.86):
            out += slab(bm, col, W, (k * 1.35, k * sd, k * 2.25), k * 0.48, k * 0.05, k * 0.78, EAR_INNER, tilt=-0.2)
            out += limb(bm, col, W, (k * 1.95, k * sd * 0.36, k * 1.85), (k * 2.55, k * sd * 0.42, k * 1.45),
                        k * 0.07, k * 0.03, IVORY, segments=6)
    else:
        for sd in (0.78, -0.78):
            out += slab(bm, col, W, (k * 1.40, k * sd, k * 2.45), k * 0.30, k * 0.05, k * 0.48, EAR_INNER, tilt=-0.15)
    return out


def giraffe(bm, col, W, k, rng):
    """Giraffe at scale k (head top about 4.9 m at k=1)."""
    out = []
    for fw, sd in ((0.75, 0.30), (0.75, -0.30), (-0.80, 0.30), (-0.80, -0.30)):
        lean = rng.uniform(-0.05, 0.05)
        out += limb(bm, col, W, (k * (fw + lean), k * sd, 0.0), (k * fw, k * sd, k * 2.0), k * 0.09, k * 0.11, PALE, segments=6)
    body = limb(bm, col, W, (k * -1.0, 0, k * 2.15), (k * 0.85, 0, k * 2.35), k * 0.46, k * 0.58, TAN)
    neck = limb(bm, col, W, (k * 0.70, 0, k * 2.45), (k * 1.45, 0, k * 4.55), k * 0.30, k * 0.13, TAN)
    for v in body + neck:   # seeded mottling: a share of vertices take the dark patch colour
        if rng.random() < 0.38:
            v[col] = (*PATCH, 1.0)
    out += body + neck
    out += limb(bm, col, W, (k * 1.38, 0, k * 4.62), (k * 1.98, 0, k * 4.42), k * 0.16, k * 0.08, TAN, segments=6)
    for sd in (0.07, -0.07):
        out += limb(bm, col, W, (k * 1.42, k * sd, k * 4.70), (k * 1.38, k * sd, k * 4.95), k * 0.035, k * 0.045, DARK, segments=4)
    out += slab(bm, col, W, (k * 1.08, 0, k * 3.55), k * 0.05, k * 0.03, k * 1.0, DARK, tilt=0.36)   # mane
    out += limb(bm, col, W, (k * -1.0, 0, k * 2.3), (k * -1.15, 0, k * 1.2), k * 0.03, k * 0.02, DARK, segments=4)
    return out


def pad_rect(en):
    """World rect (x0, y0, x1, y1) of an enclosure's earth pad (enclosures.enclosure layout)."""
    w, d = en["size"]
    moat = en.get("moat_width", 6)
    ix, iy = w / 2 - KERB_W, d / 2 - KERB_W
    x, y = en["pos"]
    return (x - ix + moat, y - iy + moat, x + ix - moat, y + iy - moat)


def house_rect(en):
    """World rect of the night house (enclosures.night_house), roof overhang included."""
    x0, y0, x1, y1 = pad_rect(en)
    w, d = en["size"]
    hw, hd = min(10.0, max(5.0, w * 0.14)), min(6.0, max(4.0, d * 0.12))
    return (x1 - 2.0 - hw - 0.6, y1 - 2.0 - hd - 0.6, x1 - 2.0 + 0.6, y1 - 2.0 + 0.6)


def pond_circle(en):
    if not POND_SPECIES & set(en.get("species", [])):
        return None
    x0, y0, x1, y1 = pad_rect(en)
    r = 0.28 * min(x1 - x0, y1 - y0) + 0.6
    return ((x0 + (x1 - x0) * 0.4, y0 + (y1 - y0) * 0.4), r)


def rect_dist(p, r):
    dx = max(r[0] - p[0], 0.0, p[0] - r[2])
    dy = max(r[1] - p[1], 0.0, p[1] - r[3])
    return math.hypot(dx, dy)


def fits(p, rad, en, others):
    x0, y0, x1, y1 = pad_rect(en)
    m = rad + PAD_MARGIN
    if not (x0 + m <= p[0] <= x1 - m and y0 + m <= p[1] <= y1 - m):
        return "pad"
    if rect_dist(p, house_rect(en)) < rad + HOUSE_MARGIN:
        return "house"
    pond = pond_circle(en)
    if pond and math.dist(p, pond[0]) < pond[1] + rad + HOUSE_MARGIN:
        return "pond"
    for o in others:
        if math.dist(p, o["p"]) < SPACING * (rad + o["rad"]):
            return "spacing"
    return ""


def place_animals(layout):
    animals = []
    for en in layout.get("enclosures", []):
        herd = [h for sp in en.get("species", []) for h in HERDS.get(sp, [])]
        rng = random.Random(zlib.crc32(("fauna:%s:%d" % (en["id"], layout.get("seed", 0))).encode()))
        mine = []
        for kind, k in herd:
            rad = RADIUS[kind] * k
            x0, y0, x1, y1 = pad_rect(en)
            near = mine[0]["p"] if mine else ((x0 + x1) / 2, (y0 + y1) / 2 - (y1 - y0) * 0.12)
            for _ in range(400):   # herds stay loosely together, first animal near the pad centre
                p = (near[0] + rng.uniform(-14.0, 14.0), near[1] + rng.uniform(-11.0, 11.0))
                if not fits(p, rad, en, mine):
                    break
            else:
                raise ValueError(f"no room for a {kind} in {en['id']}")
            mine.append({"p": p, "rad": rad, "kind": kind, "k": k, "heading": rng.uniform(0.0, 2 * math.pi),
                         "en": en["id"], "zone": en["zone"]})
        animals += mine
    return animals


def check_fauna(animals, layout, heights):
    """Loop 15 build check (ValueError -> G1): on own pad, off house and pond, spaced, to scale."""
    ens = {e["id"]: e for e in layout.get("enclosures", [])}
    for i, a in enumerate(animals):
        why = fits(a["p"], a["rad"], ens[a["en"]], [o for o in animals if o is not a and o["en"] == a["en"]])
        if why:
            raise ValueError(f"{a['kind']} in {a['en']} fails placement: {why}")
        lo, hi = SCALE_CHECK[a["kind"]]
        if a["k"] >= ADULT_MIN_SCALE and not lo <= heights[i] <= hi:
            raise ValueError(f"{a['kind']} in {a['en']} is {heights[i]:.2f} m tall, outside {lo}-{hi} m")


def build(data, ctx):
    layout = data["layout"]
    animals = [a for a in place_animals(layout) if a["zone"] in ctx["zones"]]
    for zone in ctx["zones"]:
        mine = [a for a in animals if a["zone"] == zone]
        if not mine:
            continue
        bm = bmesh.new()
        col = color_layer(bm)
        for a in mine:
            W = frame((a["p"][0], a["p"][1], PAD_TOP), a["heading"])
            rng = random.Random(zlib.crc32(("fauna:pose:%s:%.3f" % (a["en"], a["p"][0])).encode()))
            if a["kind"] == "giraffe":
                verts = giraffe(bm, col, W, a["k"], rng)
            else:
                verts = elephant(bm, col, W, a["k"], a["kind"] == "african", rng)
            a["height"] = max(v.co.z for v in verts) - PAD_TOP   # elephants: back over the shoulders; giraffes: head
            a["foot"] = max(math.hypot(v.co.x - a["p"][0], v.co.y - a["p"][1]) for v in verts)
        ctx["objects"].append(bmesh_object("fauna_" + zone, bm, [ctx["materials"]["foliage_vc"]], (0.0, 0.0, 0.0), zone))
    heights = [a.get("height", 0.0) for a in animals]
    check_fauna(animals, layout, heights)
    for a in animals:
        if a["foot"] > a["rad"] + 1e-6:
            raise ValueError(f"{a['kind']} in {a['en']} reaches {a['foot']:.2f} m, past its {a['rad']:.2f} m radius")
    report = {"animals": len(animals),
              "by_kind": {k: sum(1 for a in animals if a["kind"] == k) for k in RADIUS},
              "heights": [[a["en"], a["kind"], round(a["height"], 2)] for a in animals]}
    ctx["fauna"] = report
    print("FAUNA_REPORT " + str(report))
    return ctx
