"""Landmark blocks from data/layout.json "landmarks", one builder per kind: the generic entrance
gateway (no logo, no branding), the founder's bust, and the P1 blockouts (bandstand, kiosk,
building, amphitheatre, aviary frame, watch tower, lake islands). Each landmark is one object named
by its layout id, origin at its layout pos. Paths and backdrops are built elsewhere / later."""
import math
import random
import zlib

import bmesh

import housekit
from materials import TERRAIN_ATTR
from meshkit import bmesh_object, box, cone, sector


def arch(bm, x, sx, yc, half, z0, spring, top, depth, mat_index):
    """Flat pointed arch standing proud of the plane x by depth towards sx (+1 east, -1 west)."""
    pts = [(yc - half, z0), (yc + half, z0)]
    for k in range(7):                                                # right curve up to the tip, then mirrored down
        a = k / 6
        pts.append((yc + half * (1 - a ** 1.7), spring + (top - spring) * math.sin(a * math.pi / 2) ** 1.15))
    pts += [(2 * yc - y, z) for y, z in reversed(pts[2:-1])]
    front = [bm.verts.new((x + sx * depth, y, z)) for y, z in pts]
    back = [bm.verts.new((x, y, z)) for y, z in pts]
    faces = [bm.faces.new(front)]
    faces += [bm.faces.new((back[i], back[(i + 1) % len(pts)], front[(i + 1) % len(pts)], front[i])) for i in range(len(pts))]
    for f in faces:
        f.material_index = mat_index


def pier_face(bm, x, sx, ya, yb, h):
    """Dressing of one pier front: framed ochre panel with a pointed blind arch, all inside the old outline."""
    r = 0.22
    lo, hi = sorted((x - sx * r, x))
    z0, z1 = 1.3, h - 1.35
    for y0, y1, za, zb in ((ya, ya + 0.75, 1.1, h - 0.6), (yb - 0.75, yb, 1.1, h - 0.6),
                           (ya + 0.75, yb - 0.75, 1.1, z0 + 0.25), (ya + 0.75, yb - 0.75, z1, h - 0.6)):
        box(bm, lo, y0, za, hi, y1, zb, 0)
    face = x - sx * r
    yc, half = (ya + yb) / 2, (yb - ya) / 2 - 1.15
    lo, hi = sorted((face - 0.02 * sx, face + 0.02 * sx))
    box(bm, lo, ya + 0.75, z0 + 0.25, hi, yb - 0.75, z1, 3)           # panel ground
    arch(bm, face + 0.02 * sx, sx, yc, half, z0 + 0.45, z1 - 1.75, z1 - 0.25, 0.10, 2)
    arch(bm, face + 0.12 * sx, sx, yc, half - 0.28, z0 + 0.45, z1 - 1.85, z1 - 0.62, 0.015, 1)
    lo, hi = sorted((face, face + 0.17 * sx))
    box(bm, lo, yc - half - 0.1, z0 + 0.25, hi, yc + half + 0.1, z0 + 0.45, 2)   # sill


