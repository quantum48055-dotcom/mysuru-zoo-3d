"""Stylized low-poly signature animals (P2, loops 15 and 18). Functions only, deterministic (seeded per enclosure).

One vertex-coloured object per zone (fauna_zNN, material foliage_vc: white base x "Col"), so animals add at
most one draw call per zone and no new material. Every animal is built from frustums (create_cone, fixed
segment counts) and slabs (8-vertex boxes) in a local frame: forward f (heading), side s, up z, standing on
its enclosure's earth pad (enclosures.PAD_TOP). Static standing poses for now; baked idle loops come later.

  - Asiatic elephant: grey, small ears, arched back, no visible tusks; calves at half scale.
  - African elephant: browner grey, large ear flaps, ivory tusks, a little taller.
  - Giraffe: long legs, sloping body, tall neck, ossicones; tan body mottled with dark brown.
  - Loop 18: Indian rhino (one horn, dark skin-fold bands), white rhino (paler, shoulder hump, two horns,
    square muzzle), hippo (barrel on short legs, pink muzzle), gaur (dark coat, white stockings, shoulder
    ridge, pale curved horns), white tiger (cream body in bands with dark stripes, striped tail), lowland
    gorilla (knuckle-walking, silver saddle on the adult male, crest) and chimpanzee (two-thirds scale, pale face).
Frustum sides are smooth-shaded and caps flat (loop 18), which also keeps the GLB small.

HERDS in this file says how many go in which enclosure. place_animals() picks seeded positions and
headings on each pad, clear of the pad edge, the night house and every habitat feature from enclosures.features() (pools,
wallows, boulders, logs, frames, feeder; loop 17), with room between animals;
check_fauna() fails the build (G1) if an animal leaves its pad, overlaps the house or a feature, crowds another,
or is out of scale.
"""
import math
import random
import zlib

import bmesh
from mathutils import Matrix, Vector

from enclosures import KERB_W, PAD_TOP, POOL_WATER_Z, habitat_of, house_shadow_world, obstacles_world, pools_world
from materials import TERRAIN_ATTR as COL_ATTR
from meshkit import bmesh_object

GREY_ASIA = (0.140, 0.130, 0.120)
GREY_AFRICA = (0.175, 0.150, 0.125)
EAR_INNER = (0.200, 0.140, 0.120)
IVORY = (0.62, 0.58, 0.48)
TAN = (0.46, 0.27, 0.09)
PATCH = (0.17, 0.075, 0.025)
PALE = (0.58, 0.50, 0.38)
DARK = (0.07, 0.045, 0.025)
RHINO_IN = (0.150, 0.130, 0.115)       # Indian rhino: brown-grey armour, darker folds, pink-grey fold edges
RHINO_FOLD = (0.085, 0.075, 0.068)
RHINO_W = (0.235, 0.220, 0.200)        # white rhino: paler slate grey
HORN = (0.11, 0.095, 0.08)
HIPPO = (0.150, 0.110, 0.115)          # purple-grey back, pink-brown muzzle and belly
HIPPO_PINK = (0.30, 0.17, 0.15)
GAUR = (0.055, 0.035, 0.025)           # near-black brown coat, white stockings, pale horns and forehead
STOCKING = (0.62, 0.58, 0.48)
GAUR_HORN = (0.42, 0.38, 0.30)
TIGER_W = (0.78, 0.76, 0.70)           # white tiger: cream white with near-black stripes
STRIPE = (0.035, 0.035, 0.040)
APE = (0.030, 0.030, 0.034)            # gorilla black, silverback saddle, chimp dark brown, pale faces
SILVER = (0.42, 0.42, 0.43)
CHIMP = (0.050, 0.038, 0.030)
FACE = (0.30, 0.22, 0.17)

