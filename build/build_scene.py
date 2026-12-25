"""Headless entry point: data/*.json -> Blender scene -> out/zoo_raw.glb.

Run:  python build/build_scene.py --out out/zoo_raw.glb            (pip bpy)
      blender -b -P build/build_scene.py -- --out out/zoo_raw.glb   (Blender 5.2 / 5.3)

Functions only, no classes. Every step is a module with build(data, ctx) -> dict.
ctx is a plain dict carried between steps; zones (z01..zNN) are built in order so a
later loop can resume a single zone with --zones.
"""
import argparse
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))

import bpy  # noqa: E402

import terrain, surroundings, backdrops, landmarks, paths, enclosures, verges, flora, gardens, props, fauna, materials, bake, export  # noqa: E402,E401

STEPS = [materials, terrain, surroundings, backdrops, landmarks, paths, enclosures, verges, flora, gardens, props, fauna, bake]


def parse_args(argv):
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--out", default=os.path.join(ROOT, "out", "zoo_raw.glb"))
    p.add_argument("--zones", default="", help="comma list of zone ids to build; empty = all")
    p.add_argument("--lite", action="store_true", help="phone version: coarse plants, no grass patches")
    return p.parse_args(argv)


def load_data():
    data = {}
    for name in ("layout", "tour", "lighting", "species"):
        with open(os.path.join(ROOT, "data", name + ".json"), encoding="utf-8") as f:
            data[name] = json.load(f)
    return data


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


def main():
    args = parse_args(sys.argv)
    t0 = time.time()
    data = load_data()
    scene = reset_scene()
    zones = [z["id"] for z in data["layout"]["zones"]]
    if args.zones:
        zones = [z for z in zones if z in args.zones.split(",")]
    ctx = {"root": ROOT, "scene": scene, "zones": zones, "seed": data["layout"].get("seed", 0),
           "blender_version": bpy.app.version, "objects": [], "materials": {}, "lite": args.lite}
    for step in STEPS:
        ctx = step.build(data, ctx)
    ctx = export.build(data, dict(ctx, out=args.out))
    report = {"blender": bpy.app.version_string, "objects": len(ctx["objects"]),
              "out": os.path.relpath(args.out, ROOT), "build_s": round(time.time() - t0, 2)}
    print("BUILD_REPORT " + json.dumps(report))


if __name__ == "__main__":
    main()
