"""Trees, palms, bamboo, ground cover (P2). Functions only, deterministic (seeded from layout ids).

Loop 9: island_clumps() scatters seeded trees on each Karanji island mound (one merged object per
island, two materials: bark, vertex-coloured foliage), clear of the footbridge.
Loop 10 adds the mainland: seeded rows along both sides of the main loop, trees ringing every moated
enclosure, rows along the lakeside walk, and a staggered two-row belt straddling the outer zone edge
(hides the zone/context colour seam); one merged object per zone (flora_trees_zNN). Every trunk keeps
clear of footprints, paths/spurs/aprons/plaza/bridge (paths leaves ctx["path_keepout"]), water,
islands, the gateway and low cameras' sight corridors; check_sites() fails the build (G1) if one does not.
Loop 11 replaces the faceted crowns with smooth seeded lathe crowns (round broadleaf with offset lobes,
wide rain tree, columnar ashoka), each tree with its own vertex-coloured green (darker underside), and
adds shrub clusters (moat rings, dry lake shore, inner belt edge; some bougainvillea in bloom) and low
ground-cover clumps conforming to the terrain, all in the zone's flora object; check_low() keeps them
clear of footprints, paths, water, islands, the gate and sight corridors (radius-aware).
Loop 12 groups the low vegetation and loosens the rows: ground cover grows in clusters under a seeded
value-noise mask as low 3D tufts tinted close to the lawn; shore shrubs stand in loose groups of 2-5
spread across the dry shore band; mainland row candidates get along-row and across-row jitter, random
gaps and occasional pairs (loosen_row, loosen_ring), still filtered by the same clearance rules.
Loop 13 keeps every tree, palm and bamboo clump (trunk distance minus crown radius) at least CAM_CLEAR
from each low eval/check camera and out of its foreground view cone (CAM_CONE_R); breaks the perimeter belt into irregular groups (3-7 trees scattered
across the edge band) with open gaps between them (belt_groups); and adds coconut palms (leaning ringed
trunk, drooping folded fronds) in small groups along the lakeside walk and main loop, and bamboo clumps
(plumes over a few culms) beside the moats, all in the zone's flora object (palm_bamboo_sites).
Loop 14 keeps palms out of eye-level cameras' view cones within PALM_EYE_R (no palm on cam2's skyline
over the gate wall) and gives every palm crown room (trunk >= PALM_CROWN_ROOM x (r + r_other) from every
other tree); check_palms() fails the build otherwise. Palms get thicker trunks and darker frond tips;
Loop 15 widens that view-cone rule from eye-level cameras to every low camera (z < SIGHT_CAM_Z), so no palm
crown stands among cam3's cypresses;
bamboo clumps get BAMBOO_CULMS culms and a centre plume plus BAMBOO_SIDE side plumes. The final tree
sites go to ctx["tree_sites"] so props.py keeps street furniture clear of trunks.
"""
import math
import random
import zlib

import bmesh

import terrain
from landmarks import island_crest, island_radius_at, island_surface_z, island_terms
from meshkit import bmesh_object, cone

ISLAND_TREE_F = 0.75      # trees only inside this fraction of the island radius
TREE_SPACING = 6.0        # metres between trunks
BRIDGE_CLEAR = 3.0        # metres from the footbridge deck edge
TREES_PER_100M2 = 0.95    # target density on the usable mound area



# ---- Loop 11: smooth seeded crowns, per-tree foliage colour, shrubs, ground cover --------------
# Every crown, shrub and clump is a lathe: rings of (radius factor, height factor) around an axis,
# closed by an apex vertex, with seeded radial noise per vertex, smooth shaded. Foliage colour is a
# per-vertex "Col" attribute (one vertex-coloured foliage material): a per-plant base green with a
# darker underside and brighter top, so neighbouring trees differ and crowns read as volumes.

COL_ATTR = "Col"
CROWN_SEG = 7
LOBE_SEG = 5
SHADE_LOW, SHADE_TOP = 0.62, 1.12     # colour multiplier at the lowest ring and at the apex

# (radius factor, height factor) rings, bottom to top; apex at height factor 1.0
PROFILES = {
    "round": ((0.55, 0.00), (0.98, 0.25), (0.90, 0.60), (0.50, 0.86)),
    "wide": ((0.66, 0.00), (1.00, 0.30), (0.80, 0.68), (0.38, 0.90)),
    "column": ((0.70, 0.00), (1.00, 0.24), (0.72, 0.60), (0.34, 0.86)),
    "shrub": ((0.90, 0.00), (1.00, 0.38), (0.55, 0.85)),
    "clump": ((1.00, 0.00), (0.55, 0.65)),
    "tuft": ((1.00, 0.00), (0.82, 0.32), (0.42, 0.78)),
}

# (dark end, light end) linear RGB greens per plant kind; a plant lerps between them and jitters value
GREENS = {
    "round": ((0.030, 0.095, 0.028), (0.105, 0.200, 0.042)),
    "wide": ((0.065, 0.145, 0.034), (0.150, 0.230, 0.048)),
    "column": ((0.020, 0.075, 0.026), (0.045, 0.125, 0.035)),
    "shrub": ((0.035, 0.100, 0.028), (0.090, 0.180, 0.040)),
    "clump": ((0.130, 0.215, 0.070), (0.300, 0.300, 0.120)),
    "palm": ((0.055, 0.120, 0.025), (0.140, 0.205, 0.040)),
    "bamboo": ((0.070, 0.135, 0.025), (0.150, 0.215, 0.045)),
}
LAWN = (0.24, 0.31, 0.14)              # materials.PRESETS["ground"] base colour (the mainland lawn)
TUFT_TINT = ((0.78, 0.95), (0.88, 1.02), (0.70, 0.90))   # per-channel lawn multipliers for a tuft
BLOOM = (0.33, 0.035, 0.11)           # bougainvillea magenta, flowers through the Mysuru winter
BLOOM_SHARE = 0.10                    # share of shrub clusters in flower


def color_layer(bm):
    return bm.verts.layers.float_color.get(COL_ATTR) or bm.verts.layers.float_color.new(COL_ATTR)


def leaf_color(rng, kind):
    (a, b) = GREENS[kind]
    t, v = rng.random(), rng.uniform(0.85, 1.15)
    return tuple(min(1.0, (a[i] + (b[i] - a[i]) * t) * v) for i in range(3))


def tuft_color(rng):
    """Ground-cover green: the lawn colour, slightly darker and greener, so tufts read as lawn texture."""
    return tuple(c * rng.uniform(*m) for c, m in zip(LAWN, TUFT_TINT))


