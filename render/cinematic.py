"""Cycles flythrough along the data/tour.json spline (the same path as the web tour) and hero stills.

  python render/cinematic.py --what stills [--device CPU] [--height 540] [--samples 32]
  python render/cinematic.py --what frames --cut highlights --height 270 --step 4 --samples 8
  blender -b --factory-startup -P render/cinematic.py -- --what frames --device OPTIX --height 1080 --samples 96 --outdir <Drive>
  python render/cinematic.py --what encode --cut highlights --outdir <Drive>       (needs ffmpeg, no rendering)

Frames are numbered by tour time (frame = seconds x fps), so the short "highlights" cut and the "full" tour share
them. Resumable: finished files are skipped, and a file only gets its final name once it is complete.
--part k/n splits the work between processes. --dry-run renders a few tiny frames. --probe N times N frames.
"""
import argparse
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "render"))
import tour_path  # noqa: E402


def parse_args(argv):
    argv = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--what", default="stills", choices=["frames", "stills", "encode"])
    p.add_argument("--cut", default="highlights", help='"full" or "highlights" (tour.json film_cuts)')
    p.add_argument("--glb", default=os.path.join(ROOT, "out", "zoo_raw.glb"))
    p.add_argument("--outdir", default=os.path.join(ROOT, "out", "cinematic"))
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--step", type=int, default=1, help="render and encode every n-th frame (previews)")
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--samples", type=int, default=96)
    p.add_argument("--device", default="CPU", choices=["CPU", "OPTIX", "CUDA"])
    p.add_argument("--preset", default="", help="lighting preset for the frames (default tour.json film_preset); stills carry their own")
    p.add_argument("--only", default="", help="comma list of still ids")
    p.add_argument("--part", default="0/1")
    p.add_argument("--probe", type=int, default=0)
    p.add_argument("--force", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    return p.parse_args(argv)


def cut_frames(tour, cut, fps, step):
    """Frame numbers of a cut, in playing order."""
    keys = tour["spline"]
    spans = [[keys[0]["t"], keys[-1]["t"]]] if cut == "full" else tour["film_cuts"][cut]
    return [n for a, b in spans for n in range(math.ceil(a * fps), math.floor(b * fps) + 1) if n % step == 0]


def frame_path(args, n):
    return os.path.join(args.outdir, f"frames_{args.height}p", f"f_{n:05d}.jpg")


def fly_camera(scene, tour, fps, wanted):
    """One camera keyed on every wanted frame and its neighbours, so motion blur follows the spline."""
    import bpy
    from mathutils import Vector
    data = bpy.data.cameras.new("fly")
    data.angle, data.clip_end = math.radians(tour["tour_fov_deg"]), 60000.0
    obj = bpy.data.objects.new("fly", data)
    obj.rotation_mode = "QUATERNION"
    scene.collection.objects.link(obj)
    last = None
    for n in sorted({m for f in wanted for m in (f - 1, f, f + 1)}):
        pos, look = (Vector(tour_path.sample(tour["spline"], n / fps, k)) for k in ("pos", "look"))
        q = (look - pos).to_track_quat("-Z", "Y")
        if last and q.dot(last) < 0:
            q.negate()
        obj.location, obj.rotation_quaternion, last = pos, q, q
        obj.keyframe_insert("location", frame=n)
        obj.keyframe_insert("rotation_quaternion", frame=n)
    return obj


def setup(args, preset):
    """Empty scene + GLB + light, at final quality settings."""
    import bpy
    import panos
    import preview
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=args.glb, loglevel=50)
    preview.setup_render(scene)
    preview.setup_light(scene, preview.load_json("lighting"), preset)
    print("CINEMATIC device", panos.use_device(scene, args.device))
    height = 144 if args.dry_run else args.height
    scene.render.resolution_x, scene.render.resolution_y = round(height * 16 / 9 / 2) * 2, height
    scene.cycles.samples = 2 if args.dry_run else args.samples
    scene.cycles.time_limit = 0
    scene.cycles.max_bounces, scene.cycles.diffuse_bounces, scene.cycles.transparent_max_bounces = 8, 3, 16
    scene.render.image_settings.quality = 95
    return scene


