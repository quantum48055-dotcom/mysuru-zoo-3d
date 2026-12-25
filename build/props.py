"""Street furniture (P2, loop 14). Functions only, deterministic (seeded from layout seed).

One vertex-coloured object per zone (props_zNN, material foliage_vc: white base x "Col"), so props
add at most one draw call per zone:
  - benches on the lawn verge of the main loop and the lakeside walk, facing the path
    (timber slats on dark iron legs, backrest away from the path);
  - small kiosks (plaster walls, terracotta hipped roof) set back beside the main loop;
  - one plain sign board per enclosure (dark green board, blank cream panel, no text or logo) beside
    the viewing apron on the visitor side;
  - a low timber railing (posts every RAIL_STEP m, two rails) along the RAIL_SPAN m viewing stretch
    of each enclosure's visitor-side kerb (centred on the point nearest the main loop).
Every prop keeps clear of paths (spurs and aprons excepted for railings and signs, which belong to
them), other footprints, trunks, water, the gateway and low cameras' sight corridors; check_props()
fails the build (G1) if one does not.
"""
import math
import random
import zlib

import bmesh

import terrain
from materials import TERRAIN_ATTR as COL_ATTR
from flora import (GATE_CLEAR, SIGHT_HALF, along, item_rects, rect_gap, seg_dist,
                   sight_lines, zone_of)
from meshkit import bmesh_object

TIMBER = (0.30, 0.18, 0.09)
TIMBER_DARK = (0.17, 0.10, 0.05)
IRON = (0.035, 0.035, 0.035)
SIGN_GREEN = (0.025, 0.075, 0.040)
SIGN_PANEL = (0.60, 0.55, 0.42)
PLASTER = (0.70, 0.64, 0.52)
ROOF = (0.40, 0.14, 0.08)

BENCH_STEP_MAIN = (28.0, 48.0)    # metres along the main loop between benches
BENCH_STEP_WALK = (26.0, 44.0)    # and along the lakeside walk
BENCH_VERGE = 1.6                 # metres from the kerb edge to the bench centre
KIOSKS = 4                        # spread evenly along the main loop
KIOSK_SET = 4.5                   # metres from the kerb edge to the kiosk centre
RAIL_STEP = 3.0
RAIL_SPAN = 30.0                  # metres of railing along the viewing stretch of each visitor side
RAIL_OUT = 0.55                   # metres outside the enclosure's outer kerb face
SIGN_OUT = 1.8
TRUNK_CLEAR = 1.0
EDGE_CLEAR = 0.3                  # metres between a prop's rim and a path keep-out


def color_layer(bm):
    return bm.verts.layers.float_color.get(COL_ATTR) or bm.verts.layers.float_color.new(COL_ATTR)


def obox(bm, col, cx, cy, z0, z1, length, width, t, color, top=True, ends=True, smooth=False):
    """Box centred on (cx, cy), `length` along unit tangent t, `width` across it, z0..z1. No bottom
    face (props stand on or in the ground); top=False / ends=False drop faces that are never seen
    (post tops under a rail, rail ends butting into posts) to keep the GLB small. smooth=True shares
    the 8 corner vertices between faces (thin posts and rails read as rounded timber, 3x fewer vertices)."""
    tx, ty = t
    nx, ny = -ty, tx
    corners = []
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        corners.append((cx + tx * a * length / 2 + nx * b * width / 2, cy + ty * a * length / 2 + ny * b * width / 2))
    lo = [bm.verts.new((x, y, z0)) for x, y in corners]
    hi = [bm.verts.new((x, y, z1)) for x, y in corners]
    faces = [bm.faces.new(hi)] if top else []
    for i in range(4):
        j = (i + 1) % 4
        if ends or i in (0, 2):
            faces.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
    for f in faces:
        for v in f.verts:
            v[col] = (*color, 1.0)
        f.smooth = smooth
        f.normal_update()
    return faces


def bench(bm, col, x, y, z, t, back):
    """Bench facing the path: t runs along the path, back = unit vector away from the path."""
    bx, by = back
    for s in (-0.75, 0.75):                                                       # iron legs
        obox(bm, col, x + t[0] * s, y + t[1] * s, z - 0.1, z + 0.42, 0.07, 0.5, t, IRON, top=False, smooth=True)
    obox(bm, col, x, y, z + 0.42, z + 0.48, 1.8, 0.5, t, TIMBER)                  # seat
    obox(bm, col, x + bx * 0.24, y + by * 0.24, z + 0.55, z + 0.88, 1.8, 0.06, t, TIMBER_DARK)   # back


