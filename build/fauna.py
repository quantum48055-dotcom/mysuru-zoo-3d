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
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

from enclosures import KERB_W, PAD_TOP, POOL_WATER_Z, habitat_of, house_shadow_world, obstacles_world, pools_world
from materials import TERRAIN_ATTR as COL_ATTR
from meshkit import bmesh_object
from terrain import hashed, value_noise

GREY_ASIA = (0.140, 0.130, 0.120)
GREY_AFRICA = (0.175, 0.150, 0.125)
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
ORANG, ORANG_DARK = (0.300, 0.105, 0.030), (0.210, 0.070, 0.022)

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
    "orangutan": [("orang", 1.0), ("orang", 0.90), ("orang", 0.55)],                          # loop 36
    "pelican": [("pelican", 1.0), ("pelican", 1.05), ("pelican", 0.95), ("pelican", 1.0), ("pelican", 0.92)],
    "spoonbill": [("spoonbill", 0.82), ("spoonbill", 0.78), ("spoonbill", 0.85), ("spoonbill", 0.80)],
}
RADIUS = {"asian": 2.75, "african": 3.0, "giraffe": 2.3,   # plan-view radius around the animal origin
          "rhino_in": 2.1, "rhino_w": 2.3, "hippo": 2.3, "gaur": 1.9, "tiger": 1.8, "gorilla": 1.0, "chimp": 0.85, "orang": 0.95, "pelican": 0.85, "spoonbill": 0.7}
PAD_MARGIN = 2.0          # metres between an animal's footprint and its pad edge
HOUSE_MARGIN = 1.5        # and the night house / habitat features
SPACING = 1.5             # x body length (2 x radius) between animal centres
SCALE_CHECK = {"asian": (2.6, 3.0), "african": (3.0, 3.6), "giraffe": (4.6, 5.5),   # adult heights, metres
               "rhino_in": (1.6, 2.0), "rhino_w": (1.6, 2.0), "hippo": (1.3, 1.7), "gaur": (1.7, 2.2),
               "tiger": (0.85, 1.2), "gorilla": (1.0, 1.75), "chimp": (0.7, 1.15),
               "orang": (0.75, 1.35), "pelican": (0.95, 1.55), "spoonbill": (0.7, 1.05)}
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
        out += limb(bm, col, W, pts[i], pts[i + 1], radii[i], radii[i + 1], colors[i], segments)   # every span closed: the voxel remesh leaks through open joints
    return out


def barrel(bm, col, W, a, b, r0, r1, color, segments=12, belly=0.07):
    """Rounded body from a (rump, r0) to b (chest, r1): full in the middle, domed at both ends, sagging a little."""
    ts = (-0.17, -0.10, 0.02, 0.22, 0.45, 0.68, 0.88, 1.03, 1.11)
    rs = (0.30, 0.68, 0.93, 1.03, 1.06, 1.05, 0.97, 0.72, 0.34)
    pts = [tuple(p + (q - p) * t - (belly * r1 * math.sin(math.pi * min(1, max(0, t))) if n == 2 else 0) for n, (p, q) in enumerate(zip(a, b))) for t in ts]
    radii = [(r0 + (r1 - r0) * min(1, max(0, t))) * r for t, r in zip(ts, rs)]
    return chain(bm, col, W, pts, radii, [color] * (len(ts) - 1), segments)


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
    for fw, sd in ELEPHANT_FEET:
        out += leg(bm, col, W, k, fw, sd, 1.75, 0.33, 0.37, skin, rng.uniform(-0.08, 0.08), body=1.02)
    out += barrel(bm, col, W, (k * -1.55, 0, k * 2.0), (k * 1.25, 0, k * 2.1), k * 1.02, k * 1.15, skin)
    if not african:   # Asiatic: domed back (a second, shorter barrel over the shoulders)
        out += barrel(bm, col, W, (k * -0.6, 0, k * 2.25), (k * 0.9, 0, k * 2.25), k * 0.85, k * 0.95, skin)
    out += limb(bm, col, W, (k * 1.15, 0, k * 2.35), (k * 1.95, 0, k * 2.5), k * 0.82, k * 0.62, skin)
    out += limb(bm, col, W, (k * 1.95, 0, k * 2.25), (k * 2.35, 0, k * 1.35), k * 0.30, k * 0.19, skin)
    out += chain(bm, col, W, [(k * 2.35, 0, k * 1.38), (k * 2.44, 0, k * 0.85), (k * 2.42, 0, k * 0.45), (k * 2.54, 0, k * 0.27)],
                 [k * 0.20, k * 0.165, k * 0.135, k * 0.125], [skin] * 3)
    out += limb(bm, col, W, (k * -1.6, 0, k * 2.2), (k * -1.8, 0, k * 1.15), k * 0.07, k * 0.04, skin, segments=4)
    if african:
        for sd in (0.86, -0.86):
            t = 1 if sd > 0 else -1                                     # loop 49: round fan ears, leaning back from the head
            out += limb(bm, col, W, (k * 1.32, k * t * 0.74, k * 2.30), (k * 1.02, k * t * 0.98, k * 2.30), k * 0.74, k * 0.76, skin, segments=14)
            out += limb(bm, col, W, (k * 1.38, k * t * 0.74, k * 1.80), (k * 1.14, k * t * 0.94, k * 1.76), k * 0.42, k * 0.40, skin, segments=12)
    else:
        for sd in (0.78, -0.78):
            t = 1 if sd > 0 else -1
            out += limb(bm, col, W, (k * 1.40, k * t * 0.72, k * 2.42), (k * 1.18, k * t * 0.93, k * 2.42), k * 0.47, k * 0.48, skin, segments=13)
            out += limb(bm, col, W, (k * 1.42, k * t * 0.72, k * 2.05), (k * 1.26, k * t * 0.89, k * 2.02), k * 0.27, k * 0.25, skin, segments=11)
    return out


