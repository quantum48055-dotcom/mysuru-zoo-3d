"""Cycles 360 degree equirect panorama per hotspot (data/layout.json "hotspot.pano").

  python render/panos.py [--glb out/zoo_raw.glb] [--outdir web/panos] [--width 2048] [--samples 16] [--device CPU]
  blender -b --factory-startup -P render/panos.py -- --device OPTIX --width 8192 --samples 256 --outdir <Drive>/panos

The centre column of every image looks north (+Y), like the baked sky, so one rotation in the viewer fits all.
Resumable: an existing file is skipped unless --force. --part k/n renders every n-th pano (parallel processes).
--dry-run renders one tiny frame per pano. --check only tests the eye points against the scene.
"""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "render"))
import preview  # noqa: E402


def parse_args(argv):
    argv = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--glb", default=os.path.join(ROOT, "out", "zoo_raw.glb"))
    p.add_argument("--outdir", default=os.path.join(ROOT, "web", "panos"))
    p.add_argument("--width", type=int, default=2048)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--quality", type=int, default=82)
    p.add_argument("--device", default="CPU", choices=["CPU", "OPTIX", "CUDA"])
    p.add_argument("--preset", default="")
    p.add_argument("--only", default="", help="comma list of hotspot ids")
    p.add_argument("--part", default="0/1")
    p.add_argument("--force", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--check", action="store_true")
    return p.parse_args(argv)


def pano_items(layout):
    return [e for e in layout["enclosures"] + layout["landmarks"] if e.get("hotspot", {}).get("pano")]


def use_device(scene, device):
    """GPU when asked for and present; says what it picked."""
    if device == "CPU":
        scene.cycles.device = "CPU"
        return "CPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = device
    prefs.get_devices()
    found = [d for d in prefs.devices if d.type == device]
    for d in prefs.devices:
        d.use = d.type == device
    if not found:
        raise SystemExit(f"no {device} device found; run on a GPU runtime or pass --device CPU")
    scene.cycles.device = "GPU"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = True
    return device + " " + found[0].name


def pano_camera(scene, eye):
    cam = bpy.data.cameras.new("pano")
    cam.type = "PANO"
    if hasattr(cam, "panorama_type"):
        cam.panorama_type = "EQUIRECTANGULAR"
    else:
        cam.cycles.panorama_type = "EQUIRECTANGULAR"
    cam.clip_end = 60000.0
    obj = bpy.data.objects.new("pano", cam)
    obj.location, obj.rotation_euler = eye, (math.pi / 2, 0.0, 0.0)
    scene.collection.objects.link(obj)
    return obj


def check(items):
    """Eye points need air around them (0.45 m) and a view that reaches at least 60 % of the way to the item."""
    dg, bad = bpy.context.evaluated_depsgraph_get(), []
    for e in items:
        eye = Vector(e["hotspot"]["pano"])
        to = Vector((*e["pos"], 1.6)) - eye
        near = min((bpy.context.scene.ray_cast(dg, eye, Vector((math.cos(a), math.sin(a), 0.0)), distance=50)[1] - eye).length
                   if bpy.context.scene.ray_cast(dg, eye, Vector((math.cos(a), math.sin(a), 0.0)), distance=50)[0] else 50.0
                   for a in (2 * math.pi * k / 24 for k in range(24)))
        hit, loc, _, _, ob, _ = bpy.context.scene.ray_cast(dg, eye, to.normalized(), distance=to.length)
        seen = (loc - eye).length / to.length if hit else 1.0
        own = hit and (e["id"].startswith("lm_") and e["id"] in ob.name or ob.name.startswith("fauna_"))   # an animal or the item itself in the way is the point
        ok = near >= 0.45 and (seen >= 0.6 or own)
        bad += [] if ok else [e["id"]]
        print(f"PANO_CHECK {e['id']} air {near:.2f} m, view {seen:.0%}{' by ' + ob.name if hit else ''}{'' if ok else ' FAIL'}")
    return bad


def main():
    args = parse_args(sys.argv)
    items = pano_items(preview.load_json("layout"))
    if args.only:
        items = [e for e in items if e["id"] in args.only.split(",")]
    k, n = (int(v) for v in args.part.split("/"))
    todo = [e for e in items[k::n] if args.check or args.force or not os.path.exists(os.path.join(args.outdir, e["id"] + ".webp"))]
    if not todo:
        print("PANOS nothing to do")
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=args.glb, loglevel=50)
    if args.check:
        sys.exit(1 if check(todo) else 0)
    preview.setup_render(scene)
    preview.setup_light(scene, preview.load_json("lighting"), args.preset)
    print("PANOS device", use_device(scene, args.device))
    scene.cycles.samples = 1 if args.dry_run else args.samples
    scene.cycles.time_limit = 0
    width = 256 if args.dry_run else args.width
    scene.render.resolution_x, scene.render.resolution_y = width, width // 2
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.quality = args.quality
    os.makedirs(args.outdir, exist_ok=True)
    for e in todo:
        scene.camera = pano_camera(scene, e["hotspot"]["pano"])
        final = os.path.join(args.outdir, e["id"] + ".webp")
        scene.render.filepath = os.path.join(args.outdir, "part_" + e["id"] + ".webp")   # renamed when complete, so a stop leaves no half file
        bpy.ops.render.render(write_still=True)
        os.replace(scene.render.filepath, final)
        print("PANO " + final)


if __name__ == "__main__":
    main()