# species id -> list of (kind, scale); kind picks the builder and its footprint radius (metres at scale 1)
HERDS = {
    "asiatic_elephant": [("asian", 0.88), ("asian", 0.84), ("asian", 0.50)],
    "african_elephant": [("african", 1.05), ("african", 0.98)],
    "giraffe": [("giraffe", 1.04), ("giraffe", 1.00), ("giraffe", 0.97)],
    "indian_rhino": [("rhino_in", 1.0), ("rhino_in", 0.92)],
    "white_rhino": [("rhino_w", 1.0), ("rhino_w", 0.93)],
    "hippo": [("hippo", 1.0), ("hippo", 0.94)],
    "gaur": [("gaur", 1.0), ("gaur", 0.95), ("gaur", 0.90), ("gaur", 0.60)],
    "white_tiger": [("tiger", 1.0), ("tiger", 0.92)],
    "lowland_gorilla": [("gorilla", 1.0), ("gorilla", 0.80), ("gorilla", 0.55)],
    "chimpanzee": [("chimp", 1.0), ("chimp", 0.95), ("chimp", 0.90), ("chimp", 0.60)],
}
RADIUS = {"asian": 2.7, "african": 2.9, "giraffe": 2.3,   # plan-view radius around the animal origin
          "rhino_in": 2.1, "rhino_w": 2.3, "hippo": 2.3, "gaur": 1.9, "tiger": 1.8, "gorilla": 1.0, "chimp": 0.85}
PAD_MARGIN = 2.0          # metres between an animal's footprint and its pad edge
HOUSE_MARGIN = 1.5        # and the night house / habitat features
SPACING = 1.5             # x body length (2 x radius) between animal centres
SCALE_CHECK = {"asian": (2.6, 3.0), "african": (3.0, 3.6), "giraffe": (4.6, 5.5),   # adult heights, metres
               "rhino_in": (1.6, 2.0), "rhino_w": (1.6, 2.0), "hippo": (1.3, 1.7), "gaur": (1.7, 2.2),
               "tiger": (0.85, 1.2), "gorilla": (1.0, 1.75), "chimp": (0.7, 1.15)}
ADULT_MIN_SCALE = 0.75
WADERS = {"hippo"}        # loop 19: the first of these stands in its enclosure's pool
WADE = 0.75               # x scale: how far a wading animal stands below the pool's water surface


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
    dn = d.normalized()
    for f in {f for v in res["verts"] for f in v.link_faces}:   # sides smooth, caps flat (loop 18)
        f.normal_update()
        f.smooth = abs(f.normal.dot(dn)) < 0.9
    return res["verts"]


def chain(bm, col, W, pts, radii, colors, segments=8):
    """Tube through local points pts (one frustum per span, radii per point, colour per span)."""
    out = []
    for i in range(len(pts) - 1):
        out += limb(bm, col, W, pts[i], pts[i + 1], radii[i], radii[i + 1], colors[i], segments,
                    caps=(i == 0 or i == len(pts) - 2))
    return out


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


def legs4(bm, col, W, k, fw, sd, top, r0, r1, color, rng, segments=6, low=None, knee=0.0):
    """Four straight legs at (+-fw, +-sd) from the ground to height top; low=(colour, height) paints a stocking."""
    out = []
    for f, s_ in ((fw, sd), (fw, -sd), (-fw, sd), (-fw, -sd)):
        lean = rng.uniform(-0.06, 0.06)
        if low:
            out += chain(bm, col, W, [(k * (f + lean), k * s_, 0.0), (k * f, k * s_, k * low[1]), (k * f, k * s_, k * top)],
                         [k * r0, k * (r0 + r1) / 2, k * r1], [low[0], color], segments)
        else:
            out += limb(bm, col, W, (k * (f + lean), k * s_, 0.0), (k * f, k * s_, k * top), k * r0, k * r1, color, segments)
    return out