def gate(lm, mats):
    """Gateway on the west edge: span (24 m) runs north-south, depth (8 m) east-west, height 9 m.
    Two piers with caps, a lintel over a 14 m opening, and short boundary-wall stubs either side.
    Loop 38: plinth, framed panels, cornice steps, dentils and a carved frieze on the same outline."""
    span, depth = lm["size"]
    h = lm["height"]
    hs, hd = span / 2, depth / 2
    pier = 5.0
    inner = hs - pier                     # half-width of the opening
    stone, base, trim = 0, 1, 2
    bm = bmesh.new()
    for ya, yb in ((inner, hs), (-hs, -inner)):                                   # north, south piers
        box(bm, -hd + 0.3, ya + 0.02, 0.0, hd - 0.3, yb - 0.02, h - 0.6, stone)
        for ye in (ya, yb):                                                       # full-width ends keep the old outline
            box(bm, -hd + 0.2, ye - (0.3 if ye == yb else 0.0), 0.0, hd - 0.2, ye + (0.3 if ye == ya else 0.0), h - 0.6, stone)
        for x, sx in ((-hd, -1), (hd, 1)):
            pier_face(bm, x, sx, ya, yb, h)
        box(bm, -hd - 0.16, ya - 0.16, 0.0, hd + 0.16, yb + 0.16, 1.0, base)      # plinth
        box(bm, -hd - 0.08, ya - 0.08, 1.0, hd + 0.08, yb + 0.08, 1.14, trim)
        box(bm, -hd - 0.10, ya - 0.10, h - 1.0, hd + 0.10, yb + 0.10, h - 0.82, trim)   # cornice steps
        box(bm, -hd - 0.24, ya - 0.20, h - 0.82, hd + 0.24, yb + 0.20, h - 0.6, stone)
        box(bm, -hd - 0.4, ya - 0.3, h - 0.6, hd + 0.4, yb + 0.3, h, trim)        # pier caps
    for ya, yb, y_end in ((hs - 0.5, hs + 16.0, hs), (-hs - 16.0, -hs + 0.5, -hs - 16.0)):   # boundary-wall stubs
        box(bm, -0.35, ya, 0.0, 0.35, yb, 2.2, stone)
        box(bm, -0.42, ya, 0.0, 0.42, yb, 0.45, base)
        box(bm, -0.45, ya, 2.2, 0.45, yb, 2.4, trim)
        for k in range(1, 5):                                                     # pilasters every 4 m
            y = y_end + 4.0 * k - (0.3 if y_end > 0 else 3.7)
            box(bm, -0.5, y - 0.3, 0.0, 0.5, y + 0.3, 2.2, stone)
    lx, w = hd - 0.5, inner + 0.2
    box(bm, -lx, -w, h - 2.8, lx, w, h - 0.75, stone)                             # lintel
    for sx in (-1, 1):
        def strip(d, y0, z0, y1, z1, m, sx=sx):
            lo, hi = sorted((sx * (lx - 0.02), sx * (lx + d)))
            box(bm, lo, y0, z0, hi, y1, z1, m)
        strip(0.16, -w, h - 0.95, w, h - 0.75, trim)
        strip(0.10, -w, h - 2.8, w, h - 2.55, trim)
        strip(0.03, -w, h - 2.55, w, h - 1.32, 3)                                 # frieze ground
        n = 28
        for k in range(n):                                                        # dentils
            y = -inner + 2 * inner * (k + 0.5) / n
            strip(0.13, y - 0.13, h - 1.17, y + 0.13, h - 0.95, trim)
        strip(0.08, -w, h - 1.32, w, h - 1.17, trim)
        for k in range(9):                                                        # blind arcade in the frieze
            y = -inner + 2 * inner * (k + 0.5) / 9
            arch(bm, sx * (lx + 0.03), sx, y, 0.56, h - 2.55, h - 1.95, h - 1.42, 0.07, trim)
            arch(bm, sx * (lx + 0.10), sx, y, 0.38, h - 2.55, h - 2.0, h - 1.60, 0.012, base)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bmesh_object(lm["id"], bm, [mats[k] for k in ("stone", "stone_base", "stone_trim", "stone_panel")], lm["pos"], lm["zone"], lm["id"])


def monument(lm, mats):
    """Stepped stone plinth with a stylized bronze bust facing west (toward the gate)."""
    w = lm["size"][0]
    h = lm["height"]
    bm = bmesh.new()
    box(bm, -w / 2, -w / 2, 0.0, w / 2, w / 2, 0.35)
    box(bm, -w / 2 + 0.5, -w / 2 + 0.5, 0.35, w / 2 - 0.5, w / 2 - 0.5, h - 1.25)
    box(bm, -w / 2 + 0.3, -w / 2 + 0.3, h - 1.25, w / 2 - 0.3, w / 2 - 0.3, h - 1.1)
    top = h - 1.1
    # Low-poly faceted bust built from frustums (stylized; P2/P3 may refine it).
    cone(bm, 0.0, 0.0, top, top + 0.42, 0.42, 0.30, segments=8, mat_index=1)          # chest + shoulders
    cone(bm, 0.0, 0.0, top + 0.42, top + 0.6, 0.30, 0.11, segments=8, mat_index=1)    # shoulder slope
    cone(bm, 0.0, 0.0, top + 0.58, top + 0.74, 0.11, 0.10, segments=8, mat_index=1)   # neck
    cone(bm, 0.0, 0.0, top + 0.72, top + 0.92, 0.16, 0.20, segments=8, mat_index=1)   # jaw to temples
    cone(bm, 0.0, 0.0, top + 0.92, top + 1.1, 0.20, 0.08, segments=8, mat_index=1)    # crown
    return bmesh_object(lm["id"], bm, [mats["stone"], mats["bronze"]], lm["pos"], lm["zone"], lm["id"])


