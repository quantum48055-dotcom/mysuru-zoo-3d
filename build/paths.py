"""Path network (P1): the main visitor loop and the entrance plaza.

- lm_main_path: one paved ribbon swept along the layout points (closed loop), corners rounded with
  fillet arcs (FILLET_R), 5 m paving at +0.06 m between stone kerbs at +0.14 m, bottom 5 cm below
  the ground so no gap shows. The loop is clipped where it enters the plaza, and its two ends tuck
  under the plaza slab.
- plaza_entrance: a paved forecourt from 24 m outside the gateway to past the founder's bust
  (top +0.16 m), with corner planters and two benches flanking the bust; loop 24 adds, in the same
  object and materials (no new draw call): a paved approach walk as wide as the gateway running
  west from the forecourt, dark red inlay bands (a centre band on the gate axis, cross bands
  every 6 m) and light stone edge strips as thin raised strips, stone bollards along the approach and the forecourt's outer
  edge, and two sign boards with a small map (no text or logo) before the gate piers.
- spurs (loop 8): for every enclosure, a viewing apron on the edge nearest the main loop, touching
  the enclosure's outer kerb, and a 3 m paved spur from inside the main ribbon's kerb to the apron
  (no spur when the apron already sits next to the ribbon). One object per zone (paths_spurs_zNN).
- open paths (kind "walk", e.g. lm_lakeside_walk): a ribbon along layout points, started inside the
  main ribbon ("from": "lm_main_path"), checked to stay on dry ground across its full width.
- bridges (kind "bridge", e.g. lm_butterfly_bridge): a timber deck on stone piers from a dry shore
  point to an island, ramping up to DECK_MID above the ground mid-span, with timber posts and rails;
  over water a pair of stone columns under a stone cap beam every PIER_STEP (loop 22: two
  materials, timber and stone, so the bridge is two draw calls).
Spurs, walks and their ends sit lower (paving +0.03 m) than the ribbon and aprons they tuck under,
so overlapping tops are never coplanar.

The build fails (ValueError -> G1) if a ribbon, spur, walk or bridge would cross a footprint, a walk
dips into the lake, or a bridge does not run from dry shore onto its island.
Functions only; deterministic (pure-Python geometry, fixed triangulation in meshkit).
"""
import math

import bmesh

import terrain
from landmarks import island_surface_z
from mathutils import Matrix

from meshkit import bmesh_object, box, box_top, cone, tag_faces

FILLET_R = 12.0
ARC_STEP = math.radians(10.0)
KERB_W = 0.3
Z_BOTTOM, Z_PAVE, Z_KERB, Z_PLAZA = -0.05, 0.06, 0.14, 0.16
PLAZA_WEST_PAD, PLAZA_EAST, PLAZA_HALF_D = 24.0, 24.0, 18.0  # metres around the gate/bust axis (loop 24: west 8 -> 24)
APPROACH_LEN = 92.0                                          # loop 24: paved approach west of the forecourt
BAND_W, BAND_STEP, Z_BAND = 0.8, 6.0, 0.175                   # dark red inlay strips (earth), top 1.5 cm above the paving
EDGE_STRIP = 0.4                                             # light stone edge strip along the approach
BOLLARD_STEP, BOLLARD_INSET, BOLLARD_H = 6.0, 0.6, 0.9
SLAB, JOINT_W, Z_JOINT = 1.5, 0.05, 0.168                     # loop 25: light stone slab joints, flat quads 8 mm above the paving
TUCK = 3.0                                                   # ribbon ends this far inside the plaza
SPUR_HW, Z_SPUR_PAVE, Z_SPUR_KERB = 1.5, 0.03, 0.07           # spurs and walks tuck under ribbon/apron
APRON_W, APRON_D, Z_APRON = 12.0, 3.0, 0.08                   # viewing apron at each enclosure kerb
WALK_FILLET_R = 8.0
DECK_T, DECK_END, DECK_MID, DECK_RAMP = 0.45, 0.15, 1.6, 15.0 # bridge deck thickness and top heights
DECK_STEP, PIER_STEP, PIER_Z = 3.0, 12.0, -3.8
RAIL_H, RAIL_W, POST_W = 1.0, 0.14, 0.16                     # loop 22: timber rails and posts
PIER_R0, PIER_R1, CAP_H = 0.45, 0.36, 0.3                    # stone pier columns and the cap beam under the deck


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def norm(v):
    n = math.hypot(v[0], v[1])
    return (v[0] / n, v[1] / n) if n else (0.0, 0.0)