def giraffe(bm, col, W, k, rng):
    """Giraffe at scale k (head top about 4.9 m at k=1)."""
    out = []
    for fw, sd in ((0.75, 0.28), (0.75, -0.28), (-0.80, 0.28), (-0.80, -0.28)):
        out += leg(bm, col, W, k, fw, sd, 2.0, 0.088, 0.165, PALE, rng.uniform(-0.05, 0.05), body=1.25, foot=DARK)
    body = barrel(bm, col, W, (k * -1.0, 0, k * 2.15), (k * 0.85, 0, k * 2.35), k * 0.46, k * 0.58, TAN)
    neck = limb(bm, col, W, (k * 0.70, 0, k * 2.45), (k * 1.45, 0, k * 4.55), k * 0.30, k * 0.13, TAN)
    for v in body + neck:   # seeded mottling: a share of vertices take the dark patch colour
        if rng.random() < 0.38:
            v[col] = (*PATCH, 1.0)
    out += body + neck
    out += limb(bm, col, W, (k * 1.38, 0, k * 4.62), (k * 1.98, 0, k * 4.42), k * 0.16, k * 0.08, TAN, segments=6)
    for sd in (0.07, -0.07):
        out += limb(bm, col, W, (k * 1.42, k * sd, k * 4.70), (k * 1.38, k * sd, k * 4.95), k * 0.035, k * 0.045, DARK, segments=4)
        out += limb(bm, col, W, (k * 1.38, k * sd * 1.6, k * 4.66), (k * 1.30, k * sd * 4.6, k * 4.70), k * 0.055, k * 0.03, TAN, segments=5)
    out += slab(bm, col, W, (k * 1.08, 0, k * 3.55), k * 0.05, k * 0.03, k * 1.0, DARK, tilt=0.36)   # mane
    out += limb(bm, col, W, (k * -1.0, 0, k * 2.3), (k * -1.15, 0, k * 1.2), k * 0.03, k * 0.02, DARK, segments=4)
    return out


def leg(bm, col, W, k, f, s_, top, r0, r1, color, lean, low=None, body=1.0, foot=None):
    """Loop 48: one leg with a flared foot, a slim shank, a knee and a muscled shoulder or haunch that melts into the body.
    f, s_ = position; r0, r1 = radius low and high; low = (colour, height) paints a stocking; body scales the haunch."""
    back = -1.0 if f > 0 else 1.0                                   # front knees bend forward, hocks backward
    shank = low[0] if low else color
    pts = [(f + lean, s_, 0.0), (f + lean, s_, top * 0.10), (f + lean * 0.7, s_, top * 0.24), (f - back * r0 * 0.35, s_, top * 0.46), (f, s_, top * 0.70), (f, s_ * 0.94, top)]
    rad = [r0 * 1.16, r0 * 1.10, r0 * 0.84, r0 * 1.02, (r0 + r1) * 0.52, r1 * 1.12]
    cols = [foot or shank, shank, shank, color if low and low[1] < top * 0.5 else shank, color]
    out = chain(bm, col, W, [tuple(k * v for v in p) for p in pts], [k * v for v in rad], cols, 9)
    h = r1 * 1.55 * body
    out += chain(bm, col, W, [(k * f, k * s_ * 0.92, k * (top - h * 0.7)), (k * (f + back * h * 0.12), k * s_ * 0.86, k * (top + h * 0.1)), (k * (f + back * h * 0.25), k * s_ * 0.70, k * (top + h * 0.85))],
                 [k * h * 0.60, k * h * 0.92, k * h * 0.55], [color, color], 10)
    return out


