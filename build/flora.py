"""Trees, palms, bamboo, ground cover (P2). Functions only, deterministic (seeded from layout ids).

Loop 9 starts the kit: tree() adds one low-poly broadleaf (trunk frustum + a two-frustum rounded
crown) to a bmesh, and island_clumps() scatters seeded trees on each Karanji island mound (one merged
object per island, two materials: bark, foliage), clear of the footbridge. P2 grows this into
instanced shade trees along paths, moats, boundary and shore.
"""
import math
import random
import zlib

import bmesh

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


def build(data, ctx):
    objs, report = island_clumps(data["layout"], ctx["materials"], ctx["zones"])
    ctx["objects"] += objs
    ctx["flora"] = report
    print("FLORA_REPORT " + str(report))
    return ctx