def corner(p0, p1, p2, r):
    """Points replacing corner p1 with an arc of radius r (tangent length clamped to 40 % of the
    shorter neighbouring segment); [p1] when the polyline is straight there."""
    d0, d1 = norm(sub(p1, p0)), norm(sub(p2, p1))
    turn = math.atan2(d0[0] * d1[1] - d0[1] * d1[0], d0[0] * d1[0] + d0[1] * d1[1])
    if abs(turn) < 1e-3:
        return [p1]
    l0, l1 = math.dist(p0, p1), math.dist(p1, p2)
    t = min(r * math.tan(abs(turn) / 2), 0.4 * min(l0, l1))
    rr = t / math.tan(abs(turn) / 2)
    a = (p1[0] - d0[0] * t, p1[1] - d0[1] * t)
    side = 1.0 if turn > 0 else -1.0                          # left turn: centre on the left
    c = (a[0] - d0[1] * rr * side, a[1] + d0[0] * rr * side)
    ang0 = math.atan2(a[1] - c[1], a[0] - c[0])
    steps = max(1, math.ceil(abs(turn) / ARC_STEP))
    return [(c[0] + rr * math.cos(ang0 + turn * k / steps), c[1] + rr * math.sin(ang0 + turn * k / steps))
            for k in range(steps + 1)]


def fillet_closed(pts, r):
    """Closed polyline -> polyline with each corner replaced by an arc of radius r."""
    out = []
    for i in range(len(pts)):
        out += corner(pts[i - 1], pts[i], pts[(i + 1) % len(pts)], r)
    return out


def fillet_open(pts, r):
    """Open polyline -> same ends, inner corners replaced by arcs of radius r."""
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        out += corner(pts[i - 1], pts[i], pts[i + 1], r)
    return out + [pts[-1]]


def inside(p, rect):
    return rect[0] < p[0] < rect[2] and rect[1] < p[1] < rect[3]


def clip_out_of(pts, rect):
    """Closed loop -> the longest open run of points outside rect, plus one point inside at each
    end, so the run's ends sit under whatever covers rect."""
    n = len(pts)
    ins = [inside(p, rect) for p in pts]
    if not any(ins):
        return pts + [pts[0]]
    start = ins.index(True)
    order = [(start + k) % n for k in range(n)]
    best, cur = [], []
    for idx in order + [start]:
        if ins[idx]:
            if cur:
                run = [cur_prev] + cur + [idx]
                if len(run) > len(best):
                    best = run
            cur, cur_prev = [], idx
        else:
            cur.append(idx)
    return [pts[i] for i in best]


def seg_rect_dist(p, q, rect, steps=64):
    """Distance from segment pq to an axis-aligned rect (0 if they touch), sampled."""
    best = float("inf")
    for i in range(steps + 1):
        t = i / steps
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        dx = max(rect[0] - x, 0.0, x - rect[2])
        dy = max(rect[1] - y, 0.0, y - rect[3])
        best = min(best, math.hypot(dx, dy))
    return best


def footprints(layout):
    out = []
    for it in layout["landmarks"] + layout.get("enclosures", []):
        if it.get("kind") in ("path", "backdrop") or "pos" not in it:
            continue
        x, y = it["pos"]
        if "size" in it:
            w, d = it["size"]
            out.append((it["id"], (x - w / 2, y - d / 2, x + w / 2, y + d / 2)))
        else:
            rx, ry = it.get("radii") or [it.get("radius", 0)] * 2
            out.append((it["id"], (x - rx, y - ry, x + rx, y + ry)))
    return out


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def check_clearance(line, layout, half, covered):
    """Every footprint not under the plaza (gate, bust) must stay clear of the whole ribbon."""
    hits = []
    for fid, rect in footprints(layout):
        if overlaps(rect, covered):
            continue
        d = min(seg_rect_dist(p, q, rect) for p, q in zip(line, line[1:]))
        if d < half:
            hits.append(f"{fid} ({d:.1f} m)")
    if hits:
        raise ValueError("main path crosses or touches: " + ", ".join(hits))


def offsets(line):
    """Per-point left normal scaled by the miter factor (clamped to 2)."""
    out = []
    n = len(line)
    for i in range(n):
        d_in = norm(sub(line[i], line[i - 1])) if i > 0 else None
        d_out = norm(sub(line[i + 1], line[i])) if i < n - 1 else None
        d = norm(((d_in or d_out)[0] + (d_out or d_in)[0], (d_in or d_out)[1] + (d_out or d_in)[1]))
        nrm = (-d[1], d[0])
        seg = d_out or d_in
        cosv = nrm[0] * -seg[1] + nrm[1] * seg[0]
        s = 1.0 / max(0.5, cosv)
        out.append((nrm[0] * s, nrm[1] * s))
    return out