def kiosk(bm, col, x, y, z, t):
    obox(bm, col, x, y, z - 0.1, z + 2.6, 3.2, 3.2, t, PLASTER)
    obox(bm, col, x, y, z + 0.9, z + 1.0, 3.5, 3.5, t, TIMBER_DARK)                 # counter ledge
    # hipped roof: square eave ring tapering to a short ridge
    tx, ty = t
    nx, ny = -ty, tx
    eave = [(x + tx * a * 2.2 + nx * b * 2.2, y + ty * a * 2.2 + ny * b * 2.2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    lo = [bm.verts.new((px, py, z + 2.55)) for px, py in eave]
    r0 = bm.verts.new((x - tx * 0.6, y - ty * 0.6, z + 3.7))
    r1 = bm.verts.new((x + tx * 0.6, y + ty * 0.6, z + 3.7))
    faces = [bm.faces.new((lo[0], lo[1], r1, r0)), bm.faces.new((lo[1], lo[2], r1)),
             bm.faces.new((lo[2], lo[3], r0, r1)), bm.faces.new((lo[3], lo[0], r0)), bm.faces.new(lo[::-1])]
    for f in faces:
        for v in f.verts:
            v[col] = (*ROOF, 1.0)
        f.normal_update()


def sign(bm, col, x, y, z, t):
    """Plain species board on two posts, face along the normal of t (no text, no logo)."""
    for s in (-0.55, 0.55):
        obox(bm, col, x + t[0] * s, y + t[1] * s, z - 0.1, z + 1.75, 0.08, 0.08, t, TIMBER_DARK, smooth=True)
    obox(bm, col, x, y, z + 0.95, z + 1.75, 1.4, 0.06, t, SIGN_GREEN)
    obox(bm, col, x, y, z + 1.05, z + 1.65, 1.2, 0.08, t, SIGN_PANEL)                # blank panel, both faces


def railing(bm, col, posts, ground):
    """Posts at the kept points; two rails over every run of consecutive kept posts."""
    for (x, y), t, ok in posts:
        if ok:
            obox(bm, col, x, y, ground(x, y) - 0.15, ground(x, y) + 1.0, 0.12, 0.12, t, TIMBER_DARK, smooth=True)
    for (p, t, ok), (q, _, ok2) in zip(posts, posts[1:]):
        if not (ok and ok2):
            continue
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        z = (ground(*p) + ground(*q)) / 2
        L = math.dist(p, q)
        for h in (0.48, 0.9):
            obox(bm, col, mx, my, z + h, z + h + 0.07, L, 0.06, t, TIMBER, ends=False, smooth=True)


def all_sides(rect):
    x0, y0, x1, y1 = rect
    return [((x0, y0), (x1, y0), (0, -1)), ((x1, y0), (x1, y1), (1, 0)),
            ((x1, y1), (x0, y1), (0, 1)), ((x0, y1), (x0, y0), (-1, 0))]


def visitor_side(rect, main_line):
    """(start, end, outward normal) of the rect side whose midpoint is nearest the main loop."""
    sides = all_sides(rect)
    segs = list(zip(main_line, main_line[1:] + main_line[:1]))

    def d(side):
        m = ((side[0][0] + side[1][0]) / 2, (side[0][1] + side[1][1]) / 2)
        return min(seg_dist(m, a, b) for a, b in segs)
    return min(sides, key=d)


def clear(p, r, ctx_rules, kind, own=None):
    """Reason string when a prop of radius r at p breaks a clearance rule, else ''."""
    layout, keep, lake, sights, gate, trees, segs_main = ctx_rules
    for iid, rect in item_rects(layout):
        if iid != own and rect_gap(p, rect) < r + 0.5:
            return "footprint " + iid
    for a, b, hw in (segs_main if kind in ("rail", "sign") else keep["segments"]):
        if seg_dist(p, a, b) < hw + r + EDGE_CLEAR:
            return "path"
    if kind not in ("rail", "sign"):
        for rect in keep["rects"]:
            if rect_gap(p, rect) < r + EDGE_CLEAR:
                return "plaza/apron"
    if terrain.ground_z(p[0], p[1], lake) < -0.02:
        return "water"
    if math.dist(p, gate) < GATE_CLEAR:
        return "gate"
    if any(seg_dist(p, a, b) < SIGHT_HALF + r for a, b in sights):
        return "sight"
    if any(math.dist(p, s["p"]) < r + TRUNK_CLEAR for s in trees):
        return "trunk"
    return ""


def main_segments(keep, main_half, walk_half):
    return [s for s in keep["segments"] if abs(s[2] - main_half) < 0.01 or abs(s[2] - walk_half) < 0.01]


def place(layout, tour, keep, lake, trees, main_half, walk_half):
    rng = random.Random(zlib.crc32(b"props:%d" % layout.get("seed", 0)))
    gate = next(lm["pos"] for lm in layout["landmarks"] if lm.get("kind") == "gate")
    sights = sight_lines(tour)
    main_line = keep["main_line"]
    props, rejected = [], {}

    def take(kind, p, r, t, extra=None, own=None):
        why = clear(p, r, rules, kind, own)
        if not why and kind in ("bench", "kiosk") and any(math.dist(p, o["p"]) < r + o["r"] + 1.0 for o in props):
            why = "spacing"
        if why:
            rejected[kind + "_" + why.split(" ")[0]] = rejected.get(kind + "_" + why.split(" ")[0], 0) + 1
            return False
        props.append(dict({"kind": kind, "p": p, "r": r, "t": t, "zone": zone_of(p, layout["zones"])}, **(extra or {})))
        return True

    # railings and signs respect the main ribbon and the walks; spurs and aprons belong to them
    rules = (layout, keep, lake, sights, gate, trees, main_segments(keep, main_half, walk_half))

    # kiosks first (they need the most room), evenly along the loop
    samples = along(main_line, 4.0, closed=True)
    for k in range(KIOSKS):
        i0 = int(len(samples) * (k + 0.35) / KIOSKS)
        for j in range(0, len(samples) // KIOSKS, 3):
            (x, y), (tx, ty) = samples[(i0 + j) % len(samples)]
            side = 1 if (k + j // 3) % 2 == 0 else -1
            o = main_half + KIOSK_SET
            p = (x - ty * o * side, y + tx * o * side)
            if take("kiosk", p, 2.4, (tx, ty)):
                break
    # benches along the main loop and the walks
    for line, step, hw, closed in [(main_line, BENCH_STEP_MAIN, main_half, True)] + \
            [(wl, BENCH_STEP_WALK, walk_half, False) for wl in keep["walk_lines"]]:
        samples = along(line, 1.0, closed=closed)
        i = rng.randint(0, int(step[0]))
        while i < len(samples):
            (x, y), (tx, ty) = samples[i]
            side = rng.choice((-1, 1))
            o = hw + BENCH_VERGE
            p = (x - ty * o * side, y + tx * o * side)
            back = (-ty * side, tx * side)
            take("bench", p, 1.0, (tx, ty), {"back": back})
            i += rng.randint(int(step[0]), int(step[1]))
    # enclosure railings and signs on the visitor side
    for en in layout.get("enclosures", []):
        x, y = en["pos"]
        w, d = en["size"]
        rect = (x - w / 2, y - d / 2, x + w / 2, y + d / 2)
        a, b, (nx, ny) = visitor_side(rect, main_line)
        L = math.dist(a, b)
        t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        segs = list(zip(main_line, main_line[1:] + main_line[:1]))
        best = min((s for s in range(int(L) + 1)),
                   key=lambda s: min(seg_dist((a[0] + t[0] * s, a[1] + t[1] * s), p0, p1) for p0, p1 in segs))
        s0 = min(max(1.0, best - RAIL_SPAN / 2), max(1.0, L - 1.0 - RAIL_SPAN))
        s1 = min(L - 1.0, s0 + RAIL_SPAN)
        posts = []
        n = max(2, round((s1 - s0) / RAIL_STEP))
        for k in range(n + 1):
            s = s0 + (s1 - s0) * k / n
            p = (a[0] + t[0] * s + nx * RAIL_OUT, a[1] + t[1] * s + ny * RAIL_OUT)
            ok = not clear(p, 0.06, rules, "rail", own=en["id"])
            posts.append((p, t, ok))
        kept = sum(1 for _, _, ok in posts if ok)
        props.append({"kind": "rail", "p": (x, y), "r": 0.0, "t": t, "posts": posts, "zone": en["zone"],
                      "en": en["id"], "kept": kept, "total": len(posts)})
        # sign beside the apron: search outward from the side point nearest the main loop
        for off in (17.5, -17.5, 20.0, -20.0, 24.0, -24.0, 9.0, -9.0, 30.0, -30.0, 36.0, -36.0):
            s = best + off
            if not 2.0 <= s <= L - 2.0:
                continue
            p = (a[0] + t[0] * s + nx * SIGN_OUT, a[1] + t[1] * s + ny * SIGN_OUT)
            if take("sign", p, 0.8, t, {"en": en["id"]}, own=en["id"]):
                break
        else:   # visitor side all in a camera corridor: try the other sides near their middles
            for sa, sb, (mx, my) in all_sides(rect):
                if any(take("sign", (sa[0] + (sb[0] - sa[0]) * f + mx * SIGN_OUT, sa[1] + (sb[1] - sa[1]) * f + my * SIGN_OUT),
                            0.8, ((sb[0] - sa[0]) / math.dist(sa, sb), (sb[1] - sa[1]) / math.dist(sa, sb)),
                            {"en": en["id"]}, own=en["id"]) for f in (0.5, 0.35, 0.65)):
                    break
    return props, rejected


def check_props(props, layout, tour, keep, lake, trees, main_half, walk_half):
    """Build check (ValueError -> G1): every prop obeys the clearance rules."""
    gate = next(lm["pos"] for lm in layout["landmarks"] if lm.get("kind") == "gate")
    rules = (layout, keep, lake, sight_lines(tour), gate, trees, main_segments(keep, main_half, walk_half))
    for pr in props:
        if pr["kind"] == "rail":
            for p, _, ok in pr["posts"]:
                if ok and clear(p, 0.06, rules, "rail", own=pr["en"]):
                    raise ValueError(f"railing post at ({p[0]:.0f}, {p[1]:.0f}) breaks clearance")
            continue
        why = clear(pr["p"], pr["r"], rules, pr["kind"], own=pr.get("en"))
        if why:
            raise ValueError(f"{pr['kind']} at ({pr['p'][0]:.0f}, {pr['p'][1]:.0f}) breaks clearance: {why}")


def build(data, ctx):
    layout, lake = data["layout"], ctx.get("lake")
    keep = dict(ctx["path_keepout"], main_line=ctx.get("main_path_line") or [], walk_lines=ctx.get("walk_lines", []))
    trees = ctx.get("tree_sites", [])
    main_lm = next(lm for lm in layout["landmarks"] if lm.get("kind") == "path")
    walk_lm = next((lm for lm in layout["landmarks"] if lm.get("kind") == "walk"), {"width": 3.0})
    kerb = 0.3
    main_half, walk_half = main_lm["width"] / 2 + kerb, walk_lm["width"] / 2 + kerb
    props, rejected = place(layout, data["tour"], keep, lake, trees, main_half, walk_half)
    check_props(props, layout, data["tour"], keep, lake, trees, main_half, walk_half)

    def ground(x, y):
        return terrain.ground_z(x, y, lake)

    for zone in ctx["zones"]:
        mine = [p for p in props if p["zone"] == zone]
        if not mine:
            continue
        bm = bmesh.new()
        col = color_layer(bm)
        for pr in mine:
            x, y = pr["p"]
            if pr["kind"] == "bench":
                bench(bm, col, x, y, ground(x, y), pr["t"], pr["back"])
            elif pr["kind"] == "kiosk":
                kiosk(bm, col, x, y, ground(x, y), pr["t"])
            elif pr["kind"] == "sign":
                sign(bm, col, x, y, ground(x, y), pr["t"])
            elif pr["kind"] == "rail":
                railing(bm, col, pr["posts"], ground)
        ctx["objects"].append(bmesh_object("props_" + zone, bm, [ctx["materials"]["foliage_vc"]], (0.0, 0.0, 0.0), zone))
    rails = [p for p in props if p["kind"] == "rail"]
    report = {k: sum(1 for p in props if p["kind"] == k) for k in ("bench", "kiosk", "sign")}
    report.update({"rails": len(rails), "rail_posts": f"{sum(r['kept'] for r in rails)}/{sum(r['total'] for r in rails)}",
                   "rails_with_posts": sum(1 for r in rails if r["kept"] >= 2), "rejected": rejected})
    ctx["props"] = report
    report["kiosks_at"] = [[round(c) for c in p["p"]] for p in props if p["kind"] == "kiosk"]
    report["signless"] = sorted({e["id"] for e in layout.get("enclosures", [])} - {p["en"] for p in props if p["kind"] == "sign"})
    print("PROPS_REPORT " + str(report))
    return ctx