def lathe(bm, col, rng, x, y, z, h, r, profile, color, segments=CROWN_SEG, mat_index=1, noise=0.12,
          ground=None, shade_low=SHADE_LOW):
    """Closed smooth blob: rings from `profile` scaled by r (radius) and h (height above z), apex on
    top, bottom closed by a centre vertex. ground(x, y) -> z conforms the bottom ring to the terrain."""
    turn = rng.uniform(0.0, 2 * math.pi)
    rings = []
    for k, (rf, hf) in enumerate(profile):
        ring = []
        for i in range(segments):
            a = turn + 2 * math.pi * i / segments
            rr = r * rf * (1.0 + rng.uniform(-noise, noise))
            px, py = x + rr * math.cos(a), y + rr * math.sin(a)
            pz = ground(px, py) - 0.08 if (ground and k == 0) else z + h * hf * (1.0 + rng.uniform(-0.04, 0.04))
            ring.append(bm.verts.new((px, py, pz)))
        rings.append((ring, hf))
    apex = bm.verts.new((x + rng.uniform(-0.08, 0.08) * r, y + rng.uniform(-0.08, 0.08) * r, z + h))
    base = bm.verts.new((x, y, (ground(x, y) - 0.08) if ground else z + h * profile[0][1] + 0.05 * h))
    for ring, hf in rings:
        shade = shade_low + (SHADE_TOP - shade_low) * hf
        for v in ring:
            v[col] = (*(min(1.0, c * shade) for c in color), 1.0)
    apex[col] = (*(min(1.0, c * SHADE_TOP) for c in color), 1.0)
    base[col] = (*(c * shade_low * 0.8 for c in color), 1.0)
    faces = []
    for (a, _), (b, _) in zip(rings, rings[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            faces.append(bm.faces.new((a[i], a[j], b[j], b[i])))
    top = rings[-1][0]
    for i in range(segments):
        faces.append(bm.faces.new((top[i], top[(i + 1) % segments], apex)))
    bottom = rings[0][0]
    if not ground:
        for i in range(segments):
            faces.append(bm.faces.new((bottom[(i + 1) % segments], bottom[i], base)))
    else:
        bm.verts.remove(base)
    for f in faces:
        f.material_index = mat_index
        f.smooth = True
    return faces


def trunk(bm, col, x, y, z, top, r0, r1, bark=0):
    for f in cone(bm, x, y, z - 0.3, top, r0, r1, segments=5, mat_index=bark, caps=False):
        f.smooth = True


def tree_round(bm, col, rng, x, y, z, h, r, color, bark=0, leaf=1):
    """Broadleaf: trunk to 0.5 h, main crown from 0.36 h, plus one or two smaller offset lobes."""
    trunk(bm, col, x, y, z, z + 0.5 * h, 0.06 * h, 0.035 * h, bark)
    lathe(bm, col, rng, x, y, z + 0.36 * h, 0.64 * h, r, PROFILES["round"], color, mat_index=leaf)
    for _ in range(rng.random() < 0.6):
        a, f = rng.uniform(0.0, 2 * math.pi), rng.uniform(0.55, 0.72)
        lx, ly = x + 0.55 * r * math.cos(a), y + 0.55 * r * math.sin(a)
        tint = tuple(c * rng.uniform(0.9, 1.12) for c in color)
        lathe(bm, col, rng, lx, ly, z + rng.uniform(0.42, 0.55) * h, 0.42 * h * f / 0.65, r * f,
              PROFILES["round"], tint, segments=LOBE_SEG, mat_index=leaf)


def tree_wide(bm, col, rng, x, y, z, h, r, color, bark=0, leaf=1):
    """Rain tree: short trunk, low wide flat crown (r ~ 0.5 h) with a flatter side lobe."""
    trunk(bm, col, x, y, z, z + 0.55 * h, 0.07 * h, 0.04 * h, bark)
    lathe(bm, col, rng, x, y, z + 0.46 * h, 0.54 * h, r, PROFILES["wide"], color, mat_index=leaf)
    if rng.random() < 0.5:
        return
    a = rng.uniform(0.0, 2 * math.pi)
    lathe(bm, col, rng, x + 0.5 * r * math.cos(a), y + 0.5 * r * math.sin(a), z + 0.52 * h, 0.36 * h, 0.6 * r,
          PROFILES["wide"], tuple(c * rng.uniform(0.9, 1.1) for c in color), segments=LOBE_SEG, mat_index=leaf)


def tree_column(bm, col, rng, x, y, z, h, r, color, bark=0, leaf=1):
    """Ashoka (Polyalthia longifolia): tall narrow drooping column, trunk hidden but for the base."""
    trunk(bm, col, x, y, z, z + 0.2 * h, 0.04 * h, 0.03 * h, bark)
    lathe(bm, col, rng, x, y, z + 0.1 * h, 0.9 * h, r, PROFILES["column"], color, mat_index=leaf, noise=0.08)

def paint(faces, col, color):
    for f in faces:
        for v in f.verts:
            v[col] = (*color, 1.0)


def tree_palm(bm, col, rng, x, y, z, h, r, color, bark=0, leaf=1):
    """Loop 13 coconut palm: thin leaning trunk (bark, rings curve away from vertical) and 8 drooping
    fronds, each a folded V strip (ridge up, edges down) that rises, arcs out to r and droops at the tip.
    Foliage material is double sided in glTF, so the single-sided fronds read from below too."""
    a0, lean = rng.uniform(0.0, 2 * math.pi), rng.uniform(0.04, 0.13) * h
    lx, ly = math.cos(a0), math.sin(a0)

    def axis(t):
        return (x + lx * lean * t * t, y + ly * lean * t * t, z - 0.3 + (0.97 * h + 0.3) * t)
    rings = []
    for k, t in enumerate((0.0, 0.35, 0.7, 1.0)):
        cx, cy, cz = axis(t)
        rr = 0.30 - 0.10 * t      # loop 14: thicker trunk (was 0.20 - 0.07 t)
        rings.append([bm.verts.new((cx + rr * math.cos(2 * math.pi * i / 5), cy + rr * math.sin(2 * math.pi * i / 5), cz))
                      for i in range(5)])
    for a, b in zip(rings, rings[1:]):
        for i in range(5):
            j = (i + 1) % 5
            f = bm.faces.new((a[i], a[j], b[j], b[i]))
            f.material_index, f.smooth = bark, True
    tx, ty, tz = axis(1.0)
    turn = rng.uniform(0.0, 2 * math.pi)
    for n in range(8):
        a = turn + 2 * math.pi * n / 8 + rng.uniform(-0.2, 0.2)
        ca, sa = math.cos(a), math.sin(a)
        L = r * rng.uniform(0.85, 1.1)
        rise, droop = rng.uniform(0.35, 0.55), rng.uniform(0.75, 1.0)
        c = tuple(min(1.0, v * rng.uniform(0.85, 1.12)) for v in color)
        ridge, left, right = [], [], []
        for k, u in enumerate((0.0, 0.34, 0.68, 1.0)):
            d, dz = L * u, L * (rise * u - droop * u * u)
            px, py, pz = tx + ca * d, ty + sa * d, tz + dz
            rv = bm.verts.new((px, py, pz))
            rv[col] = (*(min(1.0, v * (1.05 - 0.35 * u)) for v in c), 1.0)   # loop 14: darker tips
            ridge.append(rv)
            if k < 3:
                w = L * (0.05, 0.17, 0.13)[k]
                for side, lst in ((1, left), (-1, right)):
                    ev = bm.verts.new((px - sa * w * side, py + ca * w * side, pz - 0.45 * w))
                    ev[col] = (*(min(1.0, v * (0.9 - 0.3 * u)) for v in c), 1.0)
                    lst.append(ev)
        faces = []
        for k in range(2):
            faces.append(bm.faces.new((ridge[k], left[k], left[k + 1], ridge[k + 1])))
            faces.append(bm.faces.new((ridge[k], ridge[k + 1], right[k + 1], right[k])))
        faces.append(bm.faces.new((ridge[2], left[2], ridge[3])))
        faces.append(bm.faces.new((ridge[2], ridge[3], right[2])))
        for f in faces:
            f.material_index, f.smooth = leaf, True
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()


BAMBOO_PLUME = ((0.45, 0.00), (1.00, 0.30), (0.85, 0.62), (0.40, 0.88))


def tree_bamboo(bm, col, rng, x, y, z, h, r, color, bark=0, leaf=1):
    """Loop 13 bamboo clump, fuller in loop 14: BAMBOO_CULMS green culms of mixed height under a tall
    centre plume and BAMBOO_SIDE plumes around it at two heights, so the clump reads as a dense fan of
    stems, not one blob on sticks."""
    culm = tuple(v * 0.75 for v in (0.20, 0.25, 0.07))
    for _ in range(BAMBOO_CULMS):
        a, d = rng.uniform(0.0, 2 * math.pi), rng.uniform(0.1, 0.55) * r
        paint(cone(bm, x + d * math.cos(a), y + d * math.sin(a), z - 0.3, z + rng.uniform(0.45, 0.7) * h,
                   0.09, 0.05, segments=3, mat_index=leaf, caps=False), col, culm)
    lathe(bm, col, rng, x, y, z + 0.32 * h, 0.68 * h, 0.55 * r, BAMBOO_PLUME, color, segments=LOBE_SEG,
          mat_index=leaf, noise=0.2)
    turn = rng.uniform(0.0, 2 * math.pi)
    for k in range(BAMBOO_SIDE):
        a = turn + 2 * math.pi / BAMBOO_SIDE * k + rng.uniform(-0.3, 0.3)
        f = rng.uniform(0.5, 0.9)
        d = rng.uniform(0.45, 0.75) * r
        tint = tuple(v * rng.uniform(0.82, 1.12) for v in color)
        lathe(bm, col, rng, x + d * math.cos(a), y + d * math.sin(a), z + rng.uniform(0.18, 0.32) * h,
              f * 0.72 * h, rng.uniform(0.34, 0.46) * r, BAMBOO_PLUME, tint, segments=LOBE_SEG,
              mat_index=leaf, noise=0.22)


BAMBOO_CULMS = 7
BAMBOO_SIDE = 5


TREE_KIT = {"round": tree_round, "wide": tree_wide, "column": tree_column, "palm": tree_palm, "bamboo": tree_bamboo}


def seg_dist(p, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / (ax * ax + ay * ay)))
    return math.dist(p, (a[0] + t * ax, a[1] + t * ay))


def island_sites(lm, bridges):
    """Seeded trunk sites (x, y, z, h, r) on an island: dart throwing in its usable disc."""
    rng = random.Random(zlib.crc32((lm["id"] + ":trees").encode()))
    terms = island_terms(lm)
    want = max(8, round(TREES_PER_100M2 * math.pi * (ISLAND_TREE_F * lm["radius"]) ** 2 / 100.0))
    cx, cy = lm["pos"]
    sites = []
    for _ in range(want * 40):
        if len(sites) >= want:
            break
        a = rng.uniform(0.0, 2 * math.pi)
        f = ISLAND_TREE_F * math.sqrt(rng.random())
        rr = island_radius_at(lm, a, terms) * f
        x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
        if any(math.dist((x, y), s[:2]) < TREE_SPACING for s in sites):
            continue
        if any(seg_dist((x, y), a_, b_) < hw + BRIDGE_CLEAR for a_, b_, hw in bridges):
            continue
        h = rng.uniform(7.0, 12.0)
        sites.append((x, y, island_surface_z(lm, x, y, terms), h, rng.uniform(0.28, 0.38) * h))
    return sites


def island_clumps(layout, mats, zones):
    bridges = [(tuple(b["points"][0]), tuple(b["points"][-1]), b["width"] / 2)
               for b in layout["landmarks"] if b.get("kind") == "bridge"]
    objs, report = [], {}
    for lm in layout["landmarks"]:
        if lm.get("kind") != "island" or lm.get("zone") not in zones:
            continue
        sites = island_sites(lm, bridges)
        bm = bmesh.new()
        col = color_layer(bm)
        rng = random.Random(zlib.crc32((lm["id"] + ":crowns").encode()))
        for x, y, z, h, r in sites:
            tree_round(bm, col, rng, x - lm["pos"][0], y - lm["pos"][1], z, h, r, leaf_color(rng, "round"))
        objs.append(bmesh_object(lm["id"] + "_trees", bm, [mats["bark"], mats["foliage_vc"]], lm["pos"], lm["zone"]))
        report[lm["id"]] = {"trees": len(sites), "crest_m": island_crest(lm)}
    return objs, report




# ---- Loop 10: mainland shade trees and the perimeter belt ---------------------------------------

PATH_ROW_OFF = 4.5        # metres from a ribbon kerb to a row trunk
PATH_ROW_STEP = 16.0      # spacing along the main loop
MOAT_OFF = 5.0            # metres outside an enclosure's outer kerb
MOAT_STEP = 18.0
WALK_STEP = 18.0
BELT_ROWS = (-7.0, 3.0)   # signed offsets across the outer zone edge (negative = inside the zones)
BELT_STEP = 14.0
BELT_JITTER = 4.0         # metres of across-edge jitter on belt trees (breaks the straight rows)
BELT_SKIP = 0.18          # fraction of belt candidates dropped at random (gaps read as natural)
SHAPE_SHARE = {"path": (0.45, 0.25), "moat": (0.25, 0.2), "walk": (0.25, 0.2), "belt": (0.25, 0.15)}  # (wide, column)
MAIN_SPACING = 7.0        # minimum trunk spacing on the mainland
FOOT_CLEAR = 2.0          # metres outside any footprint
PATH_CLEAR = 2.0          # metres outside any kerb
GATE_CLEAR = 45.0         # no trees this close to the gateway (keeps the user-approved gate view)
SIGHT_HALF = 18.0         # half-width of a low camera's sight corridor
SIGHT_CAM_Z = 60.0        # cameras below this height keep a corridor to their target
ROW_ALONG_J = 0.38        # loop 12: along-row jitter as a fraction of the row step
ROW_ACROSS_J = (-1.0, 3.5)  # metres added to the row offset (mostly away from the path)
ROW_SKIP = 0.16           # share of row candidates dropped (gaps)
ROW_PAIR = 0.22           # share of row candidates that get a second tree further out
ROW_PAIR_OFF = (5.0, 8.0)  # metres further out for that second tree
RING_ACROSS_J = (-0.5, 3.0)
CAM_CLEAR = 35.0          # loop 13: metres from a low eval/check camera to any crown rim
CAM_CONE_R = 70.0         # and no crown inside its view cone (half FOV + margin) this close
CAM_CONE_MARGIN = 5.0     # degrees
BELT_GAP = (24.0, 46.0)   # loop 13: metres along the outer edge between belt group centres
BELT_GROUP_N = (3, 7)
BELT_ALONG_SD = 7.5       # spread of a group along the edge
BELT_ACROSS = (-18.0, 6.0)  # spread across the edge (negative = inside the zones)
BELT_GROUP_JITTER = 1.0
BELT_GROUP_SKIP = 0.06
PALM_WALK_GAP = (12.0, 24.0)   # metres along the lakeside walk between palm group centres
PALM_MAIN_GAP = (34.0, 64.0)  # and along the main loop
PALM_N = (4, 6)
PALM_SPACING = 3.5        # palms stand close in a group, further from other trees
BAMBOO_PER_ENCLOSURE = 4
PALM_EYE_Z = SIGHT_CAM_Z  # loop 15: every low camera (was eye level only, 5 m); no palm in its view cone ...
PALM_EYE_R = 400.0        # ... within this range (palms off cam2's skyline and out of cam3's cypress midground)
PALM_CROWN_ROOM = 0.75    # palm trunk >= this x (r_palm + r_other) from every other trunk
BAMBOO_OFF = (2.5, 7.0)   # metres outside an enclosure's moat ring offset


def rect_gap(p, rect):
    dx = max(rect[0] - p[0], 0.0, p[0] - rect[2])
    dy = max(rect[1] - p[1], 0.0, p[1] - rect[3])
    inside = dx == 0.0 and dy == 0.0
    return -min(p[0] - rect[0], rect[2] - p[0], p[1] - rect[1], rect[3] - p[1]) if inside else math.hypot(dx, dy)


def item_rects(layout):
    """Footprint rects of everything on the ground that is not a path, island or backdrop."""
    out = []
    for it in layout["landmarks"] + layout.get("enclosures", []):
        if it.get("kind") in ("path", "walk", "bridge", "backdrop", "island", "lake") or "pos" not in it:
            continue
        x, y = it["pos"]
        w, d = it.get("size", [0, 0])
        out.append((it["id"], (x - w / 2, y - d / 2, x + w / 2, y + d / 2)))
    return out


def sight_lines(tour):
    return [(tuple(c["position"][:2]), tuple(c["target"][:2])) for c in tour["eval_cameras"] + tour.get("check_cameras", [])
            if c["position"][2] < SIGHT_CAM_Z]


def blocked(p, layout, keep, lake, sights, gate, islands):
    """Reason string when a trunk at p breaks a clearance rule, else ''."""
    for iid, rect in item_rects(layout):
        if rect_gap(p, rect) < FOOT_CLEAR:
            return "footprint " + iid
    for a, b, hw in keep["segments"]:
        if seg_dist(p, a, b) < hw + PATH_CLEAR:
            return "path"
    for rect in keep["rects"]:
        if rect_gap(p, rect) < PATH_CLEAR:
            return "plaza/apron"
    if lake:
        rho, th = terrain.lake_polar(p[0], p[1], lake)
        if rho / terrain.shore_scale(th, lake["shore"]) < 1.03:
            return "water"
    if any(math.dist(p, isl["pos"]) < isl["radius"] * 1.1 for isl in islands):
        return "island"
    if math.dist(p, gate) < GATE_CLEAR:
        return "gate"
    if any(seg_dist(p, a, b) < SIGHT_HALF for a, b in sights):
        return "sight"
    return ""


def along(line, step, closed=False):
    """(point, unit tangent) every `step` metres along a polyline."""
    pts = list(line) + ([line[0]] if closed else [])
    out, carry = [], step / 2
    for p, q in zip(pts, pts[1:]):
        seg = math.dist(p, q)
        if seg == 0:
            continue
        t = ((q[0] - p[0]) / seg, (q[1] - p[1]) / seg)
        s = carry
        while s < seg:
            out.append(((p[0] + t[0] * s, p[1] + t[1] * s), t))
            s += step
        carry = s - seg
    return out


def row_candidates(line, step, off, closed=False):
    out = []
    for (x, y), (tx, ty) in along(line, step, closed):
        for side in (-1, 1):
            out.append((x - ty * off * side, y + tx * off * side))
    return out


def loosen_row(line, step, off, rng, closed=False, sides=(-1, 1)):
    """Loop 12: row candidates with along-row and across-row jitter, random gaps and occasional pairs,
    so path and walk rows read as planted groups rather than an evenly spaced avenue."""
    out = []
    for (x, y), (tx, ty) in along(line, step, closed):
        for side in sides:
            if rng.random() < ROW_SKIP:
                continue
            s = rng.uniform(-ROW_ALONG_J, ROW_ALONG_J) * step
            o = off + rng.uniform(*ROW_ACROSS_J)
            nx, ny = -ty * side, tx * side
            out.append((x + tx * s + nx * o, y + ty * s + ny * o))
            if rng.random() < ROW_PAIR:
                o2 = o + rng.uniform(*ROW_PAIR_OFF)
                s2 = s + rng.uniform(-0.3, 0.3) * step
                out.append((x + tx * s2 + nx * o2, y + ty * s2 + ny * o2))
    return out


def loosen_ring(ring, step, rng):
    """Loop 12: moat ring candidates with along jitter, outward jitter and gaps (ring is drawn
    counter-clockwise, so the outward normal is (ty, -tx))."""
    out = []
    for (x, y), (tx, ty) in along(ring, step, closed=True):
        if rng.random() < ROW_SKIP:
            continue
        s = rng.uniform(-ROW_ALONG_J, ROW_ALONG_J) * step
        o = rng.uniform(*RING_ACROSS_J)
        out.append((x + tx * s + ty * o, y + ty * s - tx * o))
    return out


def outer_edges(zones):
    """Segments of the zone rects' outer boundary (pieces not shared with another zone), with the
    outward normal: [(a, b, n)]."""
    edges = []
    for z in zones:
        x0, y0, x1, y1 = z["rect"]
        for a, b, n in (((x0, y0), (x1, y0), (0, -1)), ((x1, y0), (x1, y1), (1, 0)),
                        ((x1, y1), (x0, y1), (0, 1)), ((x0, y1), (x0, y0), (-1, 0))):
            pts = [(a[0] + (b[0] - a[0]) * k / 200, a[1] + (b[1] - a[1]) * k / 200) for k in range(201)]
            run = []
            for p in pts:
                q = (p[0] + n[0] * 0.5, p[1] + n[1] * 0.5)
                inside_other = any(o is not z and o["rect"][0] < q[0] < o["rect"][2] and o["rect"][1] < q[1] < o["rect"][3]
                                   for o in zones)
                if inside_other:
                    if len(run) > 1:
                        edges.append((run[0], run[-1], n))
                    run = []
                else:
                    run.append(p)
            if len(run) > 1:
                edges.append((run[0], run[-1], n))
    return edges


def belt_candidates(zones):
    out = []
    for a, b, n in outer_edges(zones):
        for (x, y), _ in along([a, b], BELT_STEP):
            for k, off in enumerate(BELT_ROWS):
                shift = BELT_STEP / 2 if k else 0.0             # stagger the rows
                t = ((b[0] - a[0]), (b[1] - a[1]))
                L = math.hypot(*t)
                out.append((x + t[0] / L * shift + n[0] * off, y + t[1] / L * shift + n[1] * off))
    return out


def belt_groups(zones, rng):
    """Loop 13: irregular belt groups along the outer zone edge: [(x, y, group id)]. Group centres are a
    random gap apart, members scatter along (gaussian) and across (uniform band) the edge."""
    out, gid = [], 0
    for a, b, n in outer_edges(zones):
        L = math.dist(a, b)
        t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        s = rng.uniform(0.0, BELT_GAP[0])
        while s < L:
            for _ in range(rng.randint(*BELT_GROUP_N)):
                u = min(L, max(0.0, s + rng.gauss(0.0, BELT_ALONG_SD)))
                o = rng.uniform(*BELT_ACROSS)
                out.append((a[0] + t[0] * u + n[0] * o, a[1] + t[1] * u + n[1] * o, gid))
            gid += 1
            s += rng.uniform(*BELT_GAP)
    return out


def low_cams(tour):
    return [tuple(c["position"][:2]) for c in tour["eval_cameras"] + tour.get("check_cameras", [])
            if c["position"][2] < SIGHT_CAM_Z]


def low_cones(tour):
    """(position, view bearing, half angle in degrees) of every low camera."""
    out = []
    for c in tour["eval_cameras"] + tour.get("check_cameras", []):
        if c["position"][2] < SIGHT_CAM_Z:
            (x, y), (tx, ty) = c["position"][:2], c["target"][:2]
            out.append(((x, y), math.atan2(ty - y, tx - x), c.get("fov_deg", 50) / 2 + CAM_CONE_MARGIN))
    return out


def cam_gap(s, cams):
    return min((math.dist(s["p"], c) - s["r"] for c in cams), default=1e9)


def in_cone(s, cones):
    """True when a crown stands in a low camera's foreground: inside its view cone within CAM_CONE_R."""
    for (x, y), bearing, half in cones:
        d = math.dist(s["p"], (x, y))
        if d - s["r"] >= CAM_CONE_R:
            continue
        off = math.degrees(math.atan2(s["p"][1] - y, s["p"][0] - x) - bearing)
        off = (off + 180.0) % 360.0 - 180.0
        if abs(off) - math.degrees(math.asin(min(1.0, s["r"] / max(d, s["r"])))) < half:
            return True
    return False


def eye_cones(tour):
    """Loop 14: (position, bearing, half angle) of eye-level cameras (z < PALM_EYE_Z; loop 15: all low cameras)."""
    out = []
    for c in tour["eval_cameras"] + tour.get("check_cameras", []):
        if c["position"][2] < PALM_EYE_Z:
            (x, y), (tx, ty) = c["position"][:2], c["target"][:2]
            out.append(((x, y), math.atan2(ty - y, tx - x), c.get("fov_deg", 50) / 2 + CAM_CONE_MARGIN))
    return out


def in_eye_cone(s, cones):
    """True when a palm crown stands inside an eye-level camera's view cone within PALM_EYE_R."""
    for (x, y), bearing, half in cones:
        d = math.dist(s["p"], (x, y))
        if d - s["r"] >= PALM_EYE_R:
            continue
        off = math.degrees(math.atan2(s["p"][1] - y, s["p"][0] - x) - bearing)
        off = (off + 180.0) % 360.0 - 180.0
        if abs(off) - math.degrees(math.asin(min(1.0, s["r"] / max(d, s["r"])))) < half:
            return True
    return False


def check_palms(sites, tour):
    """Loop 14 build check (ValueError -> G1): palms off eye-level skylines, with crown room."""
    eyes = eye_cones(tour)
    palms = [s for s in sites if s["shape"] == "palm"]
    for s in palms:
        if in_eye_cone(s, eyes):
            raise ValueError(f"palm at ({s['p'][0]:.0f}, {s['p'][1]:.0f}) in an eye-level camera's view cone")
        for o in sites:
            if o is not s and math.dist(s["p"], o["p"]) < PALM_CROWN_ROOM * (s["r"] + o["r"]) - 1e-6:
                raise ValueError(f"palm at ({s['p'][0]:.0f}, {s['p'][1]:.0f}) crowds a crown at ({o['p'][0]:.0f}, {o['p'][1]:.0f})")


def palm_bamboo_sites(layout, tour, keep, lake, sites):
    """Loop 13: palm groups along the lakeside walk and main loop, bamboo clumps beside the moats, on
    their own seeded stream (the other trees stay put), filtered by the same clearance rules."""
    rng = random.Random(zlib.crc32(b"flora:palms:%d" % layout.get("seed", 0)))
    zones = layout["zones"]
    gate = next(lm["pos"] for lm in layout["landmarks"] if lm.get("kind") == "gate")
    islands = [lm for lm in layout["landmarks"] if lm.get("kind") == "island"]
    sights = sight_lines(tour)
    main_lm = next(lm for lm in layout["landmarks"] if lm.get("kind") == "path")
    eyes = eye_cones(tour)
    cands = []
    for line, gap, hw in [(wl, PALM_WALK_GAP, 2.3) for wl in keep["walk_lines"]] + \
            [(keep["main_line"], PALM_MAIN_GAP, main_lm["width"] / 2 + 0.3)]:
        samples = along(line, 1.0, closed=line is keep["main_line"])
        i = rng.randint(0, int(gap[0]))
        while i < len(samples):
            (x, y), (tx, ty) = samples[i]
            i += rng.randint(int(gap[0]), int(gap[1]))
            side = rng.choice((-1, 1))
            for _ in range(rng.randint(*PALM_N)):
                s_, o = rng.uniform(-8.0, 8.0), hw + rng.uniform(2.3, 8.0)
                cands.append(("palm", (x + tx * s_ - ty * o * side, y + ty * s_ + tx * o * side)))
    for en in layout.get("enclosures", []):
        x, y = en["pos"]
        w, d = en["size"]
        for _ in range(BAMBOO_PER_ENCLOSURE):
            a = rng.uniform(0.0, 2 * math.pi)
            o = MOAT_OFF + rng.uniform(*BAMBOO_OFF)
            ca, sa = math.cos(a), math.sin(a)
            k = 1.0 / max(abs(ca) / (w / 2 + o), abs(sa) / (d / 2 + o))   # onto the offset rectangle
            cands.append(("bamboo", (x + ca * k, y + sa * k)))
    out, rejected = [], {}
    for shape, p in cands:
        if shape == "palm":
            h, r = rng.uniform(9.0, 15.0), rng.uniform(3.4, 4.6)
        else:
            h, r = rng.uniform(7.0, 11.0), rng.uniform(2.4, 3.6)
        why = blocked(p, layout, keep, lake, sights, gate, islands)
        if not why and shape == "palm" and in_eye_cone({"p": p, "r": r}, eyes):
            why = "skyline"
        if not why:
            near = PALM_SPACING if shape == "palm" else 5.0
            if any(math.dist(p, o["p"]) < near for o in out) or any(math.dist(p, t["p"]) < (4.0 if shape == "palm" else 4.5) for t in sites):
                why = "spacing"
            elif any(math.dist(p, o["p"]) < PALM_CROWN_ROOM * (r + o["r"]) for o in out + sites
                     if shape == "palm" or o["shape"] == "palm"):
                why = "crown_room"
        if why:
            rejected[why.split(" ")[0]] = rejected.get(why.split(" ")[0], 0) + 1
            continue
        out.append({"p": p, "z": terrain.ground_z(p[0], p[1], lake), "h": h, "r": r, "shape": shape,
                    "group": shape, "zone": zone_of(p, zones)})
    return out, rejected


def zone_of(p, zones):
    best = min(zones, key=lambda z: rect_gap(p, z["rect"]))
    return best["id"]


def mainland_sites(layout, tour, keep, lake):
    """Seeded trunk sites by group (path, moat, walk, belt): jittered candidates, filtered by the
    clearance rules, thinned to MAIN_SPACING in group order."""
    rng = random.Random(zlib.crc32(b"flora:mainland:%d" % layout.get("seed", 0)))
    zones = layout["zones"]
    gate = next(lm["pos"] for lm in layout["landmarks"] if lm.get("kind") == "gate")
    islands = [lm for lm in layout["landmarks"] if lm.get("kind") == "island"]
    sights = sight_lines(tour)
    groups = {"path": [], "moat": [], "walk": [], "belt": []}
    main_lm = next(lm for lm in layout["landmarks"] if lm.get("kind") == "path")
    main_line = keep["main_line"]
    row_rng = random.Random(zlib.crc32(b"flora:rows:%d" % layout.get("seed", 0)))
    groups["path"] = loosen_row(main_line, PATH_ROW_STEP, main_lm["width"] / 2 + 0.3 + PATH_ROW_OFF, row_rng)
    for en in layout.get("enclosures", []):
        x, y = en["pos"]
        w, d = en["size"]
        hx, hy = w / 2 + MOAT_OFF, d / 2 + MOAT_OFF
        ring = [(x - hx, y - hy), (x + hx, y - hy), (x + hx, y + hy), (x - hx, y + hy)]
        groups["moat"] += loosen_ring(ring, MOAT_STEP, row_rng)
    for wl in keep["walk_lines"]:
        groups["walk"] += loosen_row(wl, WALK_STEP, 2.0 + 0.3 + PATH_ROW_OFF, row_rng)
    belt = belt_groups(zones, random.Random(zlib.crc32(b"flora:belt:%d" % layout.get("seed", 0))))
    groups["belt"] = [(x, y) for x, y, _ in belt]
    belt_gid = [g for _, _, g in belt]
    sites, rejected = [], {}
    for g in ("path", "moat", "walk", "belt"):
        for ci, (cx, cy) in enumerate(groups[g]):
            jit = BELT_GROUP_JITTER if g == "belt" else 1.5
            p = (cx + rng.uniform(-jit, jit), cy + rng.uniform(-jit, jit))
            skip = g == "belt" and rng.random() < BELT_GROUP_SKIP
            h = rng.uniform(8.0, 14.0)
            u = rng.random()
            wide, column = u < SHAPE_SHARE[g][0], SHAPE_SHARE[g][0] <= u < sum(SHAPE_SHARE[g])
            rng.random()                                      # loop 10's tone draw, kept so sites stay put
            why = blocked(p, layout, keep, lake, sights, gate, islands)
            if not why and skip:
                why = "belt_gap"
            if not why and any(math.dist(p, s["p"]) < MAIN_SPACING for s in sites):
                why = "spacing"
            if why:
                rejected[why.split(" ")[0]] = rejected.get(why.split(" ")[0], 0) + 1
                continue
            r = (rng.uniform(0.45, 0.55) if wide else rng.uniform(0.28, 0.36)) * h
            shape = "wide" if wide else "column" if column else "round"
            if column:
                h, r = h * 1.2, 0.17 * h
            sites.append({"p": p, "z": terrain.ground_z(p[0], p[1], lake), "h": h, "r": r, "shape": shape,
                          "group": g, "zone": zone_of(p, zones), "bgid": belt_gid[ci] if g == "belt" else None})
    more, rej2 = palm_bamboo_sites(layout, tour, keep, lake, sites)
    for k, v in rej2.items():
        rejected["pb_" + k] = rejected.get("pb_" + k, 0) + v
    cams, cones = low_cams(tour), low_cones(tour)
    kept = [s for s in sites + more if cam_gap(s, cams) >= CAM_CLEAR and not in_cone(s, cones)]
    rejected["camera"] = len(sites) + len(more) - len(kept)
    return kept, rejected


def check_sites(sites, layout, keep, lake, tour):
    """Build check (ValueError -> G1): every site obeys the clearance rules."""
    gate = next(lm["pos"] for lm in layout["landmarks"] if lm.get("kind") == "gate")
    islands = [lm for lm in layout["landmarks"] if lm.get("kind") == "island"]
    sights = sight_lines(tour)
    cams, cones = low_cams(tour), low_cones(tour)
    for s in sites:
        why = blocked(s["p"], layout, keep, lake, sights, gate, islands)
        if not why and (cam_gap(s, cams) < CAM_CLEAR or in_cone(s, cones)):
            why = "camera"
        if why:
            raise ValueError(f"tree at ({s['p'][0]:.0f}, {s['p'][1]:.0f}) breaks clearance: {why}")


def coverage(sites, layout, keep):
    main_lm = next(lm for lm in layout["landmarks"] if lm.get("kind") == "path")
    kerb = main_lm["width"] / 2 + 0.3
    samples = along(keep["main_line"], 4.0)
    covered = sum(1 for p, _ in samples if any(math.dist(p, s["p"]) < kerb + 12.0 for s in sites))
    per_en = {}
    for en in layout.get("enclosures", []):
        x, y = en["pos"]
        w, d = en["size"]
        rect = (x - w / 2, y - d / 2, x + w / 2, y + d / 2)
        per_en[en["id"]] = sum(1 for s in sites if rect_gap(s["p"], rect) < 15.0)
    gate = next(lm["pos"] for lm in layout["landmarks"] if lm.get("kind") == "gate")
    belt = [p for a, b, _ in outer_edges(layout["zones"]) for p, _ in along([a, b], 5.0) if math.dist(p, gate) > GATE_CLEAR + 10]
    belt_cov = sum(1 for p in belt if any(math.dist(p, s["p"]) < 10.0 for s in sites))
    return {"main_loop_cov": round(covered / max(1, len(samples)), 3), "min_per_enclosure": min(per_en.values()),
            "belt_cov": round(belt_cov / max(1, len(belt)), 3)}


# ---- Loop 11: shrubs and ground cover ------------------------------------------------------------

SHRUB_MOAT_OFF = 2.8      # metres outside an enclosure rect (between the moat kerb and the tree ring)
SHRUB_STEP = 8.0
SHORE_RR = (1.05, 1.13)   # shrub band on dry shore, in normalised shoreline radius
SHORE_STEP = 9.0
BELT_SHRUB_OFF = -13.0    # inside the zones, along the inner edge of the tree belt
BELT_SHRUB_STEP = 9.0
BELT_SHRUB_SKIP = 0.3
CLUMP_PER_M2 = 1 / 420.0  # loop 11 ground-cover density (kept for reference; loop 12 clusters below)
CLUMP_SPACING = 9.0
SHORE_GROUP_GAP = (13.0, 30.0)   # loop 12: metres along the shore between shrub group centres
SHORE_GROUP_N = (2, 5)
SHORE_ACROSS = (-1.5, 6.0)       # metres outward from the band line (water side is rejected anyway)
SHORE_ALONG_SD = 2.6
CLUSTER_PER_M2 = 1 / 1150.0      # loop 12: cluster-centre candidates per m^2 of zone area
NOISE_CELL = 70.0                # metres per value-noise cell (mask wavelength)
NOISE_CUT = 0.42                 # clusters only where the mask exceeds this
CLUSTER_N = (3, 9)
CLUSTER_R = (3.5, 8.0)           # cluster radius, metres
TUFT_OVERLAP = 0.75              # tufts may overlap: centres >= this x (r1 + r2) apart
TRUNK_CLEAR = 1.0         # metres between a trunk and a shrub's or clump's rim


def plant_rng(tag, p):
    return random.Random(zlib.crc32(b"%s:%d:%d" % (tag.encode(), round(p[0] * 10), round(p[1] * 10))))


def blocked_r(p, r, layout, keep, lake, sights, gate, islands, low=False):
    """Radius-aware clearance for shrubs (sight corridors kept) and ground cover (low=True: allowed
    in sight corridors, it never blocks a view). Reason string, or ''."""
    for iid, rect in item_rects(layout):
        if rect_gap(p, rect) < r + 0.5:
            return "footprint " + iid
    for a, b, hw in keep["segments"]:
        if seg_dist(p, a, b) < hw + r + 0.4:
            return "path"
    for rect in keep["rects"]:
        if rect_gap(p, rect) < r + 0.4:
            return "plaza/apron"
    for dx, dy in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)):
        if terrain.ground_z(p[0] + dx, p[1] + dy, lake) < -0.02:
            return "water"
    if any(math.dist(p, isl["pos"]) < isl["radius"] * 1.1 + r for isl in islands):
        return "island"
    if math.dist(p, gate) < GATE_CLEAR:
        return "gate"
    if not low and any(seg_dist(p, a, b) < SIGHT_HALF for a, b in sights):
        return "sight"
    return ""