def sweep(bm, line, profile, mats_of_edge, cap_index, zs=None):
    """Sweep a closed 2D profile [(lateral, z), ...] along an open polyline; end caps closed.
    zs (optional) lifts each row by its own height (bridge decks and rails)."""
    offs = offsets(line)
    zs = zs or [0.0] * len(line)
    rows = []
    for (x, y), (nx, ny), dz in zip(line, offs, zs):
        rows.append([bm.verts.new((x + nx * u, y + ny * u, z + dz)) for u, z in profile])
    m = len(profile)
    for a, b in zip(rows, rows[1:]):
        for k in range(m):
            j = (k + 1) % m
            f = bm.faces.new((a[k], b[k], b[j], a[j]))
            f.material_index = mats_of_edge[k]
    for row, flip in ((rows[0], False), (rows[-1], True)):
        f = bm.faces.new(tuple(reversed(row)) if flip else tuple(row))
        f.material_index = cap_index
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def plaza_rect(layout):
    lm = {l["id"]: l for l in layout["landmarks"]}
    gate, bust = lm["lm_entrance_gate"], lm["lm_founder_bust"]
    gx, gy = gate["pos"]
    depth = gate["size"][1]
    x0 = gx - depth / 2 - PLAZA_WEST_PAD
    x1 = bust["pos"][0] + PLAZA_EAST
    return (x0, gy - PLAZA_HALF_D, x1, gy + PLAZA_HALF_D), gate, bust


def approach_rect(rect, gate):
    """Loop 24: paved approach walk west of the forecourt, as wide as the gateway's span."""
    hs = gate["size"][0] / 2
    gy = gate["pos"][1]
    return (rect[0] - APPROACH_LEN, gy - hs, rect[0], gy + hs)


def bollard(bm, x, y, z0, mat_index):
    cone(bm, x, y, z0 - 0.02, z0 + BOLLARD_H - 0.1, 0.17, 0.14, segments=8, mat_index=mat_index)
    cone(bm, x, y, z0 + BOLLARD_H - 0.1, z0 + BOLLARD_H, 0.14, 0.05, segments=8, mat_index=mat_index)


def inlay_and_bollards(bm, rect, app, gate, bx, by):
    """Loop 24: dark red inlay bands (earth material), stone edge strips and bollards on the approach and the forecourt's west part (local to the bust).
    Cross bands are laid first; the centre band is cut into pieces between them, so no strips overlap."""
    gy = gate["pos"][1] - by
    gate_x0 = gate["pos"][0] - gate["size"][1] / 2 - bx                   # outer face of the gate
    ax0, ay0, ax1, ay1 = app[0] - bx, app[1] - by, app[2] - bx, app[3] - by
    py0, py1 = rect[1] - by, rect[3] - by
    hb = BAND_W / 2
    xs = []
    x = ax0 + BAND_STEP / 2
    while x < gate_x0 - 1.5:
        ya, yb = (ay0, ay1) if x < ax1 else (py0 + 1.0, py1 - 1.0)
        box(bm, x - hb, ya + EDGE_STRIP, Z_PLAZA - 0.02, x + hb, yb - EDGE_STRIP, Z_BAND, 2)
        xs.append(x)
        x += BAND_STEP
    edges = [ax0 + 0.4] + xs + [gate_x0 - 0.6]
    for xa, xb in zip(edges, edges[1:]):
        lo = xa + hb if xa in xs else xa
        hi = xb - hb if xb in xs else xb
        if hi - lo > 0.05:
            box(bm, lo, gy - hb, Z_PLAZA - 0.02, hi, gy + hb, Z_BAND, 2)
    for ya, yb in ((ay0, ay0 + EDGE_STRIP), (ay1 - EDGE_STRIP, ay1)):      # stone edge strips on the approach
        box(bm, ax0, ya, Z_PLAZA - 0.02, ax1, yb, Z_BAND, 1)
    count = 0
    x = ax0 + BOLLARD_STEP
    while x < ax1 - 1.0:
        for yy in (ay0 + BOLLARD_INSET, ay1 - BOLLARD_INSET):
            bollard(bm, x, yy, Z_PLAZA, 1)
            count += 1
        x += BOLLARD_STEP
    xe = ax1 + 1.8                                                         # clear of the first cross band
    for yy in (py0 + 1.5, (py0 + ay0) / 2, ay0 - 0.2, ay1 + 0.2, (py1 + ay1) / 2, py1 - 1.5):
        bollard(bm, xe, yy, Z_PLAZA, 1)
        count += 1
    return count


