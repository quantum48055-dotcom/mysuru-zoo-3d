"""Path network (P1): the main visitor loop and the entrance plaza.

- lm_main_path: one paved ribbon swept along the layout points (closed loop), corners rounded with
  fillet arcs (FILLET_R), 5 m paving at +0.06 m between stone kerbs at +0.14 m, bottom 5 cm below
  the ground so no gap shows. The loop is clipped where it enters the plaza, and its two ends tuck
  under the plaza slab.
- plaza_entrance: a paved forecourt from just outside the gateway to past the founder's bust
  (top +0.16 m), with corner planters and two benches flanking the bust.

The build fails (ValueError -> G1) if the ribbon would cross an enclosure or landmark footprint.
Functions only; deterministic (pure-Python geometry, fixed triangulation in meshkit).
"""
import math

import bmesh

from meshkit import bmesh_object, box, box_top

FILLET_R = 12.0
ARC_STEP = math.radians(10.0)
KERB_W = 0.3
Z_BOTTOM, Z_PAVE, Z_KERB, Z_PLAZA = -0.05, 0.06, 0.14, 0.16
PLAZA_WEST_PAD, PLAZA_EAST, PLAZA_HALF_D = 8.0, 24.0, 18.0   # metres around the gate/bust axis
TUCK = 3.0                                                   # ribbon ends this far inside the plaza


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def norm(v):
    n = math.hypot(v[0], v[1])
    return (v[0] / n, v[1] / n) if n else (0.0, 0.0)


def fillet_closed(pts, r):
    """Closed polyline -> polyline with each corner replaced by an arc of radius r (tangent length
    clamped to 40 % of the shorter neighbouring segment)."""
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        d0, d1 = norm(sub(p1, p0)), norm(sub(p2, p1))
        turn = math.atan2(d0[0] * d1[1] - d0[1] * d1[0], d0[0] * d1[0] + d0[1] * d1[1])
        if abs(turn) < 1e-3:
            out.append(p1)
            continue
        l0, l1 = math.dist(p0, p1), math.dist(p1, p2)
        t = min(r * math.tan(abs(turn) / 2), 0.4 * min(l0, l1))
        rr = t / math.tan(abs(turn) / 2)
        a = (p1[0] - d0[0] * t, p1[1] - d0[1] * t)
        side = 1.0 if turn > 0 else -1.0                      # left turn: centre on the left
        c = (a[0] - d0[1] * rr * side, a[1] + d0[0] * rr * side)
        ang0 = math.atan2(a[1] - c[1], a[0] - c[0])
        steps = max(1, math.ceil(abs(turn) / ARC_STEP))
        for k in range(steps + 1):
            ang = ang0 + turn * k / steps
            out.append((c[0] + rr * math.cos(ang), c[1] + rr * math.sin(ang)))
    return out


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


def sweep(bm, line, profile, mats_of_edge, cap_index):
    """Sweep a closed 2D profile [(lateral, z), ...] along an open polyline; end caps closed."""
    offs = offsets(line)
    rows = []
    for (x, y), (nx, ny) in zip(line, offs):
        rows.append([bm.verts.new((x + nx * u, y + ny * u, z)) for u, z in profile])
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


def plaza(layout, mats, rect, gate, bust):
    """Paved forecourt; origin at the bust's ground point so the props sit in bust coordinates."""
    bx, by = bust["pos"]
    x0, y0, x1, y1 = rect[0] - bx, rect[1] - by, rect[2] - bx, rect[3] - by
    bm = bmesh.new()
    box_top(bm, x0, y0, Z_BOTTOM, x1, y1, Z_PLAZA, 1, 0)                 # stone edge, paved top
    inset = 2.5
    gate_x1 = gate["pos"][0] + gate["size"][1] / 2 - bx                   # inner face of the gate
    for px in (gate_x1 + inset, x1 - inset - 2.4):
        for py in (y0 + inset, y1 - inset - 2.4):
            box_top(bm, px, py, Z_PLAZA - 0.02, px + 2.4, py + 2.4, Z_PLAZA + 0.6, 1, 2)   # planters
    for sy in (-1, 1):                                                    # benches facing the bust
        yb = sy * 6.0
        box(bm, -1.5, yb - 0.3, Z_PLAZA - 0.02, 1.5, yb + 0.3, Z_PLAZA + 0.45, 3)
    return bmesh_object("plaza_entrance", bm, [mats["paving"], mats["stone"], mats["earth"], mats["plaster"]],
                        (bx, by, 0.0), bust["zone"])


def build(data, ctx):
    layout = data["layout"]
    rect, gate, bust = plaza_rect(layout)
    if bust["zone"] in ctx["zones"]:
        ctx["objects"].append(plaza(layout, ctx["materials"], rect, gate, bust))
    for lm in layout["landmarks"]:
        if lm.get("kind") == "path" and lm.get("zone") in ctx["zones"]:
            obj, line = main_path(lm, layout, ctx["materials"], rect)
            ctx["objects"].append(obj)
            ctx["main_path_line"] = line
    return ctx