def shore_line(lake, rr, step):
    """Points on the shoreline scaled by rr (normalised radius), about `step` metres apart."""
    (cx, cy), (rx, ry) = lake["pos"], lake["radii"]
    n = max(16, int(2 * math.pi * max(rx, ry) * rr / step))
    out = []
    for i in range(n):
        th = -math.pi + 2 * math.pi * i / n
        s = terrain.shore_scale(th, lake["shore"]) * rr
        out.append((cx + rx * s * math.cos(th), cy + ry * s * math.sin(th)))
    return out


def shore_groups(line, rng):
    """Loop 12: group centres every 13-30 m along the shore band line, each with 2-5 shrub positions
    scattered along it and outward across the dry band: [(centre, tangent, [offsets])]. """
    pts = along(line, 1.0, closed=True)
    out, i = [], int(rng.uniform(0, SHORE_GROUP_GAP[1]))
    while i < len(pts):
        (x, y), (tx, ty) = pts[i]
        offs = [(rng.gauss(0.0, SHORE_ALONG_SD), rng.uniform(*SHORE_ACROSS))
                for _ in range(rng.randint(*SHORE_GROUP_N))]
        out.append(((x, y), (tx, ty), offs))
        i += int(rng.uniform(*SHORE_GROUP_GAP))
    return out