def legs4(bm, col, W, k, fw, sd, top, r0, r1, color, rng, low=None, body=1.0, foot=None):
    """Four legs at (+-fw, +-sd) from the ground to height top (see leg)."""
    out = []
    for f, s_ in ((fw, sd), (fw, -sd), (-fw, sd), (-fw, -sd)):
        out += leg(bm, col, W, k, f, s_, top, r0, r1, color, rng.uniform(-0.06, 0.06), low, body=body, foot=foot)
    return out


def rhino(bm, col, W, k, white, rng):
    """Rhino at scale k: Indian (one horn, skin-fold bands) or white (paler, shoulder hump, two horns, square muzzle)."""
    skin = RHINO_W if white else RHINO_IN
    out = legs4(bm, col, W, k, 0.85, 0.42, 0.95, 0.20, 0.19, skin, rng)
    out += barrel(bm, col, W, (k * -1.20, 0, k * 1.05), (k * 1.00, 0, k * 1.12), k * 0.64, k * 0.70, skin)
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
    out += barrel(bm, col, W, (k * -1.35, 0, k * 0.85), (k * 1.00, 0, k * 0.88), k * 0.62, k * 0.66, HIPPO)
    out += limb(bm, col, W, (k * 0.95, 0, k * 0.95), (k * 1.65, 0, k * 0.82), k * 0.45, k * 0.40, HIPPO)
    for sd in (0.20, -0.20):                                                                        # broad two-lobed muzzle
        out += limb(bm, col, W, (k * 1.50, k * sd * 0.9, k * 0.76), (k * 2.05, k * sd, k * 0.70), k * 0.27, k * 0.25, HIPPO_PINK, segments=10)
    for sd in (0.25, -0.25):
        out += limb(bm, col, W, (k * 1.20, k * sd, k * 1.25), (k * 1.15, k * sd, k * 1.42), k * 0.06, k * 0.04, HIPPO, segments=4)
    out += limb(bm, col, W, (k * -1.40, 0, k * 0.95), (k * -1.55, 0, k * 0.60), k * 0.06, k * 0.03, HIPPO, segments=4)
    return out


def gaur(bm, col, W, k, rng):
    """Gaur at scale k: dark coat, white stockings, high shoulder ridge, pale curved horns and forehead."""
    out = legs4(bm, col, W, k, 0.78, 0.30, 1.10, 0.10, 0.13, GAUR, rng, low=(STOCKING, 0.50), body=1.5, foot=HORN)
    out += barrel(bm, col, W, (k * -1.00, 0, k * 1.30), (k * 0.85, 0, k * 1.35), k * 0.42, k * 0.52, GAUR)
    out += limb(bm, col, W, (k * -0.05, 0, k * 1.62), (k * 0.80, 0, k * 1.68), k * 0.20, k * 0.30, GAUR, segments=8)   # ridge
    out += limb(bm, col, W, (k * 0.62, 0, k * 1.40), (k * 1.18, 0, k * 1.36), k * 0.38, k * 0.23, GAUR, segments=10)      # neck
    out += limb(bm, col, W, (k * 1.12, 0, k * 1.38), (k * 1.58, 0, k * 1.03), k * 0.225, k * 0.14, GAUR, segments=10)     # head
    out += slab(bm, col, W, (k * 0.92, 0, k * 0.98), k * 0.24, k * 0.05, k * 0.17, GAUR, tilt=0.4)                       # dewlap
    out += slab(bm, col, W, (k * 1.24, 0, k * 1.47), k * 0.09, k * 0.15, k * 0.10, GAUR_HORN, tilt=0.4)   # forehead
    out += limb(bm, col, W, (k * 1.50, 0, k * 1.08), (k * 1.67, 0, k * 0.97), k * 0.145, k * 0.115, STOCKING, segments=8)   # muzzle
    for sd in (1, -1):
        out += limb(bm, col, W, (k * 1.12, k * sd * 0.18, k * 1.46), (k * 1.06, k * sd * 0.44, k * 1.40), k * 0.07, k * 0.04, GAUR, segments=5)
        out += chain(bm, col, W, [(k * 1.18, k * sd * 0.14, k * 1.56), (k * 1.16, k * sd * 0.42, k * 1.66),
                                  (k * 1.23, k * sd * 0.40, k * 1.90)], [k * 0.06, k * 0.045, k * 0.015],
                     [GAUR_HORN, GAUR_HORN], segments=4)
    out += limb(bm, col, W, (k * -1.05, 0, k * 1.45), (k * -1.20, 0, k * 0.70), k * 0.04, k * 0.03, GAUR, segments=4)
    return out