def joint_quad(bm, x0, y0, x1, y1, z, mat_index):
    """One upward-facing quad (no sides): a flush slab joint line."""
    vs = [bm.verts.new(c) for c in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]
    bm.faces.new(vs).material_index = mat_index


def slab_joints(bm, rect, app, gate, bx, by):
    """Loop 25: light stone joints on a 1.5 m slab grid over the approach and the forecourt's west part.
    Long quads run under the raised inlay bands and edge strips (their tops sit 7 mm higher), so nothing is cut.
    Returns the number of joint quads."""
    gate_x0 = gate["pos"][0] - gate["size"][1] / 2 - bx
    gy = gate["pos"][1] - by
    ax0, ay0, ax1, ay1 = app[0] - bx, app[1] - by, app[2] - bx, app[3] - by
    py0, py1 = rect[1] - by + 1.0, rect[3] - by - 1.0
    hj, count = JOINT_W / 2, 0
    k = 1
    while gy + k * SLAB < py1 - 0.5:                       # long joints, symmetric about the gate axis
        for yy in (gy + k * SLAB, gy - k * SLAB):
            if ay0 + EDGE_STRIP < yy < ay1 - EDGE_STRIP:
                joint_quad(bm, ax0, yy - hj, ax1, yy + hj, Z_JOINT, 1)
                count += 1
            joint_quad(bm, ax1, yy - hj, gate_x0 - 0.6, yy + hj, Z_JOINT, 1)
            count += 1
        k += 1
    x = ax0 + BAND_STEP / 2 - BAND_STEP
    while x < gate_x0 - 1.5:                                 # cross joints between the inlay bands
        for off in (SLAB, 2 * SLAB, 3 * SLAB):
            xx = x + off
            if ax0 < xx < gate_x0 - 1.5:
                ya, yb = (ay0 + EDGE_STRIP, ay1 - EDGE_STRIP) if xx < ax1 else (py0, py1)
                joint_quad(bm, xx - hj, ya, xx + hj, yb, Z_JOINT, 1)
                count += 1
        x += BAND_STEP
    return count


def map_board(bm, layout, x, yc, z0, w, h):
    """Loop 38: a small north-up map of the layout in raised tiles on a board facing west (east is to the right)."""
    x0, y0, x1, y1 = -360.0, -270.0, 960.0, 540.0
    s = min(w / (x1 - x0), h / (y1 - y0))
    cu, cv = (x0 + x1) / 2, (y0 + y1) / 2

    def tile(ax, ay, bx2, by2, rise, m):
        box(bm, x - rise, yc - (bx2 - cu) * s, z0 + h / 2 + (ay - cv) * s, x + 0.01, yc - (ax - cu) * s, z0 + h / 2 + (by2 - cv) * s, m)
    tile(x0, y0, x1, y1, 0.012, 4)                                        # lawn
    for lm in layout["landmarks"]:
        if lm.get("kind") == "lake":
            (lx, ly), (rx, ry) = lm["pos"], lm["radii"]
            ring = [(lx + rx * math.cos(a), ly - ry * math.sin(a)) for a in (2 * math.pi * k / 24 for k in range(24))]
            pts = [(x - 0.022, yc - (px - cu) * s, z0 + h / 2 + (py - cv) * s) for px, py in ring]
            bm.faces.new([bm.verts.new(p) for p in pts]).material_index = 5
        elif lm["id"] == "lm_main_path":
            loop = lm["points"] + lm["points"][:1]
            for (ax, ay), (bx2, by2) in zip(loop, loop[1:]):              # path legs as thin strips
                n = max(1, int(math.hypot(bx2 - ax, by2 - ay) / 14))
                for k in range(n):
                    px, py = ax + (bx2 - ax) * (k + 0.5) / n, ay + (by2 - ay) * (k + 0.5) / n
                    tile(px - 8, py - 8, px + 8, py + 8, 0.018, 3)
    for en in layout["enclosures"]:
        (px, py), (sx, sy) = en["pos"], en["size"]
        tile(px - sx / 2, py - sy / 2, px + sx / 2, py + sy / 2, 0.026, 6)


