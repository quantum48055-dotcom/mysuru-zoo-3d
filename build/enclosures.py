"""Moated enclosures from data/layout.json "enclosures", dressed per species from data/species.json
"habitat" (loop 17). Open enclosures with moats, not cages. Each enclosure is two objects:
  - <id> (origin at its layout pos): a low visitor-side kerb wall (stone), a water moat ring of
    moat_width (water top 0.15 m above ground, never coplanar with it), stone retaining walls for the
    pad, a night house (housekit.py) at the back (north-east) corner, ponds with an uneven outline;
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

import housekit
from meshkit import bmesh_object, box, cone, ring

KERB_W, KERB_H = 0.5, 1.1
WATER_TOP = 0.15
PAD_TOP = 1.0
SOIL = 0.5                 # floor skirt depth: retaining walls stop at PAD_TOP - SOIL (below the deepest wallow)
CELL = 2.0                 # floor grid spacing, metres
COL_ATTR = "Col"
M_STONE, M_WATER, M_VC = range(3)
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
BARK = (0.25, 0.16, 0.09)           # loop 20: warm mid-brown bark (loop 19's dark tone read navy-grey under the sky)
HAY = (0.34, 0.29, 0.11)
WALLOW_DEPTH = 0.25        # loop 19: depth of the wallow fan at its centre (below PAD_TOP)
WET = (0.045, 0.034, 0.022)        # wet mud at a wallow's heart and a pool's waterline
MOAT = (0.045, 0.080, 0.052)       # moat water: murky green (loop 43; navy before)
POOL_RINGS = ((1.0, (0.150, 0.150, 0.095)), (0.88, (0.085, 0.115, 0.075)), (0.70, (0.045, 0.085, 0.065)),   # loop 43: muddy rim
              (0.45, (0.028, 0.062, 0.055)), (0.0, (0.022, 0.052, 0.050)))
PUDDLE = (0.075, 0.058, 0.036)       # muddy water in a wallow's puddle
PUDDLE_RIM = (0.085, 0.064, 0.042)  # loop 20: puddle rim in the wet mud's brightness, so its edge fades in
SINK = -0.8                # floor-grid height (below PAD_TOP) under a wallow's or pool's middle
TUCK = -0.12               # floor-grid height under the rest of a fan, so the fan always lies on top
WALLOW_RINGS = ((0.0, 1.0), (0.25, 1.0), (0.4, 0.92), (0.55, 0.7), (0.7, 0.45), (0.85, 0.2), (1.0, 0.0),
                (1.15, -0.4), (1.35, -1.0))   # (fraction of radius, dip weight; < 0 = splashed rim fading out)
POOL_BANK = ((-0.8, -0.40), (-0.2, -0.25), (0.3, -0.12), (0.8, -0.045), (1.4, 0.0), (2.2, 0.015))   # (r + dr, z)
WALLOW_TUCK = 1.1          # x wallow radius: grid tucked below the pad top out to here
POOL_TUCK = 1.6            # + pool radius (m): likewise for pools
SKIRT = 2.9                # m: a fan's flat outer skirt reaches this far past its tucked grid
POOL_WATER_Z = -0.10       # pool water surface below PAD_TOP; its edge (r + 0.6) tucks under the bank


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


def pools_world(en, hab):
    px, py = en["pos"]
    return [(px + c[0], py + c[1], c[2]) for c in features(en, hab)["pools"]]


def house_shadow_world(en, hab, lighting):
    """Loop 19: rects (world) swept by the night house's shadow under the placement light preset's sun,
    so fauna can stay out of it (a dark hippo vanished in the house shadow in loop 18)."""
    pre = lighting["presets"][lighting.get("placement", "morning")]
    el, az = math.radians(pre["sun_elevation_deg"]), math.radians(pre["sun_azimuth_deg"])
    dx, dy = -math.sin(az), -math.cos(az)     # horizontal direction the sunlight travels (preview.py sun)
    px, py = en["pos"]
    hx0, hy0, hx1, hy1, h = house_local(en, hab)
    length = (h + ROOF_T) / max(0.05, math.tan(el))
    steps = max(1, int(length / 1.0))
    return [(px + hx0 - ROOF_OVER + dx * length * k / steps, py + hy0 - ROOF_OVER + dy * length * k / steps,
             px + hx1 + ROOF_OVER + dx * length * k / steps, py + hy1 + ROOF_OVER + dy * length * k / steps)
            for k in range(steps + 1)]


def obstacles_world(en, hab):
    """Plan-view keep-outs for fauna, world coords: circles (x, y, r) and the house rect (with roof)."""
    px, py = en["pos"]
    f = features(en, hab)
    circles = [(px + c[0], py + c[1], c[2]) for k in ("pools", "wallows", "feeders", "rocks") for c in f[k]]
    # loop 19: climbing frames keep a wider berth (decks overhang the posts; a gorilla read as clipping a post)
    circles += [(px + c[0], py + c[1], c[2] * 1.15 + 1.0) for c in f["frames"]]
    circles += [(px + lg[0], py + lg[1], lg[2]) for lg in f["logs"]]
    hx0, hy0, hx1, hy1, _ = house_local(en, hab)
    house = (px + hx0 - ROOF_OVER, py + hy0 - ROOF_OVER, px + hx1 + ROOF_OVER, py + hy1 + ROOF_OVER)
    return circles, house


# --- enclosure shell (stone, water, plaster, roof) -------------------------------------------------

def night_house(bm, col, en, hab):
    """Loop 43: dressed animal house (housekit): barred windows, a door to the pad, tiled hip roof."""
    hx0, hy0, hx1, hy1, h = house_local(en, hab)
    tall = h > 5.0                          # giraffes: a doorway they fit through
    housekit.house(bm, col, (hx0, hy0, hx1, hy1), PAD_TOP - 0.05, h, ROOF_OVER, M_VC, doors="s", seed=en["id"], bars=True,
                   door=(min(3.0, (hx1 - hx0) * 0.3), h * 0.78) if tall else (1.7, 2.3))


def disc(bm, col, cx, cy, z, radius, rings, segments, mat_index, wobble=None):
    """Flat water disc in concentric rings: rings = ((fraction of radius, colour), ...) from the rim
    inwards, then the centre colour. wobble(theta) -> radius factor for an irregular rim."""
    rows = []
    for f, c in rings[:-1]:
        row = []
        for k in range(segments):
            th = 2 * math.pi * k / segments
            rr = radius * f * (wobble(th) if wobble else 1.0)
            v = bm.verts.new((cx + rr * math.cos(th), cy + rr * math.sin(th), z))
            v[col] = (*c, 1.0)
            row.append(v)
        rows.append(row)
    mid = bm.verts.new((cx, cy, z))
    mid[col] = (*rings[-1][1], 1.0)
    faces = []
    for a, b in zip(rows, rows[1:]):
        faces += [bm.faces.new((a[k], a[(k + 1) % segments], b[(k + 1) % segments], b[k])) for k in range(segments)]
    faces += [bm.faces.new((rows[-1][k], rows[-1][(k + 1) % segments], mid)) for k in range(segments)]
    for fc in faces:
        fc.material_index = mat_index
    return faces


def pool_water(bm, col, cx, cy, r):
    """Pool water (loop 19): a disc with the lake's shallow-rim-to-deep-centre ramp, below the pad, its
    rim tucked under the muddy bank that floor() lays around it (no stone kerb)."""
    disc(bm, col, cx, cy, PAD_TOP + POOL_WATER_Z, r + 0.6, POOL_RINGS, 36, M_WATER, pool_outline(cx, cy))


def pool_outline(cx, cy):
    """Loop 43: seeded pond outline, a factor of 0.72 to 1 on the radius (so keep-out circles still hold)."""
    ph = (cx * 2.3 + cy * 1.1) % 6.283
    return lambda th: 0.865 + 0.075 * math.sin(2 * th + ph) + 0.04 * math.sin(3 * th + 1.7 * ph) + 0.02 * math.sin(7 * th + 2.9 * ph)


def wobble_of(cx, cy, amp=1.0):
    """Seeded irregular rim for a wallow (radius factor by angle), shared by its fan and its puddle."""
    ph = (cx * 1.7 + cy * 0.9) % 6.283
    return lambda th: 1.0 + amp * (0.08 * math.sin(3 * th + ph) + 0.05 * math.sin(5 * th + 2.1 * ph))


def enclosure(en, hab, mats):
    w, d = en["size"]
    moat = en.get("moat_width", 6)
    hx, hy = w / 2, d / 2
    bm = bmesh.new()
    col = bm.verts.layers.float_color.new(COL_ATTR)   # loop 19: water takes the vertex-coloured material
    ring(bm, -hx, -hy, hx, hy, KERB_W, -0.5, KERB_H, M_STONE)
    ix, iy = hx - KERB_W, hy - KERB_W
    ring(bm, -ix, -iy, ix, iy, moat, -0.5, WATER_TOP, M_WATER)
    pad = pad_local(en)
    box(bm, pad[0], pad[1], -0.5, pad[2], pad[3], PAD_TOP - SOIL, M_STONE)
    for v in bm.verts:   # stone: white (no tint); moat: murky green
        is_water = any(f.material_index == M_WATER for f in v.link_faces)
        v[col] = (*(MOAT if is_water else (1.0, 1.0, 1.0)), 1.0)
    night_house(bm, col, en, hab)
    f = features(en, hab)
    for p in f["pools"]:
        pool_water(bm, col, *p)
    for wx, wy, wr in f["wallows"]:   # a small muddy puddle in each wallow's heart (glossy, wet look)
        disc(bm, col, wx, wy, PAD_TOP - 0.17, wr * 0.8, ((1.0, PUDDLE_RIM), (0.55, mix(PUDDLE_RIM, PUDDLE, 0.7)), (0.0, PUDDLE)), 20, M_WATER,
             wobble_of(wx, wy))
    names = ("stone", "water_vc", "terrain")
    return bmesh_object(en["id"], bm, [mats[n] for n in names], en["pos"], en["zone"], en["id"])


# --- floor and dressing (one vertex-coloured mesh) --------------------------------------------------

def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def mottle(x, y, phase):
    """Smooth 0..1 field from three seeded waves (deterministic, no noise library)."""
    v = (math.sin(x * 0.21 + phase[0]) * math.cos(y * 0.18 + phase[1])
         + 0.7 * math.sin((x + y) * 0.43 + phase[2]) + 0.45 * math.sin((x - y) * 0.87 + phase[3]))
    return max(0.0, min(1.0, 0.5 + v / 3.2))


def track_dist(x, y, a, b):
    """Distance to segment ab bent a little sideways, so a trail does not run dead straight."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = max(1e-6, math.hypot(dx, dy))
    t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (n * n)))
    bow = min(3.0, n * 0.09) * math.sin(math.pi * t * 2.0)
    return math.hypot(x - a[0] - dx * t + dy / n * bow, y - a[1] - dy * t - dx / n * bow)