def rhino(bm, col, W, k, white, rng):
    """Rhino at scale k: Indian (one horn, skin-fold bands) or white (paler, shoulder hump, two horns, square muzzle)."""
    skin = RHINO_W if white else RHINO_IN
    out = legs4(bm, col, W, k, 0.85, 0.42, 0.95, 0.20, 0.19, skin, rng)
    out += limb(bm, col, W, (k * -1.20, 0, k * 1.05), (k * 1.00, 0, k * 1.12), k * 0.64, k * 0.70, skin, segments=10)
    if white:
        out += limb(bm, col, W, (k * 0.25, 0, k * 1.30), (k * 0.80, 0, k * 1.30), k * 0.55, k * 0.50, skin, segments=8)
        out += limb(bm, col, W, (k * 1.00, 0, k * 1.15), (k * 1.80, 0, k * 0.62), k * 0.40, k * 0.30, skin)
        out += slab(bm, col, W, (k * 1.85, 0, k * 0.52), k * 0.14, k * 0.30, k * 0.17, skin)        # square muzzle
        out += limb(bm, col, W, (k * 1.82, 0, k * 0.75), (k * 2.02, 0, k * 1.38), k * 0.11, k * 0.02, HORN, segments=5)
        out += limb(bm, col, W, (k * 1.55, 0, k * 0.95), (k * 1.62, 0, k * 1.22), k * 0.08, k * 0.02, HORN, segments=5)
    else:
        for fw in (0.62, -0.70):   # armour folds behind the shoulder and in front of the hip
            out += limb(bm, col, W, (k * (fw - 0.05), 0, k * 1.10), (k * (fw + 0.05), 0, k * 1.10), k * 0.73, k * 0.73,
                        RHINO_FOLD, segments=10)
        out += limb(bm, col, W, (k * 1.00, 0, k * 1.20), (k * 1.70, 0, k * 0.82), k * 0.36, k * 0.24, skin)
        out += limb(bm, col, W, (k * 1.60, 0, k * 0.95), (k * 1.70, 0, k * 1.32), k * 0.10, k * 0.02, HORN, segments=5)
    for sd in (0.22, -0.22):
        out += limb(bm, col, W, (k * 1.05, k * sd, k * 1.45), (k * 1.00, k * sd * 1.3, k * 1.68), k * 0.07, k * 0.03, skin, segments=4)
    out += limb(bm, col, W, (k * -1.25, 0, k * 1.20), (k * -1.40, 0, k * 0.65), k * 0.05, k * 0.03, skin, segments=4)
    return out


def hippo(bm, col, W, k, rng):
    """Hippo at scale k: barrel body on short legs, broad head with a wide pink muzzle, tiny ears."""
    out = legs4(bm, col, W, k, 0.90, 0.46, 0.55, 0.22, 0.24, HIPPO, rng)
    out += limb(bm, col, W, (k * -1.35, 0, k * 0.85), (k * 1.00, 0, k * 0.88), k * 0.62, k * 0.66, HIPPO, segments=10)
    out += limb(bm, col, W, (k * 0.95, 0, k * 0.95), (k * 1.65, 0, k * 0.82), k * 0.45, k * 0.40, HIPPO)
    out += slab(bm, col, W, (k * 1.85, 0, k * 0.70), k * 0.25, k * 0.44, k * 0.26, HIPPO_PINK)      # muzzle
    for sd in (0.25, -0.25):
        out += limb(bm, col, W, (k * 1.20, k * sd, k * 1.25), (k * 1.15, k * sd, k * 1.42), k * 0.06, k * 0.04, HIPPO, segments=4)
    out += limb(bm, col, W, (k * -1.40, 0, k * 0.95), (k * -1.55, 0, k * 0.60), k * 0.06, k * 0.03, HIPPO, segments=4)
    return out


def gaur(bm, col, W, k, rng):
    """Gaur at scale k: dark coat, white stockings, high shoulder ridge, pale curved horns and forehead."""
    out = legs4(bm, col, W, k, 0.78, 0.30, 1.10, 0.10, 0.13, GAUR, rng, low=(STOCKING, 0.50))
    out += limb(bm, col, W, (k * -1.00, 0, k * 1.30), (k * 0.85, 0, k * 1.35), k * 0.42, k * 0.52, GAUR, segments=10)
    out += limb(bm, col, W, (k * -0.05, 0, k * 1.62), (k * 0.80, 0, k * 1.68), k * 0.20, k * 0.30, GAUR, segments=8)   # ridge
    out += limb(bm, col, W, (k * 0.90, 0, k * 1.45), (k * 1.45, 0, k * 1.00), k * 0.26, k * 0.15, GAUR)
    out += slab(bm, col, W, (k * 1.12, 0, k * 1.42), k * 0.10, k * 0.16, k * 0.12, GAUR_HORN, tilt=0.4)   # forehead
    for sd in (1, -1):
        out += chain(bm, col, W, [(k * 1.10, k * sd * 0.14, k * 1.52), (k * 1.08, k * sd * 0.42, k * 1.62),
                                  (k * 1.15, k * sd * 0.40, k * 1.86)], [k * 0.06, k * 0.045, k * 0.015],
                     [GAUR_HORN, GAUR_HORN], segments=4)
    out += limb(bm, col, W, (k * -1.05, 0, k * 1.45), (k * -1.20, 0, k * 0.70), k * 0.04, k * 0.03, GAUR, segments=4)
    return out