def shrub_centres(layout, lake, rng):
    """Cluster centres by group (moat, shore, belt)."""
    groups = {"moat": [], "shore": [], "belt": []}
    for en in layout.get("enclosures", []):
        x, y = en["pos"]
        w, d = en["size"]
        hx, hy = w / 2 + SHRUB_MOAT_OFF, d / 2 + SHRUB_MOAT_OFF
        ring = [(x - hx, y - hy), (x + hx, y - hy), (x + hx, y + hy), (x - hx, y + hy)]
        groups["moat"] += [(p, t) for p, t in along(ring, SHRUB_STEP, closed=True)]
    if lake:
        line = shore_line(lake, sum(SHORE_RR) / 2, 2.0)
        groups["shore"] = shore_groups(line, rng)
    for a, b, n in outer_edges(layout["zones"]):
        for (x, y), t in along([a, b], BELT_SHRUB_STEP):
            groups["belt"].append(((x + n[0] * BELT_SHRUB_OFF, y + n[1] * BELT_SHRUB_OFF), t))
    return groups


def shrub_sites(layout, tour, keep, lake, trees):
    rng = random.Random(zlib.crc32(b"flora:shrubs:%d" % layout.get("seed", 0)))
    gate = next(lm["pos"] for lm in layout["landmarks"] if lm.get("kind") == "gate")
    islands = [lm for lm in layout["landmarks"] if lm.get("kind") == "island"]
    sights = sight_lines(tour)
    zones = layout["zones"]
    shrubs, rejected = [], {}
    for g, cands in shrub_centres(layout, lake, rng).items():
        for gi, cand in enumerate(cands):
            if g == "shore":
                (cx, cy), (tx, ty), offs = cand
            else:
                (cx, cy), (tx, ty) = cand
                offs = None
            if g == "belt" and rng.random() < BELT_SHRUB_SKIP:
                continue
            bloom = rng.random() < BLOOM_SHARE
            for k in range(len(offs) if offs else rng.randint(1, 2)):
                if offs:                                     # shore: along the line and outward (ty, -tx)
                    a_, o_ = offs[k]
                    p = (cx + tx * a_ + ty * o_, cy + ty * a_ - tx * o_)
                else:
                    along_ = (k - 0.5) * rng.uniform(1.4, 2.0) + rng.uniform(-1.0, 1.0)
                    p = (cx + tx * along_ + rng.uniform(-0.6, 0.6), cy + ty * along_ + rng.uniform(-0.6, 0.6))
                r = rng.uniform(0.9, 1.8) if not offs else rng.uniform(0.7, 2.0)
                h = r * rng.uniform(1.0, 1.35)
                why = blocked_r(p, r, layout, keep, lake, sights, gate, islands)
                if not why and any(math.dist(p, t["p"]) < r + TRUNK_CLEAR for t in trees):
                    why = "trunk"
                if not why and any(math.dist(p, s["p"]) < 0.6 * (r + s["r"]) for s in shrubs):
                    why = "spacing"
                if why:
                    rejected[why.split(" ")[0]] = rejected.get(why.split(" ")[0], 0) + 1
                    continue
                shrubs.append({"p": p, "r": r, "h": h, "bloom": bloom, "group": g, "grp": (g, gi),
                               "zone": zone_of(p, zones)})
    return shrubs, rejected