def tone_fn(en, hab, rng):
    """Floor colour at (x, y): mottled species tone, worn at the house door. Draws the phases from rng."""
    hx0, hy0, hx1, hy1, _ = house_local(en, hab)
    door = ((hx0 + hx1) / 2, hy0 - 1.0)
    base, alt = FLOORS[hab.get("floor", "dry")]
    phase = [rng.uniform(0.0, 6.283) for _ in range(4)]
    spots = features(en, hab)
    ends = [(c[0], c[1]) for k in ("pools", "wallows", "feeders", "frames") for c in spots[k]]
    x0, y0, x1, y1 = pad_local(en)
    ends = ends or [(x0 + (x1 - x0) * 0.35, y0 + (y1 - y0) * 0.4)]
    trail = [door] + ends + ([(x0 + 4.0, y0 + 5.0)] if len(ends) < 3 else [])    # loop 45: where the animals walk

    def tone(x, y, jit=0.0):
        c = mix(base, alt, max(0.0, min(1.0, mottle(x, y, phase) + jit)))
        dd = math.hypot(x - door[0], y - door[1])
        if dd < 7.0:   # worn track at the house door
            c = mix(c, WORN, 0.55 * (1.0 - dd / 7.0))
        td = min(track_dist(x, y, a, b) for a, b in zip(trail, trail[1:])) + 0.7 * mottle(x, y, phase)
        if td < 2.6:
            c = mix(c, WORN, 0.62 * min(1.0, (2.6 - td) / 1.6))
        return c
    return tone