def tiger(bm, col, W, k, rng):
    """White tiger at scale k: cream body in bands with near-black stripes, striped tail, rounded head."""
    out = legs4(bm, col, W, k, 0.58, 0.17, 0.62, 0.08, 0.10, TIGER_W, rng, body=1.35)
    xs = [-0.78 + i * 0.155 for i in range(10)]   # body in 9 spans, every other thin span dark
    pts = [(k * x, 0, k * (0.74 + 0.03 * (x + 0.78))) for x in xs]
    radii = [k * r for r in (0.22, 0.27, 0.28, 0.28, 0.28, 0.28, 0.29, 0.30, 0.29, 0.26)]
    out += chain(bm, col, W, pts, radii, [STRIPE if i % 2 else TIGER_W for i in range(9)], segments=8)
    out += limb(bm, col, W, (k * 0.62, 0, k * 0.86), (k * 1.02, 0, k * 0.80), k * 0.20, k * 0.15, TIGER_W)
    out += limb(bm, col, W, (k * 0.80, 0, k * 0.97), (k * 0.84, 0, k * 1.00), k * 0.205, k * 0.20, STRIPE)   # forehead band
    out += limb(bm, col, W, (k * 1.00, 0, k * 0.78), (k * 1.13, 0, k * 0.755), k * 0.10, k * 0.075, TIGER_W, segments=8)
    for f, s_ in ((0.58, 0.17), (0.58, -0.17), (-0.58, 0.17), (-0.58, -0.17)):
        out += limb(bm, col, W, (k * (f - 0.02), k * s_, k * 0.055), (k * (f + 0.13), k * s_, k * 0.05), k * 0.095, k * 0.075, TIGER_W, segments=7)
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
        out += chain(bm, col, W, [(k * (0.52 + lean), k * sd * 1.1, 0.0), (k * (0.50 + lean), k * sd * 1.22, k * 0.30), (k * 0.40, k * sd * 1.20, k * 0.60), (k * 0.33, k * sd, k * 1.10)],
                     [k * 0.105, k * 0.135, k * 0.105, k * 0.20], [fur] * 3, segments=9)
        out += chain(bm, col, W, [(k * -0.46, k * sd * 0.8, 0.0), (k * -0.44, k * sd * 0.85, k * 0.22), (k * -0.33, k * sd * 0.85, k * 0.42), (k * -0.42, k * sd * 0.66, k * 0.70)],
                     [k * 0.095, k * 0.11, k * 0.135, k * 0.20], [fur] * 3, segments=9)
    body = barrel(bm, col, W, (k * -0.48, 0, k * 0.78), (k * 0.32, 0, k * 1.12), k * 0.36, k * 0.42, fur)
    out += body
    dark = (0.06, 0.06, 0.065) if gorilla else FACE
    out += limb(bm, col, W, (k * 0.30, 0, k * 1.18), (k * 0.58, 0, k * 1.38), k * 0.22, k * 0.17, fur, segments=9)      # neck
    out += limb(bm, col, W, (k * 0.50, 0, k * 1.42), (k * 0.74, 0, k * 1.40), k * 0.19, k * 0.175, fur, segments=10)     # skull
    out += limb(bm, col, W, (k * 0.70, 0, k * 1.345), (k * 0.85, 0, k * 1.315), k * 0.145, k * 0.115, dark, segments=10)    # short flat muzzle
    out += slab(bm, col, W, (k * 0.80, 0, k * 1.475), k * 0.05, k * 0.13, k * 0.035, dark)                              # brow
    if gorilla:   # sagittal crest
        out += limb(bm, col, W, (k * 0.52, 0, k * 1.40), (k * 0.56, 0, k * 1.585), k * 0.17, k * 0.085, fur, segments=10)
    for sd in (0.20, -0.20):
        out += slab(bm, col, W, (k * 0.60, k * sd, k * 1.42), k * 0.02, k * (0.05 if gorilla else 0.09), k * (0.04 if gorilla else 0.08), dark)   # ears
    for sd in (0.36, -0.36):                                                                                          # knuckles and feet
        out += limb(bm, col, W, (k * 0.50, k * sd * 1.1, k * 0.09), (k * 0.68, k * sd * 1.1, k * 0.08), k * 0.115, k * 0.085, dark, segments=7)
        out += limb(bm, col, W, (k * -0.46, k * sd * 0.8, k * 0.08), (k * -0.24, k * sd * 0.85, k * 0.07), k * 0.105, k * 0.075, dark, segments=7)
    return out