def vnoise(x, y, seed, cell=NOISE_CELL):
    """Seeded 2-octave value noise in [0, 1] (hashed lattice, smoothstep blend). Deterministic."""
    def lat(i, j, o):
        return zlib.crc32(b"%d:%d:%d:%d" % (seed, o, i, j)) / 0xFFFFFFFF

    def octave(u, v, o):
        i, j = math.floor(u), math.floor(v)
        fu, fv = terrain.smooth(u - i), terrain.smooth(v - j)
        a = lat(i, j, o) + (lat(i + 1, j, o) - lat(i, j, o)) * fu
        b = lat(i, j + 1, o) + (lat(i + 1, j + 1, o) - lat(i, j + 1, o)) * fu
        return a + (b - a) * fv
    return (2 * octave(x / cell, y / cell, 0) + octave(2.3 * x / cell, 2.3 * y / cell, 1)) / 3


def clump_sites(layout, keep, lake, trees, shrubs):
    """Loop 12: ground-cover tufts in clusters. Cluster centres are seeded candidates kept only where
    the value-noise mask exceeds NOISE_CUT; each cluster scatters 3-9 tufts of varied size around its
    centre (smaller towards the rim). Same clearance rules as loop 11's clumps."""
    gate = next(lm["pos"] for lm in layout["landmarks"] if lm.get("kind") == "gate")
    islands = [lm for lm in layout["landmarks"] if lm.get("kind") == "island"]
    seed = layout.get("seed", 0)
    clumps, n_clusters = [], 0
    for z in layout["zones"]:
        rng = random.Random(zlib.crc32(("flora:tufts:" + z["id"]).encode()))
        x0, y0, x1, y1 = z["rect"]
        for _ in range(int((x1 - x0) * (y1 - y0) * CLUSTER_PER_M2)):
            c = (rng.uniform(x0, x1), rng.uniform(y0, y1))
            n, cr = rng.randint(*CLUSTER_N), rng.uniform(*CLUSTER_R)
            if vnoise(c[0], c[1], seed) < NOISE_CUT:
                continue
            got = 0
            for _ in range(n):
                d = min(1.0, abs(rng.gauss(0.0, 0.5))) * cr
                a = rng.uniform(0.0, 2 * math.pi)
                p = (c[0] + d * math.cos(a), c[1] + d * math.sin(a))
                r = rng.uniform(0.9, 2.6) * (1.0 - 0.45 * d / cr)
                h = rng.uniform(0.35, 0.8)
                if blocked_r(p, r, layout, keep, lake, [], gate, islands, low=True):
                    continue
                if any(math.dist(p, t["p"]) < r + TRUNK_CLEAR for t in trees):
                    continue
                if any(math.dist(p, s["p"]) < r + s["r"] for s in shrubs):
                    continue
                if any(math.dist(p, o["p"]) < TUFT_OVERLAP * (r + o["r"]) for o in clumps[-40:]):
                    continue
                clumps.append({"p": p, "r": r, "h": h, "zone": z["id"], "cluster": n_clusters})
                got += 1
            n_clusters += got > 0
    return clumps