def sign_plinths(bm, layout, gate, bx, by):
    """Loop 24: two sign boards (no text or logo) on stone bases before the gate piers; loop 38: each shows a map."""
    gx, gy = gate["pos"][0] - bx, gate["pos"][1] - by
    hs = gate["size"][0] / 2
    x = gx - gate["size"][1] / 2 - 6.0
    for sy in (-1, 1):
        yc = gy + sy * (hs - 2.5)
        box(bm, x - 0.45, yc - 1.25, Z_PLAZA - 0.02, x + 0.45, yc + 1.25, Z_PLAZA + 0.5, 1)
        for py in (yc - 1.05, yc + 0.9):
            box(bm, x - 0.08, py, Z_PLAZA + 0.5, x + 0.08, py + 0.15, Z_PLAZA + 1.9, 1)
        box(bm, x - 0.06, yc - 0.98, Z_PLAZA + 0.62, x + 0.06, yc + 0.98, Z_PLAZA + 1.86, 3)
        map_board(bm, layout, x - 0.06, yc, Z_PLAZA + 0.7, 1.8, 1.08)


def main_path(lm, layout, mats, plaza):
    hw = lm["width"] / 2
    loop = fillet_closed([tuple(p) for p in lm["points"]], FILLET_R)
    tuck = (plaza[0] + TUCK, plaza[1] + TUCK, plaza[2] - TUCK, plaza[3] - TUCK)
    line = clip_out_of(loop, tuck)
    check_clearance(line, layout, hw + KERB_W, plaza)
    o = hw + KERB_W
    profile = [(-o, Z_BOTTOM), (o, Z_BOTTOM), (o, Z_KERB), (hw, Z_KERB),
               (hw, Z_PAVE), (-hw, Z_PAVE), (-hw, Z_KERB), (-o, Z_KERB)]
    edge_mat = [1, 1, 1, 1, 0, 1, 1, 1]                      # edge 4 (hw..-hw at Z_PAVE) is paving
    bm = bmesh.new()
    sweep(bm, line, profile, edge_mat, 1)
    obj = bmesh_object(lm["id"], bm, [mats["paving"], mats["stone"]], (0.0, 0.0, 0.0), lm["zone"], lm["id"])
    return obj, line


def plaza(layout, mats, rect, gate, bust, app):
    """Paved forecourt; origin at the bust's ground point so the props sit in bust coordinates."""
    bx, by = bust["pos"]
    x0, y0, x1, y1 = rect[0] - bx, rect[1] - by, rect[2] - bx, rect[3] - by
    bm = bmesh.new()
    box_top(bm, x0, y0, Z_BOTTOM, x1, y1, Z_PLAZA, 1, 0)                 # stone edge, paved top
    box_top(bm, app[0] - bx, app[1] - by, Z_BOTTOM, x0, app[3] - by, Z_PLAZA, 1, 0)   # loop 24: approach walk
    inlay_and_bollards(bm, rect, app, gate, bx, by)
    slab_joints(bm, rect, app, gate, bx, by)
    sign_plinths(bm, layout, gate, bx, by)
    inset = 2.5
    gate_x1 = gate["pos"][0] + gate["size"][1] / 2 - bx                   # inner face of the gate
    for px in (gate_x1 + inset, x1 - inset - 2.4):
        for py in (y0 + inset, y1 - inset - 2.4):
            box_top(bm, px, py, Z_PLAZA - 0.02, px + 2.4, py + 2.4, Z_PLAZA + 0.6, 1, 2)   # planters
    for sy in (-1, 1):                                                    # benches facing the bust
        yb = sy * 6.0
        box(bm, -1.5, yb - 0.3, Z_PLAZA - 0.02, 1.5, yb + 0.3, Z_PLAZA + 0.45, 3)
    return bmesh_object("plaza_entrance", bm, [mats["paving"], mats["stone"], mats["earth"], mats["plaster"],
                                                mats["ground"], mats["sign_water"], mats["stone_panel"]],
                        (bx, by, 0.0), bust["zone"])


def ribbon_profile(hw, z_pave, z_kerb):
    o = hw + KERB_W
    return [(-o, Z_BOTTOM), (o, Z_BOTTOM), (o, z_kerb), (hw, z_kerb), (hw, z_pave), (-hw, z_pave), (-hw, z_kerb), (-o, z_kerb)]


EDGE_MATS = [1, 1, 1, 1, 0, 1, 1, 1]                         # edge 4 of ribbon_profile is the paving