def tiger(bm, col, W, k, rng):
    """White tiger at scale k: cream body in bands with near-black stripes, striped tail, rounded head."""
    out = legs4(bm, col, W, k, 0.58, 0.17, 0.62, 0.08, 0.10, TIGER_W, rng)
    xs = [-0.78 + i * 0.155 for i in range(10)]   # body in 9 spans, every other thin span dark
    pts = [(k * x, 0, k * (0.74 + 0.03 * (x + 0.78))) for x in xs]
    radii = [k * r for r in (0.22, 0.27, 0.28, 0.28, 0.28, 0.28, 0.29, 0.30, 0.29, 0.26)]
    out += chain(bm, col, W, pts, radii, [STRIPE if i % 2 else TIGER_W for i in range(9)], segments=8)
    out += limb(bm, col, W, (k * 0.62, 0, k * 0.86), (k * 1.02, 0, k * 0.80), k * 0.20, k * 0.15, TIGER_W)
    out += limb(bm, col, W, (k * 0.80, 0, k * 0.97), (k * 0.84, 0, k * 1.00), k * 0.205, k * 0.20, STRIPE)   # forehead band
    for sd in (0.12, -0.12):
        out += limb(bm, col, W, (k * 0.72, k * sd, k * 0.98), (k * 0.70, k * sd, k * 1.08), k * 0.05, k * 0.02, TIGER_W, segments=4)
    tail = [(k * -0.80, 0, k * 0.80), (k * -1.05, 0, k * 0.60), (k * -1.30, 0, k * 0.42), (k * -1.50, 0, k * 0.45),
            (k * -1.66, 0, k * 0.55)]
    out += chain(bm, col, W, tail, [k * 0.05, k * 0.045, k * 0.04, k * 0.04, k * 0.035],
                 [TIGER_W, STRIPE, TIGER_W, STRIPE], segments=5)
    return out


def ape(bm, col, W, k, rng, gorilla, silver):
    """Knuckle-walking ape at scale k: long arms in front, short legs, sloping back; gorilla or chimpanzee."""
    fur = APE if gorilla else CHIMP
    if not gorilla:
        k *= 0.68   # chimpanzee: about two-thirds of a silverback's size
    out = []
    for sd in (0.36, -0.36):
        lean = rng.uniform(-0.04, 0.04)
        out += limb(bm, col, W, (k * (0.52 + lean), k * sd * 1.1, 0.0), (k * 0.38, k * sd, k * 1.12), k * 0.12, k * 0.16, fur, segments=6)
        out += limb(bm, col, W, (k * -0.46, k * sd * 0.8, 0.0), (k * -0.40, k * sd * 0.75, k * 0.62), k * 0.11, k * 0.15, fur, segments=6)
    body = limb(bm, col, W, (k * -0.48, 0, k * 0.78), (k * 0.32, 0, k * 1.12), k * 0.36, k * 0.42, fur, segments=10)
    if silver:   # silverback saddle: upper back of the barrel
        for v in body:
            lx, ly = v.co.x - W(0, 0, 0).x, v.co.y - W(0, 0, 0).y
            if v.co.z - W(0, 0, 0).z > k * 1.05 and (W(1, 0, 0) - W(0, 0, 0)).xy.dot((lx, ly)) < k * 0.2:
                v[col] = (*SILVER, 1.0)
    out += body
    out += limb(bm, col, W, (k * 0.35, 0, k * 1.15), (k * 0.66, 0, k * 1.15), k * 0.20, k * 0.17, fur, segments=8)
    if gorilla:   # sagittal crest
        out += limb(bm, col, W, (k * 0.40, 0, k * 1.28), (k * 0.48, 0, k * 1.40), k * 0.10, k * 0.05, fur, segments=5)
    out += slab(bm, col, W, (k * 0.66, 0, k * 1.12), k * 0.04, k * 0.12, k * 0.10, FACE if not gorilla else (0.06, 0.06, 0.065))
    return out