def pavilion(lm, mats):
    """Octagonal bandstand: stepped plinth, eight columns, low conical roof."""
    r = lm["size"][0] / 2
    h = lm["height"]
    bm = bmesh.new()
    cone(bm, 0.0, 0.0, 0.0, 0.5, r, r, segments=8)
    cone(bm, 0.0, 0.0, 0.5, 0.9, r - 0.8, r - 0.8, segments=8)
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        cone(bm, (r - 1.4) * math.cos(a), (r - 1.4) * math.sin(a), 0.9, h - 2.2, 0.28, 0.24, segments=8, mat_index=1)
    cone(bm, 0.0, 0.0, h - 2.2, h - 1.9, r - 0.4, r - 0.4, segments=8, mat_index=2)    # eave ring
    cone(bm, 0.0, 0.0, h - 1.9, h, r - 0.4, 0.4, segments=8, mat_index=2)              # roof
    return bmesh_object(lm["id"], bm, [mats["stone"], mats["plaster"], mats["roof"]], lm["pos"], lm["zone"], lm["id"])


def hall(lm, mats, over):
    """Plastered visitor building on a stone step, with windows, doors and a tiled hip roof (housekit, loop 43)."""
    w, d = lm["size"]
    bm = bmesh.new()
    col = bm.verts.layers.float_color.new(TERRAIN_ATTR)
    box(bm, -w / 2, -d / 2, 0.0, w / 2, d / 2, 0.3)
    for v in bm.verts:
        v[col] = (1.0, 1.0, 1.0, 1.0)
    pitch = 0.42
    half = min(w, d) / 2 - 1.0 + over
    walls = max(2.6, lm["height"] - 0.44 - pitch * half)               # the ridge keeps the layout height where it can
    housekit.house(bm, col, (-w / 2 + 1.0, -d / 2 + 1.0, w / 2 - 1.0, d / 2 - 1.0), 0.3, walls, over, 1, doors="snew", seed=lm["id"], pitch=pitch)
    return bmesh_object(lm["id"], bm, [mats["stone"], mats["terrain"]], lm["pos"], lm["zone"], lm["id"])


def kiosk(lm, mats):
    return hall(lm, mats, 0.9)


def building(lm, mats):
    return hall(lm, mats, 1.0)


def amphitheatre(lm, mats):
    """Semicircular stone tiers on the south side of a round stage, seats facing north."""
    r = lm["size"][0] / 2
    tiers = 5
    step = lm["height"] / tiers
    r_in = r * 0.38
    bm = bmesh.new()
    for k in range(tiers):
        r0 = r_in + (r - r_in) * k / tiers
        sector(bm, r0, r, math.pi, 2 * math.pi, 0.0, step * (k + 1), segments=16)
    cone(bm, 0.0, 0.0, 0.0, 0.6, r_in - 1.5, r_in - 1.5, segments=16, mat_index=1)       # stage
    return bmesh_object(lm["id"], bm, [mats["stone"], mats["earth"]], lm["pos"], lm["zone"], lm["id"])