def rect_dist(p, rect):
    dx = max(rect[0] - p[0], 0.0, p[0] - rect[2])
    dy = max(rect[1] - p[1], 0.0, p[1] - rect[3])
    return math.hypot(dx, dy)


def nearest_on_line(line, target_fn, steps=32):
    """Point of an open polyline minimising target_fn(point) (sampled), with its segment index."""
    best = None
    for i, (p, q) in enumerate(zip(line, line[1:])):
        for k in range(steps + 1):
            t = k / steps
            x = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
            d = target_fn(x)
            if best is None or d < best[0] - 1e-9:
                best = (d, x, i)
    return best


def join_start(main_line, toward, inset):
    """Start of a branch: the main-line point nearest `toward`, moved `inset` towards it."""
    _, p, _ = nearest_on_line(main_line, lambda x: math.dist(x, toward))
    u = norm(sub(toward, p))
    return (p[0] + u[0] * inset, p[1] + u[1] * inset)


def check_branch(line, half, layout, label, skip=()):
    """A branch must clear every footprint except the lake (dry check instead) and `skip` ids."""
    hits = []
    for fid, rect in footprints(layout):
        if fid in skip or fid.endswith("karanji_lake"):
            continue
        d = min(seg_rect_dist(p, q, rect) for p, q in zip(line, line[1:]))
        if d < half:
            hits.append(f"{fid} ({d:.1f} m)")
    if hits:
        raise ValueError(f"{label} crosses or touches: " + ", ".join(hits))


def check_dry(line, half, lake, label, step=2.0):
    """Every sample across the full width (every `step` m) must stand on dry ground (z 0)."""
    if not lake:
        return
    offs = offsets(line)
    for (p, q), (n0, n1) in zip(zip(line, line[1:]), zip(offs, offs[1:])):
        n = max(1, math.ceil(math.dist(p, q) / step))
        for k in range(n + 1):
            t = k / n
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            nx, ny = norm((n0[0] + (n1[0] - n0[0]) * t, n0[1] + (n1[1] - n0[1]) * t))
            for u in (-half, 0.0, half):
                if terrain.ground_z(x + nx * u, y + ny * u, lake) < 0.0:
                    raise ValueError(f"{label} dips into the lake near ({x:.0f}, {y:.0f})")


def edge_frame(rect, p):
    """Enclosure edge facing p: (outward normal, edge start, edge end) in world xy."""
    x0, y0, x1, y1 = rect
    dx = max(x0 - p[0], 0.0, p[0] - x1)
    dy = max(y0 - p[1], 0.0, p[1] - y1)
    if dx >= dy:
        x = x1 if p[0] > x1 else x0
        return ((1.0 if x == x1 else -1.0, 0.0), (x, y0), (x, y1))
    y = y1 if p[1] > y1 else y0
    return ((0.0, 1.0 if y == y1 else -1.0), (x0, y), (x1, y))


def spur_and_apron(bm, en, rect, main_line, layout, keep=None):
    """Viewing apron on the enclosure edge nearest the main loop, plus a spur when needed.
    Returns the spur length (0 if the apron sits next to the ribbon). Appends the apron rect and the
    spur segment to keep (flora keep-outs) when given."""
    ribbon = layout_main_half(layout) + KERB_W
    d, p, _ = nearest_on_line(main_line, lambda x: rect_dist(x, rect))
    n, e0, e1 = edge_frame(rect, p)
    along = (e1[0] - e0[0], e1[1] - e0[1])
    length = math.hypot(*along)
    a = norm(along)
    w = min(APRON_W, length - 2.0)
    s = (p[0] - e0[0]) * a[0] + (p[1] - e0[1]) * a[1]
    s = min(max(s, 1.0 + w / 2), length - 1.0 - w / 2)
    c = (e0[0] + a[0] * s, e0[1] + a[1] * s)                  # apron centre on the kerb face
    if keep is not None:
        keep.setdefault("aprons", {})[en["id"]] = {"at": c, "out": n}
    depth = APRON_D if d - ribbon >= APRON_D + 1.0 else max(1.0, d - ribbon - 0.2)
    corners = [(c[0] - a[0] * w / 2 - n[0] * 0.1, c[1] - a[1] * w / 2 - n[1] * 0.1),
               (c[0] + a[0] * w / 2 + n[0] * depth, c[1] + a[1] * w / 2 + n[1] * depth)]
    xs, ys = sorted(v[0] for v in corners), sorted(v[1] for v in corners)
    box_top(bm, xs[0], ys[0], Z_BOTTOM, xs[1], ys[1], Z_APRON, 1, 0)
    if keep is not None:
        keep["rects"].append((xs[0], ys[0], xs[1], ys[1]))
    if depth < APRON_D:
        return 0.0
    front = (c[0] + n[0] * (depth - 0.5), c[1] + n[1] * (depth - 0.5))
    start = join_start(main_line, front, ribbon - 0.15)
    line = [start, front]
    check_branch(line, SPUR_HW + KERB_W, layout, "spur to " + en["id"], skip=(en["id"],))
    sweep(bm, line, ribbon_profile(SPUR_HW, Z_SPUR_PAVE, Z_SPUR_KERB), EDGE_MATS, 1)
    if keep is not None:
        keep["segments"].append((start, front, SPUR_HW + KERB_W))
    return math.dist(start, front)