def fan_keepouts(f):
    """(cx, cy, sunk radius, tucked radius) for each wallow and pool fan. The grid sinks inside the first
    radius and tucks just below the pad top out to the second; each fan's flat skirt reaches SKIRT past it."""
    out = [(wx, wy, wr * 0.8, wr * WALLOW_TUCK) for wx, wy, wr in f["wallows"]]
    out += [(px, py, pr + 0.6, pr + POOL_TUCK) for px, py, pr in f["pools"]]
    return out


def skirt_radius(cx, cy, tuck, reach, limit):
    """Outer radius of a fan's flat skirt: SKIRT past the tucked grid (one cell diagonal, so every grid
    face that dips is covered), at least reach, and inside the pad (limit = pad rect)."""
    x0, y0, x1, y1 = limit
    return min(max(reach, tuck + SKIRT), cx - x0 - 0.3, x1 - cx - 0.3, cy - y0 - 0.3, y1 - cy - 0.3)


def fan(bm, col, cx, cy, rings, segments, wobble):
    """Radial fan mesh on the floor: rings = ((radius, z, colour, wobble weight), ...) from the centre
    outwards (first ring radius 0 -> a centre vertex). Smooth radial colour, no grid cells."""
    rows = []
    for r, z, c, w in rings:
        if r == 0.0:
            v = bm.verts.new((cx, cy, z))
            v[col] = (*(c(cx, cy) if callable(c) else c), 1.0)
            rows.append([v])
            continue
        row = []
        for k in range(segments):
            th = 2 * math.pi * k / segments
            rr = r * (1.0 + (wobble(th) - 1.0) * w)
            x, y = cx + rr * math.cos(th), cy + rr * math.sin(th)
            v = bm.verts.new((x, y, z))
            v[col] = (*(c(x, y) if callable(c) else c), 1.0)
            row.append(v)
        rows.append(row)
    faces = []
    for a, b in zip(rows, rows[1:]):
        if len(a) == 1:
            faces += [bm.faces.new((a[0], b[k], b[(k + 1) % segments])) for k in range(segments)]
        else:
            faces += [bm.faces.new((a[k], b[k], b[(k + 1) % segments], a[(k + 1) % segments])) for k in range(segments)]
    for fc in faces:   # smooth: a soft hollow, and the exporter shares each vertex (flat would split them per face)
        fc.smooth = True