def pad_rect(en):
    """World rect (x0, y0, x1, y1) of an enclosure's earth pad (enclosures.enclosure layout)."""
    w, d = en["size"]
    moat = en.get("moat_width", 6)
    ix, iy = w / 2 - KERB_W, d / 2 - KERB_W
    x, y = en["pos"]
    return (x - ix + moat, y - iy + moat, x + ix - moat, y + iy - moat)


def rect_dist(p, r):
    dx = max(r[0] - p[0], 0.0, p[0] - r[2])
    dy = max(r[1] - p[1], 0.0, p[1] - r[3])
    return math.hypot(dx, dy)


def fits(p, rad, en, others, obst, shade=None, pool=None):
    """obst: enclosures.obstacles_world(en, habitat): keep-out circles (pools, wallows, rocks, logs,
    frames, feeder) and the night house rect, roof overhang included. shade: rects swept by the house
    shadow (loop 19), kept clear when given. pool: (x, y, r) of the pool an animal stands in (hippo),
    which it must stay inside instead of outside."""
    x0, y0, x1, y1 = pad_rect(en)
    m = rad + PAD_MARGIN
    if not (x0 + m <= p[0] <= x1 - m and y0 + m <= p[1] <= y1 - m):
        return "pad"
    circles, house = obst
    if rect_dist(p, house) < rad + HOUSE_MARGIN:
        return "house"
    for cx, cy, r in circles:
        if pool and (cx, cy, r) == tuple(pool):
            if math.dist(p, (cx, cy)) > r - rad - 1.0:
                return "pool edge"
            continue
        if math.dist(p, (cx, cy)) < r + rad + HOUSE_MARGIN:
            return "feature"
    if shade and any(rect_dist(p, sr) < rad * 0.8 for sr in shade):
        return "shade"
    for o in others:
        if math.dist(p, o["p"]) < SPACING * (rad + o["rad"]):
            return "spacing"
    return ""


def place_animals(layout, species, lighting):
    animals = []
    for en in layout.get("enclosures", []):
        herd = [h for sp in en.get("species", []) for h in HERDS.get(sp, [])]
        rng = random.Random(zlib.crc32(("fauna:%s:%d" % (en["id"], layout.get("seed", 0))).encode()))
        mine = []
        hab = habitat_of(en, species)
        obst = obstacles_world(en, hab)
        shade = house_shadow_world(en, hab, lighting)
        pools = pools_world(en, hab)
        for i, (kind, k) in enumerate(herd):
            rad = RADIUS[kind] * k
            x0, y0, x1, y1 = pad_rect(en)
            pool = pools[0] if kind in WADERS and i == 0 and pools else None
            if pool:   # loop 19: the first hippo wallows in its pool, on the side away from the house
                near = (pool[0] - pool[2] * 0.35, pool[1] - pool[2] * 0.25)
            else:
                near = mine[0]["p"] if mine else ((x0 + x1) / 2, (y0 + y1) / 2 - (y1 - y0) * 0.12)
            spread = (4.0, 4.0) if pool else (14.0, 11.0)
            for sh in (shade, None):   # out of the house shadow when there is room, else anywhere
                for _ in range(400):   # herds stay loosely together, first animal near the pad centre
                    p = (near[0] + rng.uniform(-spread[0], spread[0]), near[1] + rng.uniform(-spread[1], spread[1]))
                    if not fits(p, rad, en, mine, obst, sh, pool):
                        break
                else:
                    continue
                break
            else:
                raise ValueError(f"no room for a {kind} in {en['id']}")
            mine.append({"p": p, "rad": rad, "kind": kind, "k": k, "heading": rng.uniform(0.0, 2 * math.pi),
                         "en": en["id"], "zone": en["zone"], "shade_ok": sh is None, "pool": pool,
                         "base": PAD_TOP + POOL_WATER_Z - WADE * k if pool else PAD_TOP})
        animals += mine
    return animals