def layout_main_half(layout):
    return next(lm["width"] for lm in layout["landmarks"] if lm.get("kind") == "path") / 2


def spurs(layout, mats, main_line, zones, keep=None):
    """One object per zone holding its enclosures' aprons and spurs."""
    rects = dict(footprints(layout))
    objs, report = [], {}
    for zone in zones:
        ens = [en for en in layout.get("enclosures", []) if en.get("zone") == zone]
        if not ens:
            continue
        bm = bmesh.new()
        for en in ens:
            report[en["id"]] = round(spur_and_apron(bm, en, rects[en["id"]], main_line, layout, keep), 1)
        objs.append(bmesh_object("paths_spurs_" + zone, bm, [mats["paving"], mats["stone"]], (0.0, 0.0, 0.0), zone))
    return objs, report


def walk(lm, layout, mats, main_line, lake):
    pts = [tuple(p) for p in lm["points"]]
    if lm.get("from") and main_line:
        pts = [join_start(main_line, pts[0], layout_main_half(layout) + KERB_W - 0.15)] + pts
    line = fillet_open(pts, WALK_FILLET_R)
    hw = lm["width"] / 2
    check_branch(line, hw + KERB_W, layout, lm["id"])
    check_dry(line, hw + KERB_W, lake, lm["id"])
    bm = bmesh.new()
    sweep(bm, line, ribbon_profile(hw, Z_SPUR_PAVE, Z_SPUR_KERB), EDGE_MATS, 1)
    obj = bmesh_object(lm["id"], bm, [mats["paving"], mats["stone"]], (0.0, 0.0, 0.0), lm["zone"], lm["id"])
    return obj, line


def check_deck_clear(line, zs, isl, label, tail=1.0):
    """Deck bottom must stay above the island mound (exact surface) except over its last `tail` metres."""
    end = line[-1]
    for (x, y), z in zip(line, zs):
        if math.dist((x, y), end) > tail and z - DECK_T < island_surface_z(isl, x, y) - 0.01:
            raise ValueError(f"{label} deck cuts the {isl['id']} mound near ({x:.0f}, {y:.0f})")


def deck_z(s, total, z_a, z_b):
    """Deck top: DECK_END above the ground at each end, ramping to DECK_MID over DECK_RAMP."""
    end = z_a if s < total / 2 else z_b
    return end + (DECK_MID - end) * terrain.smooth(min(s, total - s) / DECK_RAMP)