def wallow_fan(bm, col, tone, wx, wy, wr, limit):
    """Loop 19 wallow: a smooth radial dip (no grid cells), wet dark heart, mud ring, splashed rim fading
    into the floor tone and a flat skirt in the floor's own tone; the rim wobbles a little so it reads as
    trodden mud, not a stamped disc."""
    rings = []
    for f, s in WALLOW_RINGS:
        if s >= 0.0:
            if s > 0.7:
                c = mix(WALLOW, WET, (s - 0.7) / 0.3)
            else:
                c = (lambda k: lambda x, y: mix(mix(tone(x, y), WALLOW, 0.35), WALLOW, k))(min(1.0, s / 0.7 + 0.35))
            z = PAD_TOP + 0.015 - WALLOW_DEPTH * (s * s * (3 - 2 * s))
        else:
            c = (lambda k: lambda x, y: mix(mix(tone(x, y), WALLOW, 0.35), tone(x, y), k))(-s)
            z = PAD_TOP + 0.015 + (0.13 if f == 1.15 else 0.0)            # loop 45: churned-up rim
        w = 1.0 if f <= 1.0 else max(0.0, 1.0 - (f - 1.0) / 0.35)
        rings.append((wr * f, z, c, w))
    rings.append((skirt_radius(wx, wy, wr * WALLOW_TUCK, wr * WALLOW_RINGS[-1][0] + 0.5, limit),
                  PAD_TOP + 0.006, tone, 0.0))
    fan(bm, col, wx, wy, rings, 36, wobble_of(wx, wy))
    rng = random.Random(zlib.crc32(b"hoof:%d:%d" % (round(wx * 10), round(wy * 10))))
    for _ in range(46):                                               # hoof prints and clods round the rim
        th, d = rng.uniform(0, 6.283), wr * rng.uniform(1.02, 1.75)
        x, y = wx + d * math.cos(th), wy + d * math.sin(th)
        a, q = rng.uniform(0, 6.283), rng.uniform(0.14, 0.30)
        if not (limit[0] + 0.5 < x < limit[2] - 0.5 and limit[1] + 0.5 < y < limit[3] - 0.5):
            continue
        clod = d < wr * 1.35
        c = tuple(v * rng.uniform(0.7, 1.1) for v in (WALLOW if clod or d < wr * 1.5 else mix(WALLOW, WORN, 0.5)))
        z = PAD_TOP + (0.17 if d < wr * 1.3 else 0.03)
        rim = [bm.verts.new((x + q * (1.3 if k % 2 else 0.9) * math.cos(a + k * 1.047), y + q * 0.8 * math.sin(a + k * 1.047), z - (0.14 if clod else 0.0))) for k in range(6)]
        mid = bm.verts.new((x, y, z + (0.10 if clod else 0.0)))
        for v in rim + [mid]:
            v[col] = (*c, 1.0)
        for k in range(6):
            bm.faces.new((rim[k], rim[(k + 1) % 6], mid))