def check_low(shrubs, clumps, layout, keep, lake, tour):
    """Build check (ValueError -> G1): shrubs and clumps keep the radius-aware clearance rules."""
    gate = next(lm["pos"] for lm in layout["landmarks"] if lm.get("kind") == "gate")
    islands = [lm for lm in layout["landmarks"] if lm.get("kind") == "island"]
    sights = sight_lines(tour)
    for kind, items, low in (("shrub", shrubs, False), ("clump", clumps, True)):
        for s in items:
            why = blocked_r(s["p"], s["r"], layout, keep, lake, sights, gate, islands, low=low)
            if why:
                raise ValueError(f"{kind} at ({s['p'][0]:.0f}, {s['p'][1]:.0f}) breaks clearance: {why}")


def distinct_colors(trees):
    """Per-tree foliage colour; redraw (same seeded stream) while it nearly matches a tree within 15 m."""
    done = []
    for t in trees:
        rng = plant_rng("tree", t["p"])
        near = [o["color"] for o in done if math.dist(o["p"], t["p"]) < 15.0]
        for _ in range(8):
            t["color"] = leaf_color(rng, t["shape"])
            if all(math.dist(t["color"], c) >= 0.01 for c in near):
                break
        done.append(t)


def color_stats(trees):
    vals = [sum(t["color"]) / 3 for t in trees]
    same = 0
    for t in trees:
        near = min((o for o in trees if o is not t), key=lambda o: math.dist(o["p"], t["p"]))
        same += math.dist(near["color"], t["color"]) < 0.004
    return {"value_span": round(max(vals) - min(vals), 3), "same_as_nearest": same}