def bridge(lm, layout, mats, lake):
    """Footbridge: deck sweep, two rails, posts every DECK_STEP, stone piers over water every
    <= PIER_STEP. Starts on dry shore, ends on its island's mound (inside 0.85 of its radius)."""
    a, b = [tuple(p) for p in lm["points"]]
    isl = next(l for l in layout["landmarks"] if l["id"] == lm["to"])
    if lake and terrain.ground_z(a[0], a[1], lake) < 0.0:
        raise ValueError(f"{lm['id']} shore end is in the water")
    if math.dist(b, isl["pos"]) > 0.85 * isl["radius"]:
        raise ValueError(f"{lm['id']} does not reach {lm['to']}")
    total = math.dist(a, b)
    n = max(2, math.ceil(total / DECK_STEP))
    line = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]
    z_b = island_surface_z(isl, b[0], b[1]) + DECK_END
    zs = [deck_z(total * k / n, total, DECK_END, z_b) for k in range(n + 1)]
    check_deck_clear(line, zs, isl, lm["id"])
    check_branch(line, lm["width"] / 2, layout, lm["id"], skip=(lm["to"],))
    hw = lm["width"] / 2
    bm = bmesh.new()
    sweep(bm, line, [(-hw, -DECK_T), (hw, -DECK_T), (hw, 0.0), (-hw, 0.0)], [0, 0, 0, 0], 0, zs)
    for side in (-1, 1):                                      # top rails (timber), on the posts
        u = side * (hw - POST_W / 2)
        sweep(bm, line, [(u - RAIL_W / 2, RAIL_H - RAIL_W), (u + RAIL_W / 2, RAIL_H - RAIL_W),
                         (u + RAIL_W / 2, RAIL_H), (u - RAIL_W / 2, RAIL_H)], [0, 0, 0, 0], 0, zs)
    d = norm(sub(b, a))
    nrm = (-d[1], d[0])
    ang = math.atan2(d[1], d[0])
    piers = 0
    step = max(1, int(PIER_STEP // (total / n)))
    for k, ((x, y), z) in enumerate(zip(line, zs)):
        for side in (-1, 1):                                  # timber posts
            px, py = x + nrm[0] * side * (hw - POST_W / 2), y + nrm[1] * side * (hw - POST_W / 2)
            box(bm, px - POST_W / 2, py - POST_W / 2, z - 0.02, px + POST_W / 2, py + POST_W / 2, z + RAIL_H - RAIL_W, 0)
        wet = lake is not None and terrain.ground_z(x, y, lake) < -0.3
        if k % step == 0 and wet:                             # two stone columns under a stone cap beam
            zc = z - DECK_T + 0.02
            for side in (-1, 1):
                px, py = x + nrm[0] * side * (hw - 0.5), y + nrm[1] * side * (hw - 0.5)
                cone(bm, px, py, PIER_Z, zc - CAP_H, PIER_R0, PIER_R1, segments=8, mat_index=1)
            cap = (Matrix.Translation((x, y, zc - CAP_H / 2)) @ Matrix.Rotation(ang, 4, "Z")
                   @ Matrix.Diagonal((0.7, 2 * hw + 0.4, CAP_H, 1.0)))
            tag_faces(bmesh.ops.create_cube(bm, size=1.0, matrix=cap)["verts"], 1)
            piers += 1
    obj = bmesh_object(lm["id"], bm, [mats["timber"], mats["stone"]], (0.0, 0.0, 0.0), lm["zone"], lm["id"])
    return obj, {"length_m": round(total, 1), "deck_mid_above_water": round(DECK_MID - terrain.WATER_Z, 2), "piers": piers}


def line_segments(line, half):
    return [(p, q, half) for p, q in zip(line, line[1:])]


def build(data, ctx):
    """Also leaves ctx["path_keepout"] = {"segments": [(a, b, half_width)], "rects": [...]}: every
    paved or decked surface, so flora never plants a trunk on a path."""
    layout = data["layout"]
    rect, gate, bust = plaza_rect(layout)
    app = approach_rect(rect, gate)
    keep = {"segments": [], "rects": [rect, app]}
    ctx["path_keepout"] = keep
    if bust["zone"] in ctx["zones"]:
        ctx["objects"].append(plaza(layout, ctx["materials"], rect, gate, bust, app))
    for lm in layout["landmarks"]:
        if lm.get("kind") == "path" and lm.get("zone") in ctx["zones"]:
            obj, line = main_path(lm, layout, ctx["materials"], rect)
            ctx["objects"].append(obj)
            ctx["main_path_line"] = line
            keep["segments"] += line_segments(line + [line[0]], layout_main_half(layout) + KERB_W)
    main_line = ctx.get("main_path_line")
    report = {}
    if main_line:
        objs, report["spurs"] = spurs(layout, ctx["materials"], main_line, ctx["zones"], keep)
        ctx["objects"] += objs
    lake = ctx.get("lake")
    for lm in layout["landmarks"]:
        if lm.get("zone") not in ctx["zones"]:
            continue
        if lm.get("kind") == "walk":
            obj, line = walk(lm, layout, ctx["materials"], main_line, lake)
            ctx["objects"].append(obj)
            keep["segments"] += line_segments(line, lm["width"] / 2 + KERB_W)
            ctx.setdefault("walk_lines", []).append(line)
            report[lm["id"]] = {"length_m": round(sum(math.dist(p, q) for p, q in zip(line, line[1:])), 1)}
        elif lm.get("kind") == "bridge":
            obj, report[lm["id"]] = bridge(lm, layout, ctx["materials"], lake)
            ctx["objects"].append(obj)
            keep["segments"].append((tuple(lm["points"][0]), tuple(lm["points"][-1]), lm["width"] / 2))
    print("PATHS_REPORT " + str(report))
    return ctx