def pool_bank(bm, col, tone, px, py, pr, limit):
    """Loop 19 pool edge: a muddy bank sloping from the floor tone down under the waterline (no kerb),
    then a flat skirt in the floor's own tone."""
    rings = []
    n = len(POOL_BANK)
    for i, (dr, z) in enumerate(POOL_BANK):
        t = i / (n - 1)   # 0 at the inner edge, 1 at the outer rim
        if t < 0.5:
            c = mix(WET, WALLOW, t * 2.0)
        else:
            c = (lambda k: lambda x, y: mix(WALLOW, tone(x, y), k))((t - 0.5) * 2.0)
        rings.append((pr + dr, PAD_TOP + z, c, 1.0))
    rings.append((skirt_radius(px, py, pr + POOL_TUCK, pr + POOL_BANK[-1][0] + 0.5, limit), PAD_TOP + 0.006, tone, 0.0))
    fan(bm, col, px, py, rings, 36, pool_outline(px, py))


def floor_grid(bm, col, en, hab, f, rng):
    x0, y0, x1, y1 = pad_local(en)
    floor_tone = tone_fn(en, hab, rng)
    fans = fan_keepouts(f)
    base = FLOORS[hab.get("floor", "dry")][0]
    nx, ny = max(2, round((x1 - x0) / CELL)), max(2, round((y1 - y0) / CELL))
    grid = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
            jit = rng.uniform(-0.12, 0.12)
            z = PAD_TOP
            for cx, cy, inner, outer in fans:   # wallow and pool fans lie on top of the grid (loop 19)
                d = math.hypot(x - cx, y - cy)
                if d < inner:
                    z = min(z, PAD_TOP + SINK)
                elif d < outer:
                    z = min(z, PAD_TOP + TUCK)
                if d < outer + SKIRT + 1.0:
                    jit = 0.0   # fan rims match the grid tone exactly
            c = floor_tone(x, y, jit)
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
    for wx, wy, wr in f["wallows"]:
        wallow_fan(bm, col, floor_tone, wx, wy, wr, (x0, y0, x1, y1))
    for px, py, pr in f["pools"]:
        pool_bank(bm, col, floor_tone, px, py, pr, (x0, y0, x1, y1))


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


def pond_edge(bm, col, cx, cy, r, rng, lite):
    """Loop 43: loose stones along part of the waterline and a few reed clumps in the shallows."""
    out = pool_outline(cx, cy)
    start = rng.uniform(0, 6.283)
    for k in range(int(r * (1.2 if lite else 2.2))):
        th = start + rng.gauss(0.0, 1.0) * 0.8 + (math.pi if k % 3 == 0 else 0.0)
        d = r * out(th) + rng.uniform(0.1, 1.2)
        size = rng.uniform(0.16, 0.42)
        vs = part_verts(cone(bm, cx + d * math.cos(th), cy + d * math.sin(th), PAD_TOP - 0.25, PAD_TOP + size * 0.5, size, size * 0.5, segments=5, mat_index=0))
        shade = rng.uniform(1.0, 1.5)
        paint(vs, col, tuple(k_ * shade for k_ in ROCK))
    for _ in range(2 if lite else 5):
        a = start + rng.uniform(1.6, 4.6)
        d = r * out(a) - rng.uniform(-0.2, 0.5)
        gx, gy = cx + d * math.cos(a), cy + d * math.sin(a)
        for _ in range(6 if lite else 16):
            x, y, t = gx + rng.gauss(0, 0.35), gy + rng.gauss(0, 0.35), rng.uniform(0, 6.283)
            h, w, lean = rng.uniform(0.7, 1.5), 0.035, rng.uniform(0.05, 0.3)
            tone = rng.uniform(0.8, 1.25)
            vs = [bm.verts.new(p) for p in ((x - w * math.cos(t), y - w * math.sin(t), PAD_TOP - 0.3), (x + w * math.cos(t), y + w * math.sin(t), PAD_TOP - 0.3),
                                            (x + lean * math.sin(t), y - lean * math.cos(t), PAD_TOP + h))]
            for v, c in zip(vs, (0.6, 0.6, 1.25)):
                v[col] = (0.10 * tone * c, 0.17 * tone * c, 0.045 * tone * c, 1.0)
            bm.faces.new(vs)
            bm.faces.new([bm.verts.new(v.co) for v in reversed(vs)])
            for v in bm.verts[:][-3:]:
                v[col] = (0.09 * tone, 0.15 * tone, 0.04 * tone, 1.0)


