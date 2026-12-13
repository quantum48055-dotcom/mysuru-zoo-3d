"""Trees, palms, bamboo, ground cover (P2). Functions only, deterministic (seeded from layout ids).

Loop 9 starts the kit: tree() adds one low-poly broadleaf (trunk frustum + a two-frustum rounded
crown) to a bmesh, and island_clumps() scatters seeded trees on each Karanji island mound (one merged
object per island, two materials: bark, foliage), clear of the footbridge.
Loop 10 adds the mainland: seeded rows along both sides of the main loop, trees ringing every moated
enclosure, rows along the lakeside walk, and a staggered two-row belt straddling the outer zone edge
(hides the zone/context colour seam). Two crown variants (tree, tree_wide rain-tree canopy) and two
foliage tones; one merged object per zone (flora_trees_zNN). Every trunk keeps clear of footprints,
paths/spurs/aprons/plaza/bridge (paths leaves ctx["path_keepout"]), water, islands, the gateway and
low cameras' sight corridors; check_sites() fails the build (G1) if one does not.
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


def tree(bm, x, y, z, h, r, bark=0, leaf=1):
    """Broadleaf: trunk to 0.45 h, crown widening to r at 0.62 h, closing near the top."""
    cone(bm, x, y, z - 0.3, z + 0.5 * h, 0.06 * h, 0.035 * h, segments=6, mat_index=bark)
    cone(bm, x, y, z + 0.38 * h, z + 0.62 * h, 0.55 * r, r, segments=8, mat_index=leaf)
    cone(bm, x, y, z + 0.62 * h, z + h, r, 0.25 * r, segments=8, mat_index=leaf)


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
        for x, y, z, h, r in sites:
            tree(bm, x - lm["pos"][0], y - lm["pos"][1], z, h, r)
        objs.append(bmesh_object(lm["id"] + "_trees", bm, [mats["bark"], mats["foliage"]], lm["pos"], lm["zone"]))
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
MAIN_SPACING = 7.0        # minimum trunk spacing on the mainland
FOOT_CLEAR = 2.0          # metres outside any footprint
PATH_CLEAR = 2.0          # metres outside any kerb
GATE_CLEAR = 45.0         # no trees this close to the gateway (keeps the user-approved gate view)
SIGHT_HALF = 18.0         # half-width of a low camera's sight corridor
SIGHT_CAM_Z = 60.0        # cameras below this height keep a corridor to their target


def tree_wide(bm, x, y, z, h, r, bark=0, leaf=1):
    """Rain-tree canopy: short trunk, low wide flat crown (r ~ 0.55 h)."""
    cone(bm, x, y, z - 0.3, z + 0.55 * h, 0.07 * h, 0.04 * h, segments=5, mat_index=bark, caps=False)
    cone(bm, x, y, z + 0.45 * h, z + 0.72 * h, 0.6 * r, r, segments=7, mat_index=leaf)
    cone(bm, x, y, z + 0.72 * h, z + h, r, 0.35 * r, segments=7, mat_index=leaf)


def tree_round(bm, x, y, z, h, r, bark=0, leaf=1):
    """Mainland broadleaf: like tree() with an open buried trunk and 7-sided crown (lighter GLB)."""
    cone(bm, x, y, z - 0.3, z + 0.5 * h, 0.06 * h, 0.035 * h, segments=5, mat_index=bark, caps=False)
    cone(bm, x, y, z + 0.38 * h, z + 0.62 * h, 0.55 * r, r, segments=7, mat_index=leaf)
    cone(bm, x, y, z + 0.62 * h, z + h, r, 0.25 * r, segments=7, mat_index=leaf)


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
    groups["path"] = row_candidates(main_line, PATH_ROW_STEP, main_lm["width"] / 2 + 0.3 + PATH_ROW_OFF)
    for en in layout.get("enclosures", []):
        x, y = en["pos"]
        w, d = en["size"]
        hx, hy = w / 2 + MOAT_OFF, d / 2 + MOAT_OFF
        ring = [(x - hx, y - hy), (x + hx, y - hy), (x + hx, y + hy), (x - hx, y + hy)]
        groups["moat"] += [p for p, _ in along(ring, MOAT_STEP, closed=True)]
    for wl in keep["walk_lines"]:
        groups["walk"] += row_candidates(wl, WALK_STEP, 2.0 + 0.3 + PATH_ROW_OFF)
    groups["belt"] = belt_candidates(zones)
    sites, rejected = [], {}
    for g in ("path", "moat", "walk", "belt"):
        for cx, cy in groups[g]:
            jit = BELT_JITTER if g == "belt" else 1.5
            p = (cx + rng.uniform(-jit, jit), cy + rng.uniform(-jit, jit))
            skip = g == "belt" and rng.random() < BELT_SKIP
            h = rng.uniform(8.0, 14.0)
            wide = rng.random() < (0.55 if g == "path" else 0.3)
            dark = rng.random() < 0.45
            why = blocked(p, layout, keep, lake, sights, gate, islands)
            if not why and skip:
                why = "belt_gap"
            if not why and any(math.dist(p, s["p"]) < MAIN_SPACING for s in sites):
                why = "spacing"
            if why:
                rejected[why.split(" ")[0]] = rejected.get(why.split(" ")[0], 0) + 1
                continue
            r = (rng.uniform(0.45, 0.55) if wide else rng.uniform(0.28, 0.36)) * h
            sites.append({"p": p, "z": terrain.ground_z(p[0], p[1], lake), "h": h, "r": r, "wide": wide,
                          "dark": dark, "group": g, "zone": zone_of(p, zones)})
    return sites, rejected


def check_sites(sites, layout, keep, lake, tour):
    """Build check (ValueError -> G1): every site obeys the clearance rules."""
    gate = next(lm["pos"] for lm in layout["landmarks"] if lm.get("kind") == "gate")
    islands = [lm for lm in layout["landmarks"] if lm.get("kind") == "island"]
    sights = sight_lines(tour)
    for s in sites:
        why = blocked(s["p"], layout, keep, lake, sights, gate, islands)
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


def mainland(data, ctx):
    layout, mats = data["layout"], ctx["materials"]
    keep = dict(ctx["path_keepout"], main_line=ctx.get("main_path_line") or [], walk_lines=ctx.get("walk_lines", []))
    sites, rejected = mainland_sites(layout, data["tour"], keep, ctx.get("lake"))
    check_sites(sites, layout, keep, ctx.get("lake"), data["tour"])
    objs = []
    for zone in ctx["zones"]:
        mine = [s for s in sites if s["zone"] == zone]
        if not mine:
            continue
        bm = bmesh.new()
        for s in mine:
            (tree_wide if s["wide"] else tree_round)(bm, s["p"][0], s["p"][1], s["z"], s["h"], s["r"],
                                               leaf=2 if s["dark"] else 1)
        objs.append(bmesh_object("flora_trees_" + zone, bm, [mats["bark"], mats["foliage"], mats["foliage_dark"]],
                                 (0.0, 0.0, 0.0), zone))
    by_zone = {z: sum(1 for s in sites if s["zone"] == z) for z in ctx["zones"]}
    by_group = {g: sum(1 for s in sites if s["group"] == g) for g in ("path", "moat", "walk", "belt")}
    report = {"trees": len(sites), "by_zone": by_zone, "by_group": by_group, "rejected": rejected}
    report.update(coverage(sites, layout, keep))
    return objs, report


def build(data, ctx):
    objs, report = island_clumps(data["layout"], ctx["materials"], ctx["zones"])
    more, report["mainland"] = mainland(data, ctx)
    ctx["objects"] += objs + more
    ctx["flora"] = report
    print("FLORA_REPORT " + str(report))
    return ctx