def write_render(scene, final):
    """Render to a part file, then rename, so an interrupted run never leaves a broken image behind."""
    import bpy
    part = os.path.join(os.path.dirname(final), "part_" + os.path.basename(final))
    scene.render.filepath = part
    t = time.time()
    bpy.ops.render.render(write_still=True)
    os.replace(part, final)
    print(f"RENDERED {final} {time.time() - t:.1f} s", flush=True)
    return time.time() - t


def frames(args, tour):
    k, n = (int(v) for v in args.part.split("/"))
    todo = cut_frames(tour, args.cut, args.fps, args.step)
    total = len(todo)
    if args.dry_run or args.probe:                       # a few frames spread over the cut
        few = args.probe or 3
        todo = [todo[int((i + 0.5) * total / few)] for i in range(few)]
    todo = [f for f in todo[k::n] if args.force or args.dry_run or not os.path.exists(frame_path(args, f))]
    print(f"FRAMES {args.cut}: {total} in the cut, {len(todo)} to render here")
    if not todo:
        return
    scene = setup(args, args.preset or tour["film_preset"])
    scene.render.fps = args.fps
    scene.render.image_settings.file_format = "JPEG"
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.35
    scene.camera = fly_camera(scene, tour, args.fps, todo)
    os.makedirs(os.path.dirname(frame_path(args, 0)), exist_ok=True)
    took = []
    for f in todo:
        scene.frame_set(f)
        took.append(write_render(scene, frame_path(args, f)))
    if args.probe:
        each = sum(took[1:] or took) / len(took[1:] or took)     # the first one also loads the scene
        print(f"PROBE about {each:.1f} s per frame, {each * total / 3600:.1f} h for all {total} frames of the {args.cut} cut")


def stills(args, tour):
    import preview
    k, n = (int(v) for v in args.part.split("/"))
    folder = os.path.join(args.outdir, "stills")
    cams = [c for c in tour["hero_stills"] if not args.only or c["id"] in args.only.split(",")]
    cams = [c for c in cams[k::n] if args.force or args.dry_run or not os.path.exists(os.path.join(folder, c["id"] + ".png"))]
    print(f"STILLS {len(cams)} to render here")
    os.makedirs(folder, exist_ok=True)
    for preset in sorted({c["preset"] for c in cams}):   # one scene per light
        scene = setup(args, preset)
        for c in (c for c in cams if c["preset"] == preset):
            scene.camera = preview.add_camera(scene, c)
            if c.get("fstop"):
                dof = scene.camera.data.dof
                dof.use_dof, dof.aperture_fstop = True, c["fstop"]
                dof.focus_distance = math.dist(c["position"], c["target"])
            write_render(scene, os.path.join(folder, c["id"] + ".png"))


def encode(args, tour):
    todo = cut_frames(tour, args.cut, args.fps, args.step)
    missing = [f for f in todo if not os.path.exists(frame_path(args, f))]
    if missing:
        raise SystemExit(f"{len(missing)} of {len(todo)} frames are missing, first {missing[0]}: render them before encoding")
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg not found")
    out = os.path.join(args.outdir, f"flythrough_{args.cut}_{args.height}p.mp4")
    with tempfile.TemporaryDirectory() as tmp:
        for i, f in enumerate(todo):                     # ffmpeg wants one unbroken number series
            os.symlink(os.path.abspath(frame_path(args, f)), os.path.join(tmp, f"{i:05d}.jpg"))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{args.fps}/{args.step}", "-i", os.path.join(tmp, "%05d.jpg"),
                        "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)
    print(f"ENCODED {out} {len(todo) * args.step / args.fps:.1f} s, {os.path.getsize(out) / 1e6:.1f} MB")


def main():
    import json
    args = parse_args(sys.argv)
    with open(os.path.join(ROOT, "data", "tour.json"), encoding="utf-8") as f:
        tour = json.load(f)
    if args.dry_run:
        args.outdir = os.path.join(args.outdir, "dry_run")
    {"frames": frames, "stills": stills, "encode": encode}[args.what](args, tour)


if __name__ == "__main__":
    main()