def nn_dists(pts):
    return [min(math.dist(p, q) for j, q in enumerate(pts) if j != i) for i, p in enumerate(pts)]


def grouping_stats(trees, shrubs, clumps, layout, keep, lake):
    """Loop 12 acceptance numbers: clump clustering (Clark-Evans R over the zone area) and tint, shore
    shrub groups and their spread off the shoreline, path-row looseness."""
    def sd(v):
        m = sum(v) / len(v)
        return (sum((x - m) ** 2 for x in v) / len(v)) ** 0.5
    area = sum((z["rect"][2] - z["rect"][0]) * (z["rect"][3] - z["rect"][1]) for z in layout["zones"])
    pts = [c["p"] for c in clumps]
    ce = (sum(nn_dists(pts)) / len(pts)) / (0.5 * math.sqrt(area / len(pts)))
    mean_c = [sum(c["color"][i] for c in clumps) / len(clumps) for i in range(3)]
    out = {"clumps": len(clumps), "clusters": len({c["cluster"] for c in clumps}),
           "clark_evans_R": round(ce, 3), "clump_tint_dist": round(math.dist(mean_c, LAWN), 3)}
    shore = [s for s in shrubs if s["group"] == "shore"]
    grp = {}
    for s in shore:
        grp[s["grp"]] = grp.get(s["grp"], 0) + 1
    if lake and shore:
        r_m = sum(lake["radii"]) / 2
        off = []
        for s in shore:
            rho, th = terrain.lake_polar(s["p"][0], s["p"][1], lake)
            off.append((rho / terrain.shore_scale(th, lake["shore"]) - 1.0) * r_m)
        out.update(shore_shrubs=len(shore), shore_groups_2plus=sum(1 for n in grp.values() if n >= 2),
                   shore_off_sd_m=round(sd(off), 2))
    main_lm = next(lm for lm in layout["landmarks"] if lm.get("kind") == "path")
    kerb = main_lm["width"] / 2 + 0.3
    line = keep["main_line"]
    path = [t["p"] for t in trees if t["group"] == "path"]
    dk = [min(seg_dist(p, a, b) for a, b in zip(line, line[1:])) - kerb for p in path]
    nn = nn_dists(path)
    out.update(path_trees=len(path), path_kerb_sd_m=round(sd(dk), 2),
               path_nn_cv=round(sd(nn) / (sum(nn) / len(nn)), 3))
    return out