def earth_bank(bm, col, en, tone, rng, step=2.2):
    """Loop 47: the pad ends in an uneven earth bank down to the moat instead of a cut edge, stained dark at the waterline."""
    x0, y0, x1, y1 = pad_local(en)
    pts = []
    for (ax, ay), (bx, by), (nx, ny) in (((x0, y0), (x1, y0), (0, -1)), ((x1, y0), (x1, y1), (1, 0)), ((x1, y1), (x0, y1), (0, 1)), ((x0, y1), (x0, y0), (-1, 0))):
        n = max(3, round(math.dist((ax, ay), (bx, by)) / step))
        for k in range(n):
            t = k / n
            c = 0.5 if k == 0 else 1.0                                 # corners lean out diagonally
            pts.append((ax + (bx - ax) * t, ay + (by - ay) * t, nx * c + (prev_n[0] * 0.5 if k == 0 and pts else 0), ny * c + (prev_n[1] * 0.5 if k == 0 and pts else 0)))
        prev_n = (nx, ny)
    rows = []
    for x, y, nx, ny in pts:
        a, b = rng.uniform(0.35, 0.85), rng.uniform(1.1, 2.2)
        base, d = tone(x, y), rng.uniform(0.85, 1.1)
        rows.append([((x - nx * 0.25, y - ny * 0.25, PAD_TOP + 0.02), base), ((x + nx * a, y + ny * a, PAD_TOP - rng.uniform(0.18, 0.34)), tuple(v * d for v in mix(base, WORN, 0.6))),
                     ((x + nx * b, y + ny * b, WATER_TOP + 0.06), tuple(v * 1.1 for v in WALLOW)), ((x + nx * (b + 0.35), y + ny * (b + 0.35), WATER_TOP - 0.25), WET)])
    for p, q in zip(rows, rows[1:] + rows[:1]):
        for i in range(3):
            vs = []
            for pt, c in (p[i], p[i + 1], q[i + 1], q[i]):
                v = bm.verts.new(pt)
                v[col] = (*c, 1.0)
                vs.append(v)
            bm.faces.new(vs)


def moat_plants(bm, col, en, rng):
    """Loop 47: rafts of duckweed and lily pads on the still moat."""
    w, d = en["size"]
    x0, y0, x1, y1 = pad_local(en)
    for _ in range(int((w + d) / 9)):
        side = rng.randrange(4)
        gap = en.get("moat_width", 6)
        off = rng.uniform(2.6, gap - 0.9)
        cx, cy = ((rng.uniform(-w / 2 + 2, w / 2 - 2), y0 - off) if side == 0 else (x1 + off, rng.uniform(-d / 2 + 2, d / 2 - 2)) if side == 1
                  else (rng.uniform(-w / 2 + 2, w / 2 - 2), y1 + off) if side == 2 else (x0 - off, rng.uniform(-d / 2 + 2, d / 2 - 2)))
        for lift in range(rng.randint(3, 7)):
            px, py, r = cx + rng.gauss(0, 1.1 if side in (0, 2) else 0.35), cy + rng.gauss(0, 0.35 if side in (0, 2) else 1.1), rng.uniform(0.22, 0.62)
            t, a0 = rng.uniform(0.75, 1.3), rng.uniform(0, 6.283)
            vs = [bm.verts.new((px + r * rng.uniform(0.75, 1.1) * math.cos(a0 + k * 0.898), py + r * rng.uniform(0.75, 1.1) * math.sin(a0 + k * 0.898), WATER_TOP + 0.03 + 0.006 * lift)) for k in range(7)]
            for v in vs:
                v[col] = (0.105 * t, 0.185 * t, 0.045 * t, 1.0)
            bm.faces.new(vs)