def check_fauna(animals, layout, species, heights, lighting):
    """Loop 15 build check (ValueError -> G1): on own pad, off house and features, spaced, to scale."""
    ens = {e["id"]: e for e in layout.get("enclosures", [])}
    for i, a in enumerate(animals):
        en = ens[a["en"]]
        hab = habitat_of(en, species)
        why = fits(a["p"], a["rad"], en, [o for o in animals if o is not a and o["en"] == a["en"]],
                   obstacles_world(en, hab), None if a.get("shade_ok") else house_shadow_world(en, hab, lighting),
                   a.get("pool"))
        if why:
            raise ValueError(f"{a['kind']} in {a['en']} fails placement: {why}")
        lo, hi = SCALE_CHECK[a["kind"]]
        if a["k"] >= ADULT_MIN_SCALE and not lo <= heights[i] <= hi:
            raise ValueError(f"{a['kind']} in {a['en']} is {heights[i]:.2f} m tall, outside {lo}-{hi} m")


def build(data, ctx):
    layout = data["layout"]
    animals = [a for a in place_animals(layout, data.get("species", {}), data["lighting"]) if a["zone"] in ctx["zones"]]
    for zone in ctx["zones"]:
        mine = [a for a in animals if a["zone"] == zone]
        if not mine:
            continue
        bm = bmesh.new()
        col = color_layer(bm)
        for a in mine:
            W = frame((a["p"][0], a["p"][1], a["base"]), a["heading"])
            rng = random.Random(zlib.crc32(("fauna:pose:%s:%.3f" % (a["en"], a["p"][0])).encode()))
            kind, k = a["kind"], a["k"]
            if kind == "giraffe":
                verts = giraffe(bm, col, W, k, rng)
            elif kind in ("asian", "african"):
                verts = elephant(bm, col, W, k, kind == "african", rng)
            elif kind in ("rhino_in", "rhino_w"):
                verts = rhino(bm, col, W, k, kind == "rhino_w", rng)
            elif kind == "hippo":
                verts = hippo(bm, col, W, k, rng)
            elif kind == "gaur":
                verts = gaur(bm, col, W, k, rng)
            elif kind == "tiger":
                verts = tiger(bm, col, W, k, rng)
            else:
                verts = ape(bm, col, W, k, rng, kind == "gorilla", kind == "gorilla" and k >= 0.95)
            a["height"] = max(v.co.z for v in verts) - a["base"]   # top of the animal (back, head or horn)
            a["foot"] = max(math.hypot(v.co.x - a["p"][0], v.co.y - a["p"][1]) for v in verts)
        ctx["objects"].append(bmesh_object("fauna_" + zone, bm, [ctx["materials"]["foliage_vc"]], (0.0, 0.0, 0.0), zone))
    heights = [a.get("height", 0.0) for a in animals]
    check_fauna(animals, layout, data.get("species", {}), heights, data["lighting"])
    for a in animals:
        if a["foot"] > a["rad"] + 1e-6:
            raise ValueError(f"{a['kind']} in {a['en']} reaches {a['foot']:.2f} m, past its {a['rad']:.2f} m radius")
    report = {"animals": len(animals),
              "by_kind": {k: sum(1 for a in animals if a["kind"] == k) for k in RADIUS},
              "heights": [[a["en"], a["kind"], round(a["height"], 2)] for a in animals],
              "in_pool": [[a["en"], a["kind"]] for a in animals if a.get("pool")],
              "in_house_shade": [[a["en"], a["kind"]] for a in animals if a.get("shade_ok")]}
    ctx["fauna"] = report
    print("FAUNA_REPORT " + str(report))
    return ctx