def aviary(lm, mats):
    """Walk-through aviary frame: steel posts every ~10 m, perimeter beams at mid and top height,
    and roof ribs across the short span; a semi-transparent net shell (4 walls + roof, loop 21) just inside
    the frame, and a ring footing so the ground shows inside."""
    w, d = lm["size"]
    h = lm["height"]
    hx, hy = w / 2, d / 2
    nx, ny = round(w / 10), round(d / 10)
    bm = bmesh.new()
    posts = [(-hx + w * i / nx, y) for i in range(nx + 1) for y in (-hy, hy)]
    posts += [(x, -hy + d * j / ny) for j in range(1, ny) for x in (-hx, hx)]
    for x, y in posts:
        cone(bm, x, y, 0.0, h, 0.22, 0.18, segments=6)
    t = 0.3
    for z in (h / 2, h - t):
        box(bm, -hx, -hy - t / 2, z, hx, -hy + t / 2, z + t)
        box(bm, -hx, hy - t / 2, z, hx, hy + t / 2, z + t)
        box(bm, -hx - t / 2, -hy, z, -hx + t / 2, hy, z + t)
        box(bm, hx - t / 2, -hy, z, hx + t / 2, hy, z + t)
    for i in range(1, nx):
        x = -hx + w * i / nx
        box(bm, x - t / 2, -hy, h - t, x + t / 2, hy, h)
    k = 1.2                                                                              # ring footing kerb
    box(bm, -hx - 0.5, -hy - 0.5, 0.0, hx + 0.5, -hy + k, 0.25, mat_index=1)
    box(bm, -hx - 0.5, hy - k, 0.0, hx + 0.5, hy + 0.5, 0.25, mat_index=1)
    box(bm, -hx - 0.5, -hy + k, 0.0, -hx + k, hy - k, 0.25, mat_index=1)
    box(bm, hx - k, -hy + k, 0.0, hx + 0.5, hy - k, 0.25, mat_index=1)
    e, z0, z1 = 0.12, 0.25, h - 0.05                                                     # net shell, inset
    corners = [(-hx + e, -hy + e), (hx - e, -hy + e), (hx - e, hy - e), (-hx + e, hy - e)]
    low = [bm.verts.new((x, y, z0)) for x, y in corners]
    top = [bm.verts.new((x, y, z1)) for x, y in corners]
    for i in range(4):
        f = bm.faces.new((low[i], low[(i + 1) % 4], top[(i + 1) % 4], top[i]))
        f.material_index = 2
    bm.faces.new(top).material_index = 2
    return bmesh_object(lm["id"], bm, [mats["steel"], mats["stone"], mats["netting"]], lm["pos"], lm["zone"], lm["id"])


def tower(lm, mats):
    """Bird watch tower: four legs, a platform with a parapet, and a tiled roof."""
    w = lm["size"][0]
    h = lm["height"]
    hw = w / 2
    deck = h - 3.5
    bm = bmesh.new()
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(bm, sx * hw - 0.25 - sx * 0.25, sy * hw - 0.25 - sy * 0.25, 0.0,
                sx * hw + 0.25 - sx * 0.25, sy * hw + 0.25 - sy * 0.25, h - 0.5)
    box(bm, -hw, -hw, deck, hw, hw, deck + 0.3)
    for x0, y0, x1, y1 in ((-hw, hw - 0.15, hw, hw), (-hw, -hw, hw, -hw + 0.15),
                           (-hw, -hw + 0.15, -hw + 0.15, hw - 0.15), (hw - 0.15, -hw + 0.15, hw, hw - 0.15)):
        box(bm, x0, y0, deck + 0.3, x1, y1, deck + 1.3)
    cone(bm, 0.0, 0.0, h - 0.5, h, hw * 1.45, hw * 1.45, segments=4, mat_index=1)
    cone(bm, 0.0, 0.0, h, h + 1.5, hw * 1.45, 0.2, segments=4, mat_index=1)
    return bmesh_object(lm["id"], bm, [mats["stone"], mats["roof"]], lm["pos"], lm["zone"], lm["id"])


ISLAND_BASE = ((1.35, -3.6), (1.15, -1.3), (1.0, -0.35))   # (radius factor, z) underwater skirt to waterline
ISLAND_TOP_F = (0.92, 0.82, 0.7, 0.56, 0.42, 0.28, 0.14)    # above-water rings, dome profile island_profile()
ISLAND_SEGMENTS = 32
ISLAND_BEACH_Z = 0.15   # faces reaching below this get the sand material (beach ring at the waterline)