def log(bm, col, cx, cy, hl, r, a):
    vs = part_verts(cone(bm, 0.0, 0.0, -hl, hl, r, r * 0.85, segments=8, mat_index=0))
    m = Matrix.Translation((cx, cy, PAD_TOP + r * 0.8)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
    bmesh.ops.transform(bm, matrix=m, verts=list(vs))
    paint(vs, col, BARK)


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
    """Raised hay feeder at giraffe browse height (loop 19): a slatted timber hay rack, 4.0-4.9 m above
    the pad, on four posts, with hay heaped above the slats and a small pitched cap."""
    a, b = r * 0.75, r * 0.5            # half-extents of the rack (x, y)
    z0, z1 = PAD_TOP + 4.0, PAD_TOP + 4.9
    wood = set()
    for sx in (-1, 1):
        for sy in (-1, 1):
            wood |= part_verts(box(bm, cx + sx * a - 0.09, cy + sy * b - 0.09, PAD_TOP - 0.1,
                                   cx + sx * a + 0.09, cy + sy * b + 0.09, z1 + 0.35))
    wood |= part_verts(box(bm, cx - a, cy - b, z0 - 0.12, cx + a, cy + b, z0))          # rack floor
    for k in range(4):                                                                  # long-side slats
        x = cx - a + 2 * a * (k + 0.5) / 4
        for sy in (-1, 1):
            wood |= part_verts(box(bm, x - 0.05, cy + sy * b - 0.04, z0, x + 0.05, cy + sy * b + 0.04, z1))
    for k in range(2):                                                                  # short-side slats
        y = cy - b + 2 * b * (k + 0.5) / 2
        for sx in (-1, 1):
            wood |= part_verts(box(bm, cx + sx * a - 0.04, y - 0.05, z0, cx + sx * a + 0.04, y + 0.05, z1))
    for sy in (-1, 1):                                                                  # top rails
        wood |= part_verts(box(bm, cx - a - 0.05, cy + sy * b - 0.06, z1, cx + a + 0.05, cy + sy * b + 0.06, z1 + 0.1))
    paint(wood, col, TIMBER)
    hay = part_verts(cone(bm, cx, cy, z0, z1 + 0.25, a * 0.95, a * 0.55, segments=8))
    for v in hay:
        v.co.y = cy + (v.co.y - cy) * (b / a)
    paint(hay, col, HAY)
    cap = part_verts(box(bm, cx - a - 0.25, cy - b - 0.25, z1 + 0.35, cx + a + 0.25, cy + b + 0.25, z1 + 0.45))
    paint(cap, col, ROCK)


def floor(en, hab, mats, ctx_lite=False):
    rng = random.Random(zlib.crc32(("floor:%s" % en["id"]).encode()))
    f = features(en, hab)
    bm = bmesh.new()
    col = bm.verts.layers.float_color.new(COL_ATTR)
    floor_grid(bm, col, en, hab, f, rng)
    earth_bank(bm, col, en, tone_fn(en, hab, random.Random(zlib.crc32(("floor:%s" % en["id"]).encode()))), random.Random(zlib.crc32(("bank:%s" % en["id"]).encode())), 5.5 if ctx_lite else 2.2)
    if not ctx_lite:
        moat_plants(bm, col, en, random.Random(zlib.crc32(("moat:%s" % en["id"]).encode())))
    for b in f["rocks"]:
        boulder(bm, col, *b, rng)
    for p in f["pools"]:
        pond_edge(bm, col, *p, random.Random(zlib.crc32(("pond:%s" % en["id"]).encode())), ctx_lite)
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
            ctx["objects"].append(floor(en, hab, ctx["materials"], ctx["lite"]))
            f = features(en, hab)
            report[en["id"]] = {"floor": hab.get("floor", "dry"), "house_h": house_local(en, hab)[4],
                                **{k: len(v) for k, v in f.items() if v}}
    ctx["habitats"] = report
    print("HABITAT_REPORT " + str(report))
    return ctx