def orang(bm, col, W, k, rng):
    """Bornean orangutan, sitting-walk pose: heavy rust-red body, very long arms, dark face with cheek pads."""
    q = k * 0.78
    out = []
    for sd in (0.40, -0.40):
        lean = rng.uniform(-0.06, 0.06)
        out += chain(bm, col, W, [(q * 0.30, q * sd, q * 1.02), (q * 0.62, q * sd * 1.35, q * 0.55), (q * (0.74 + lean), q * sd * 1.2, 0.03)],
                     [q * 0.17, q * 0.13, q * 0.10], [ORANG, ORANG_DARK], segments=7)
        out += chain(bm, col, W, [(q * -0.42, q * sd * 0.7, q * 0.5), (q * -0.30, q * sd * 1.25, q * 0.30), (q * -0.10, q * sd * 1.1, 0.03)],
                     [q * 0.17, q * 0.13, q * 0.09], [ORANG, ORANG_DARK], segments=7)
    out += barrel(bm, col, W, (q * -0.45, 0, q * 0.55), (q * 0.28, 0, q * 1.02), q * 0.40, q * 0.40, ORANG)
    out += limb(bm, col, W, (q * 0.24, 0, q * 1.12), (q * 0.46, 0, q * 1.36), q * 0.24, q * 0.19, ORANG, segments=9)
    out += limb(bm, col, W, (q * 0.42, 0, q * 1.46), (q * 0.62, 0, q * 1.44), q * 0.215, q * 0.20, ORANG, segments=10)
    face = (0.17, 0.115, 0.09)
    for sd in (0.12, -0.12):                                                                                           # cheek pads
        out += limb(bm, col, W, (q * 0.60, q * sd * 0.8, q * 1.42), (q * 0.735, q * sd * 0.8, q * 1.41), q * 0.17, q * 0.15, face, segments=11)
    out += limb(bm, col, W, (q * 0.70, 0, q * 1.36), (q * 0.88, 0, q * 1.31), q * 0.12, q * 0.085, face, segments=8)
    for sd in (0.40, -0.40):
        out += limb(bm, col, W, (q * 0.72, q * sd * 1.2, q * 0.08), (q * 0.92, q * sd * 1.15, q * 0.07), q * 0.10, q * 0.07, ORANG_DARK, segments=7)
    return out


def bird(bm, col, W, k, rng, pelican):
    """Standing water bird: pelican (stout, grey wings, long pouched bill) or spoonbill (slim, white, flat-tipped bill)."""
    body, wing = (0.80, 0.79, 0.76), (0.46, 0.46, 0.47) if pelican else (0.86, 0.86, 0.84)
    leg, bill = ((0.10, 0.09, 0.09), (0.62, 0.42, 0.24)) if pelican else ((0.03, 0.03, 0.03), (0.06, 0.06, 0.07))
    h, fat = (0.34, 0.19) if pelican else (0.42, 0.125)
    out = []
    for sd in (0.08, -0.08):
        out += limb(bm, col, W, (0.02 * k, sd * k, 0.0), (0.0, sd * k, h * k), 0.022 * k, 0.026 * k, leg, segments=5)
        out += slab(bm, col, W, (0.06 * k, sd * k, 0.012 * k), 0.08 * k, 0.05 * k, 0.012 * k, leg)
    z = h + fat * 0.8
    out += chain(bm, col, W, [(-0.46 * k, 0, (z - 0.02) * k), (-0.22 * k, 0, z * k), (0.08 * k, 0, (z + 0.04) * k), (0.24 * k, 0, (z + 0.12) * k)],
                 [0.05 * k, fat * k, fat * 1.05 * k, fat * 0.55 * k], [wing, body, body], segments=9)
    for sd in (1, -1):
        out += slab(bm, col, W, (-0.14 * k, sd * fat * 0.92 * k, (z + 0.03) * k), 0.27 * k, 0.03 * k, fat * 0.55 * k, wing)
    n = 0.36 if pelican else 0.40
    bend = rng.uniform(-0.03, 0.05)
    neck = [(0.20 * k, 0, (z + 0.10) * k), (0.33 * k, 0, (z + 0.22) * k), ((0.24 + bend) * k, 0, (z + n) * k), (0.30 * k, 0, (z + n + 0.13) * k)]
    out += chain(bm, col, W, neck, [0.085 * k, 0.055 * k, 0.045 * k, 0.05 * k], [body] * 3, segments=7)
    top = z + n + 0.13
    out += limb(bm, col, W, (0.26 * k, 0, top * k), (0.40 * k, 0, (top + 0.01) * k), 0.065 * k, 0.045 * k, body, segments=7)
    if pelican:
        out += limb(bm, col, W, (0.38 * k, 0, top * k), (0.74 * k, 0, (top - 0.20) * k), 0.042 * k, 0.014 * k, bill, segments=6)
        out += limb(bm, col, W, (0.38 * k, 0, (top - 0.05) * k), (0.62 * k, 0, (top - 0.19) * k), 0.05 * k, 0.02 * k, (0.60, 0.34, 0.26), segments=6)
    else:
        out += limb(bm, col, W, (0.38 * k, 0, top * k), (0.55 * k, 0, (top - 0.12) * k), 0.026 * k, 0.018 * k, bill, segments=5)
        out += slab(bm, col, W, (0.575 * k, 0, (top - 0.14) * k), 0.04 * k, 0.036 * k, 0.010 * k, (0.70, 0.55, 0.12), tilt=-0.4)
    return out