def belt_stats(sites, layout):
    """Loop 13 acceptance numbers: belt groups, and the share of outer-edge samples (5 m, away from
    the gate) with no belt trunk within 12 m (open gaps)."""
    belt = [s for s in sites if s["group"] == "belt"]
    gate = next(lm["pos"] for lm in layout["landmarks"] if lm.get("kind") == "gate")
    pts = [p for a, b, _ in outer_edges(layout["zones"]) for p, _ in along([a, b], 5.0) if math.dist(p, gate) > GATE_CLEAR + 10]
    open_ = sum(1 for p in pts if all(math.dist(p, s["p"]) >= 12.0 for s in belt))
    return {"belt_trees": len(belt), "belt_groups": len({s["bgid"] for s in belt}),
            "edge_open_share": round(open_ / max(1, len(pts)), 3)}


def mainland(data, ctx):
    layout, mats, lake = data["layout"], ctx["materials"], ctx.get("lake")
    keep = dict(ctx["path_keepout"], main_line=ctx.get("main_path_line") or [], walk_lines=ctx.get("walk_lines", []))
    sites, rejected = mainland_sites(layout, data["tour"], keep, lake)
    check_sites(sites, layout, keep, lake, data["tour"])
    check_palms(sites, data["tour"])
    ctx["tree_sites"] = sites
    distinct_colors(sites)
    shrubs, shrub_rej = shrub_sites(layout, data["tour"], keep, lake, sites)
    clumps = clump_sites(layout, keep, lake, sites, shrubs)
    for cl in clumps:
        cl["color"] = tuft_color(plant_rng("tuft", cl["p"]))
    check_low(shrubs, clumps, layout, keep, lake, data["tour"])

    def ground(x, y):
        return terrain.ground_z(x, y, lake)

    objs = []
    for zone in ctx["zones"]:
        mine = [s for s in sites if s["zone"] == zone]
        low_s = [s for s in shrubs if s["zone"] == zone]
        low_c = [c for c in clumps if c["zone"] == zone]
        if not (mine or low_s or low_c):
            continue
        bm = bmesh.new()
        col = color_layer(bm)
        for s in mine:
            rng = plant_rng("crown", s["p"])
            TREE_KIT[s["shape"]](bm, col, rng, s["p"][0], s["p"][1], s["z"], s["h"], s["r"], s["color"])
        for s in low_s:
            rng = plant_rng("shrub", s["p"])
            c = leaf_color(rng, "shrub")
            if s["bloom"]:
                c = tuple(0.65 * b + 0.35 * g for b, g in zip(BLOOM, c))
            lathe(bm, col, rng, s["p"][0], s["p"][1], 0.0, s["h"], s["r"], PROFILES["shrub"], c,
                  segments=LOBE_SEG, noise=0.15, ground=ground)
        for cl in low_c:
            rng = plant_rng("clump", cl["p"])
            lathe(bm, col, rng, cl["p"][0], cl["p"][1], 0.0, cl["h"], cl["r"], PROFILES["tuft"],
                  cl["color"], segments=5, noise=0.25, ground=ground, shade_low=0.85)
        objs.append(bmesh_object("flora_trees_" + zone, bm, [mats["bark"], mats["foliage_vc"]], (0.0, 0.0, 0.0), zone))
    by_zone = {z: sum(1 for s in sites if s["zone"] == z) for z in ctx["zones"]}
    by_group = {g: sum(1 for s in sites if s["group"] == g) for g in ("path", "moat", "walk", "belt", "palm", "bamboo")}
    report = {"trees": len(sites), "by_zone": by_zone, "by_group": by_group, "rejected": rejected,
              "shapes": {k: sum(1 for s in sites if s["shape"] == k) for k in TREE_KIT},
              "shrubs": len(shrubs), "shrubs_by_group": {g: sum(1 for s in shrubs if s["group"] == g) for g in ("moat", "shore", "belt")},
              "shrubs_in_bloom": sum(1 for s in shrubs if s["bloom"]), "shrub_rejected": shrub_rej,
              "clumps": len(clumps),
              "low_by_zone": {z: [sum(1 for s in shrubs if s["zone"] == z), sum(1 for c in clumps if c["zone"] == z)] for z in ctx["zones"]}}
    report.update(color_stats(sites))
    report["grouping"] = grouping_stats(sites, shrubs, clumps, layout, keep, lake)
    report["belt"] = belt_stats(sites, layout)
    report["bamboo_parts"] = {"culms": BAMBOO_CULMS, "plumes": 1 + BAMBOO_SIDE}
    palms = [t for t in sites if t["shape"] == "palm"]
    report["palm_min_room"] = round(min((math.dist(a["p"], b["p"]) / (a["r"] + b["r"]) for a in palms for b in sites if b is not a), default=9), 3)
    report["cam_min_gap_m"] = round(min(cam_gap(s, low_cams(data["tour"])) for s in sites), 1)
    report.update(coverage(sites, layout, keep))
    return objs, report


def build(data, ctx):
    objs, report = island_clumps(data["layout"], ctx["materials"], ctx["zones"])
    more, report["mainland"] = mainland(data, ctx)
    ctx["objects"] += objs + more
    ctx["flora"] = report
    print("FLORA_REPORT " + str(report))
    return ctx
