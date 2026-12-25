"""Check the tour spline in data/tour.json against the built scene (out/zoo_raw.glb).

  .venv/bin/python scripts/check_tour.py [--glb out/zoo_raw.glb] [--clear 3.0]

Samples the spline every 0.1 s and fails when the camera comes closer than --clear metres to any
surface, moves faster than --vmax, or turns faster than --wmax. Also fails when a stop's target is
hidden: a ray from the camera at the stop's time must reach within 25 m of its look point.
"""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "render"))
import tour_path  # noqa: E402

DT = 0.1


def scene_bvh(glb):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb, loglevel=50)
    verts, polys = [], []
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or ob.name.startswith("lm_chamundi"):
            continue
        base = len(verts)
        verts += [ob.matrix_world @ v.co for v in ob.data.vertices]
        polys += [[base + i for i in p.vertices] for p in ob.data.polygons]
    return BVHTree.FromPolygons(verts, polys)


def check(keys, bvh, clear, vmax, wmax):
    fails, stats = [], {"min_clear": 1e9, "vmax": 0.0, "wmax": 0.0}
    prev = None
    for k in range(int(tour_path.duration(keys) / DT) + 1):
        t = k * DT
        p, q = Vector(tour_path.sample(keys, t)), Vector(tour_path.sample(keys, t, "look"))
        d = bvh.find_nearest(p)[3]
        if d < stats["min_clear"]:
            stats.update(min_clear=round(d, 2), min_clear_t=round(t, 1))
        if d < clear:
            fails.append(f"t={t:.1f} pos=({p.x:.0f},{p.y:.0f},{p.z:.1f}) clearance {d:.1f} m")
        view = (q - p).normalized()
        if prev:
            v, w = (p - prev[0]).length / DT, math.degrees(view.angle(prev[1], 0.0)) / DT
            for key, val, lim in (("vmax", v, vmax), ("wmax", w, wmax)):
                if val > stats[key]:
                    stats[key] = round(val, 1)
                    stats[key + "_t"] = round(t, 1)
                if val > lim:
                    fails.append(f"t={t:.1f} {key} {val:.1f} > {lim}")
        prev = (p, view)
    for s in (k for k in keys if k.get("stop")):
        p, q = Vector(s["pos"]), Vector(s["look"])
        hit = bvh.ray_cast(p, (q - p).normalized())[3] or 1e9
        if hit < (q - p).length - 25.0:
            fails.append(f"stop {s['stop']} view blocked at {hit:.0f} of {(q - p).length:.0f} m")
    return fails, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glb", default=os.path.join(ROOT, "out", "zoo_raw.glb"))
    ap.add_argument("--clear", type=float, default=3.0)
    ap.add_argument("--vmax", type=float, default=32.0)
    ap.add_argument("--wmax", type=float, default=26.0)
    args = ap.parse_args()
    keys = json.load(open(os.path.join(ROOT, "data", "tour.json"), encoding="utf-8"))["spline"]
    fails, stats = check(keys, scene_bvh(args.glb), args.clear, args.vmax, args.wmax)
    print("TOUR_CHECK " + json.dumps({"ok": not fails, "duration_s": tour_path.duration(keys), "keys": len(keys), **stats}))
    for f in fails[:40]:
        print("  FAIL " + f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