def tint_giraffe(p, c, k):
    """Coat pattern: brown patches with pale seams on body and neck, plain pale lower legs."""
    if p.z < 1.25 * k or c == DARK:
        return PALE if p.z < 1.25 * k and p.z > 0.12 * k else c
    s, best, second = 0.34 * k, 9.0, 9.0
    i, j, m = (math.floor(v / s) for v in p)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for d in (-1, 0, 1):
                q = Vector([(n + 0.15 + 0.7 * hashed(i + a + 57 * (m + d), j + b, 40 + e)) * s for e, n in enumerate((i + a, j + b, m + d))])
                r = (p - q).length / s
                best, second = (r, best) if r < best else (best, min(second, r))
    return PALE if second - best < 0.13 else (0.36, 0.17, 0.055)


def tint_tiger(p, c, k):
    """Broken dark stripes round body, legs and tail."""
    wave = math.sin((p.x * 1.0 + 0.10 * math.sin(p.z * 9.0 / k + p.y * 5.0) + 0.05 * math.sin(p.y * 17.0 / k)) * 33.0 / k)
    cut = 0.62 + 0.45 * value_noise(p.x * 3.0 / k, p.z * 4.0 / k + 7.0 * (p.y > 0), 1.0, 91)
    belly = p.z < 0.52 * k and abs(p.y) < 0.12 * k
    return STRIPE if wave > cut and not belly else TIGER_W


def tint_gorilla(p, c, k):
    """Black coat; grown males (k near 1) carry a silver saddle that fades into the shoulders and flanks."""
    c = tint_skin(p, c, k)
    if k < 0.95:
        return c
    x = min(1.0, max(0.0, (0.16 * k - p.x) / (0.34 * k))) * min(1.0, max(0.0, (p.z - 0.74 * k) / (0.26 * k)))
    x *= min(1.0, max(0.0, (p.x + 0.72 * k) / (0.2 * k)))
    x = x * x * (3 - 2 * x) * (0.85 + 0.25 * value_noise(p.x * 9.0 / k, p.y * 9.0 / k + p.z * 7.0 / k, 1.0, 93))
    return tuple(a + (b - a) * min(1.0, x) for a, b in zip(c, SILVER))


def tint_skin(p, c, k):
    """Soft blotches and a darker belly line for the grey giants."""
    n = 1.0 + 0.16 * value_noise(p.x * 2.2 / k, p.y * 2.2 / k + 3.0 * p.z / k, 1.0, 92)
    return tuple(min(1.0, v * n) for v in c)


TINT = {"giraffe": tint_giraffe, "tiger": tint_tiger, "gorilla": tint_gorilla}
# kind -> (voxel edge as a share of the scale, smoothing passes, triangles kept; patterned coats keep the even voxel grid)
ORGANIC = {"asian": (0.085, 5, 1500), "african": (0.085, 5, 1500), "giraffe": (0.072, 3, 99999), "rhino_in": (0.062, 4, 1200),
           "rhino_w": (0.062, 4, 1200), "hippo": (0.062, 5, 1000), "gaur": (0.055, 4, 1200), "tiger": (0.038, 3, 99999),
           "gorilla": (0.045, 4, 1000), "chimp": (0.032, 4, 900), "orang": (0.038, 4, 1000), "pelican": (0.017, 2, 800), "spoonbill": (0.014, 2, 700)}


# Loop 40: small parts set on the finished skin: (ray origin, ray direction, radius, colour, how deep the ball sits)
EYE, NAIL = (0.012, 0.010, 0.009), (0.40, 0.36, 0.30)


def side_pair(fw, z, r, color=EYE, sd=1.6):
    return [((fw, s * sd, z), (0.0, -s, 0.0), r, color) for s in (1, -1)]


def front_pair(sd, z, r, color=EYE, fw=2.5):
    return [((fw, s * sd, z), (-1.0, 0.0, 0.0), r, color) for s in (1, -1)]


def nails(feet, r_leg, r, z, n=3):
    """Toenails across the front of every foot."""
    return [((f + 1.0 * math.cos(a), s + 1.0 * math.sin(a), z), (-math.cos(a), -math.sin(a), 0.0), r, NAIL)
            for f, s in feet for a in (0.62 * (i - (n - 1) / 2) for i in range(n))]