def island_crest(lm):
    """Crest height above the shore datum: layout "crest" or 0.12 x radius, clamped 2.5..5 m."""
    return lm.get("crest", max(2.5, min(5.0, 0.12 * lm["radius"])))


def island_profile(f, crest):
    """Mound height at radius factor f: underwater skirt below f = 1, a dome (1 - f^2) above it."""
    if f >= 1.0:
        base = ISLAND_BASE
        for (f1, z1), (f0, z0) in zip(base, base[1:]):
            if f0 <= f <= f1:
                return z0 + (z1 - z0) * (f - f0) / (f1 - f0)
        return base[0][1]
    return -0.35 + (crest + 0.35) * (1.0 - f * f)


def island_terms(lm):
    """Seeded outline harmonics (k, amplitude, phase) from the island id; deterministic."""
    rng = random.Random(zlib.crc32(lm["id"].encode()))
    return [(k, rng.uniform(0.04, 0.10) / k ** 0.5, rng.uniform(0.0, 2 * math.pi)) for k in (2, 3, 5)]


def island_radius_at(lm, a, terms=None):
    terms = terms if terms is not None else island_terms(lm)
    return lm["radius"] * (1.0 + sum(amp * math.cos(k * a + ph) for k, amp, ph in terms))


def island_surface_z(lm, x, y, terms=None):
    """Exact mound height at world (x, y), harmonics included (piecewise linear between rings and
    segments is within a few cm of this for the ring spacing used)."""
    dx, dy = x - lm["pos"][0], y - lm["pos"][1]
    a = math.atan2(dy, dx) % (2 * math.pi)
    return island_profile(math.hypot(dx, dy) / island_radius_at(lm, a, terms), island_crest(lm))


def island(lm, mats):
    """Lake island: a grass-topped dome on a polar grid, rising from below the basin floor (-3.6 m)
    through the waterline (radius factor 1.0 at z -0.35) to a crest of island_crest() metres.
    The outline is irregular (seeded harmonics from the id, deterministic); faces reaching below
    ISLAND_BEACH_Z get the sand material (beach ring), the rest the meadow material."""
    crest = island_crest(lm)
    terms = island_terms(lm)
    bm = bmesh.new()
    rows = []
    for f in [b[0] for b in ISLAND_BASE] + list(ISLAND_TOP_F):
        z = island_profile(f, crest)
        row = []
        for j in range(ISLAND_SEGMENTS):
            a = 2 * math.pi * j / ISLAND_SEGMENTS
            rr = island_radius_at(lm, a, terms) * f
            row.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
        rows.append(row)
    crest_v = bm.verts.new((0.0, 0.0, island_profile(0.0, crest)))
    for lo, hi in zip(rows, rows[1:]):
        for j in range(ISLAND_SEGMENTS):
            k = (j + 1) % ISLAND_SEGMENTS
            bm.faces.new((lo[j], lo[k], hi[k], hi[j]))
    for j in range(ISLAND_SEGMENTS):
        bm.faces.new((rows[-1][j], rows[-1][(j + 1) % ISLAND_SEGMENTS], crest_v))
    for face in bm.faces:
        face.material_index = 1 if min(v.co.z for v in face.verts) < ISLAND_BEACH_Z else 0
    return bmesh_object(lm["id"], bm, [mats["meadow"], mats["sand"]], lm["pos"], lm["zone"], lm["id"], smooth=True)


BUILDERS = {"gate": gate, "monument": monument, "pavilion": pavilion, "kiosk": kiosk, "building": building,
            "amphitheatre": amphitheatre, "aviary": aviary, "tower": tower, "island": island}


def build(data, ctx):
    for lm in data["layout"]["landmarks"]:
        fn = BUILDERS.get(lm.get("kind"))
        if fn and lm.get("zone") in ctx["zones"]:
            ctx["objects"].append(fn(lm, ctx["materials"]))
    return ctx