ELEPHANT_FEET = ((1.05, 0.55), (1.05, -0.55), (-1.05, 0.55), (-1.05, -0.55))
DETAILS = {
    "asian": side_pair(1.78, 2.50, 0.055, sd=2.0) + nails(ELEPHANT_FEET, 0.36, 0.085, 0.10),
    "african": side_pair(1.84, 2.48, 0.055, sd=2.0) + nails(ELEPHANT_FEET, 0.36, 0.085, 0.10),
    "giraffe": side_pair(1.56, 4.60, 0.042),
    "rhino_in": side_pair(1.36, 1.10, 0.036) + front_pair(0.10, 0.78, 0.035) + nails(((0.85, 0.42), (0.85, -0.42), (-0.85, 0.42), (-0.85, -0.42)), 0.2, 0.05, 0.06),
    "rhino_w": side_pair(1.38, 0.98, 0.036) + nails(((0.85, 0.42), (0.85, -0.42), (-0.85, 0.42), (-0.85, -0.42)), 0.2, 0.05, 0.06),
    "hippo": side_pair(1.36, 1.16, 0.042) + front_pair(0.20, 0.86, 0.035),
    "gaur": side_pair(1.33, 1.30, 0.034) + front_pair(0.05, 1.00, 0.024),
    "tiger": front_pair(0.075, 0.87, 0.024) + [((2.5, 0.0, 0.80), (-1.0, 0.0, 0.0), 0.026, (0.45, 0.20, 0.18))],
    "gorilla": front_pair(0.075, 1.415, 0.024) + front_pair(0.035, 1.30, 0.020),
    "chimp": front_pair(0.075, 1.415, 0.026) + front_pair(0.03, 1.30, 0.018),
    "orang": front_pair(0.065, 1.155, 0.019) + front_pair(0.02, 1.055, 0.013),
    "pelican": side_pair(0.335, 0.995, 0.013), "spoonbill": side_pair(0.335, 1.062, 0.011),
}
# tusks stay out of the skin, whose voxels are too coarse for them: centre line (forward, side, up) and radii
TUSKS = {"asian": (((1.85, 0.30, 2.02), (2.25, 0.36, 1.72), (2.62, 0.38, 1.66)), (0.075, 0.065, 0.025), 0.85),
         "african": (((1.85, 0.32, 1.98), (2.30, 0.40, 1.60), (2.78, 0.40, 1.56)), (0.085, 0.07, 0.025), 0.0)}
DETAIL_SCALE = {"chimp": 0.68}


def details(kind, k, verts, faces):
    """Tusks, and eyes, nostrils and nails as small flat balls where a ray meets the skin. Returns [(verts, faces, colour)]."""
    tree, out = BVHTree.FromPolygons(verts, faces), []
    q = k * DETAIL_SCALE.get(kind, 1.0)
    for origin, direction, r, color in DETAILS.get(kind, ()):
        hit = tree.ray_cast(Vector(origin) * q, Vector(direction))
        if hit[0] is None:
            raise ValueError(f"{kind}: a detail ray from {origin} misses the skin")
        n = Vector(direction) * -1.0                       # the ray axis: skin normals are too bumpy to aim small parts
        side = n.cross(Vector((0.0, 0.0, 1.0))).normalized()
        up, ball, tris = side.cross(n), [], []
        for ring, rad in ((0.0, 1.0), (0.62, 0.72)):
            ball += [hit[0] + (side * math.cos(a) * rad + up * math.sin(a) * rad + n * ring * 0.7) * r * q for a in (2 * math.pi * i / 8 for i in range(8))]
        ball = [v - n * 0.35 * r * q for v in ball] + [hit[0] + n * 0.45 * r * q]
        tris = [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)] + [(8 + i, 8 + (i + 1) % 8, 16) for i in range(8)]
        out.append((ball, tris, color))
    line, radii, grown = TUSKS.get(kind, ((), (), 9.0))
    for s in ((1, -1) if k > grown else ()):
        ring = [Vector((f, sd * s, z)) * k for f, sd, z in line]
        tube = [p + Vector((0.0, math.cos(a), math.sin(a))) * rad * k for p, rad in zip(ring, radii) for a in (2 * math.pi * i / 7 for i in range(7))]
        out.append((tube, [(7 * j + i, 7 * j + (i + 1) % 7, 7 * j + 7 + (i + 1) % 7, 7 * j + 7 + i) for j in range(2) for i in range(7)] + [tuple(range(14, 21))], IVORY))
    return out


def workshop():
    """A side scene, so evaluating one animal's modifiers does not re-evaluate thousands of plants."""
    return bpy.data.scenes.get("workshop") or bpy.data.scenes.new("workshop")


def evaluated(obj):
    shop = workshop()
    with bpy.context.temp_override(scene=shop, view_layer=shop.view_layers[0]):
        return obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data


def organic(name, build_parts, kind, k, lite):
    """Loop 36: melt an animal's frustums and slabs into one smooth skin (voxel remesh, smoothing, decimation) and paint it
    from the nearest original part plus the species pattern. Built at the origin facing +X. Returns (verts, faces, colours)."""
    bm = bmesh.new()
    col = color_layer(bm)
    build_parts(bm, col, frame((0.0, 0.0, 0.0), 0.0))
    src = [(v.co.copy(), tuple(v[col])[:3]) for v in bm.verts]
    tree = KDTree(len(src))
    for i, (co, _) in enumerate(src):
        tree.insert(co, i)
    tree.balance()
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    workshop().collection.objects.link(obj)
    voxel, passes, tris = ORGANIC[kind]
    mod = obj.modifiers.new("skin", "REMESH")
    mod.mode, mod.voxel_size = "VOXEL", voxel * k * (1.5 if lite else 1.0)
    mod = obj.modifiers.new("smooth", "SMOOTH")
    mod.factor, mod.iterations = 0.5, passes
    count = len(evaluated(obj).polygons) * 2
    mod = obj.modifiers.new("fewer", "DECIMATE")
    mod.ratio = min(1.0, (min(tris, 1200) * 0.33 if lite else tris) / max(1, count))
    out = evaluated(obj)
    verts, faces = [v.co.copy() for v in out.vertices], [tuple(p.vertices) for p in out.polygons]
    low = min(v.z for v in verts)
    tint, cols = TINT.get(kind, tint_skin), []
    for v in verts:
        near = tree.find_n(v, 2)
        a, b = near[0], near[-1]
        t = a[2] / max(1e-6, a[2] + b[2])
        c = tuple(p + (q - p) * t for p, q in zip(src[a[1]][1], src[b[1]][1]))
        cols.append(tint(v, c, k))
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    return [Vector((v.x, v.y, v.z - low)) for v in verts], faces, cols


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


def check_fauna(animals, layout, species, heights, lighting, slack=0.0):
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
        if a["k"] >= ADULT_MIN_SCALE and not lo * (1 - slack) <= heights[i] <= hi * (1 + slack):
            raise ValueError(f"{a['kind']} in {a['en']} is {heights[i]:.2f} m tall, outside {lo}-{hi} m")


BUILDERS = {
    "giraffe": giraffe, "hippo": hippo, "gaur": gaur, "tiger": tiger, "orang": orang,
    "asian": lambda b, c, w, k, r: elephant(b, c, w, k, False, r), "african": lambda b, c, w, k, r: elephant(b, c, w, k, True, r),
    "rhino_in": lambda b, c, w, k, r: rhino(b, c, w, k, False, r), "rhino_w": lambda b, c, w, k, r: rhino(b, c, w, k, True, r),
    "gorilla": lambda b, c, w, k, r: ape(b, c, w, k, r, True, k >= 0.95), "chimp": lambda b, c, w, k, r: ape(b, c, w, k, r, False, False),
    "pelican": lambda b, c, w, k, r: bird(b, c, w, k, r, True), "spoonbill": lambda b, c, w, k, r: bird(b, c, w, k, r, False),
}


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
            pts, faces, cols = organic("tmp_animal", lambda b, c, w: BUILDERS[kind](b, c, w, k, rng), kind, k, ctx["lite"])  # noqa: B023
            verts = [bm.verts.new(W(*p)) for p in pts]
            for v, c in zip(verts, cols):
                v[col] = (*c, 1.0)
            for f in {frozenset(f): f for f in faces}.values():        # decimation can leave the same triangle twice
                bm.faces.new([verts[i] for i in f]).smooth = True
            for ball, tris, c in ([] if ctx["lite"] else details(kind, k, pts, faces)):
                dots = [bm.verts.new(W(*p)) for p in ball]
                paint(dots, col, c)
                for t in tris:
                    bm.faces.new([dots[i] for i in t]).smooth = True
            a["height"] = max(v.co.z for v in verts) - a["base"]   # top of the animal (back, head or horn)
            a["foot"] = max(math.hypot(v.co.x - a["p"][0], v.co.y - a["p"][1]) for v in verts)
        ctx["objects"].append(bmesh_object("fauna_" + zone, bm, [ctx["materials"]["foliage_vc"]], (0.0, 0.0, 0.0), zone))
    if bpy.data.scenes.get("workshop"):
        bpy.data.scenes.remove(workshop())
    heights = [a.get("height", 0.0) for a in animals]
    check_fauna(animals, layout, data.get("species", {}), heights, data["lighting"],
                slack=0.06 if ctx["lite"] else 0.0)    # coarse phone shapes lose the horn tips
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
