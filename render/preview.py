"""CPU preview renders: 3 fixed eval cameras, 640x360, Cycles 16 spp + denoise, time_limit 120 s.

Run:  python render/preview.py [--glb out/zoo_raw.glb] [--outdir state/previews/latest]
Imports the built GLB into an empty scene, lights it from data/lighting.json, renders
cam1..cam3 from data/tour.json "eval_cameras" (plus unscored check_cameras).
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
import tour_path  # noqa: E402


def parse_args(argv):
    argv = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--glb", default=os.path.join(ROOT, "out", "zoo_raw.glb"))
    p.add_argument("--outdir", default=os.path.join(ROOT, "state", "previews", "latest"))
    p.add_argument("--preset", default="")
    p.add_argument("--part", default="0/1", help="k/n: render every n-th camera starting at k (parallel processes)")
    p.add_argument("--only", default="", help="comma list of camera ids; empty = all")
    p.add_argument("--tour", type=int, default=0, help="instead of the fixed cameras, N evenly spaced tour frames")
    return p.parse_args(argv)


def load_json(name):
    with open(os.path.join(ROOT, "data", name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def setup_render(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.cycles.time_limit = 120
    scene.cycles.max_bounces, scene.cycles.diffuse_bounces, scene.cycles.transparent_max_bounces = 5, 2, 8   # loop 32: leaf cards
    scene.render.use_persistent_data = True        # keep the scene in memory between cameras
    scene.render.resolution_x = 640
    scene.render.resolution_y = 360
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"


def clouds(nodes, links, sky, preset):
    """Loop 42: soft fair-weather clouds on a flat layer overhead, thinning towards the horizon. Returns the colour socket."""
    if not preset.get("cloud_cover"):
        return sky

    def math_node(op, a, b=None, clamp=False):
        n = nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                links.new(v, n.inputs[i])
        return n.outputs[0]
    split, join = nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeCombineXYZ")
    links.new(nodes.new("ShaderNodeTexCoord").outputs["Generated"], split.inputs[0])
    x, y, z = split.outputs
    height = math_node("ADD", math_node("MAXIMUM", z, 0.0), 0.10)
    links.new(math_node("DIVIDE", x, height), join.inputs[0])
    links.new(math_node("DIVIDE", y, height), join.inputs[1])
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value, noise.inputs["Roughness"].default_value = 0.9, 7.0, 0.56
    noise.inputs["Distortion"].default_value = 0.25
    links.new(join.outputs[0], noise.inputs["Vector"])
    edge = 0.70 - 0.36 * preset["cloud_cover"]
    amount = math_node("MULTIPLY", math_node("SUBTRACT", noise.outputs[0], edge), 5.5, clamp=True)
    fade = math_node("MULTIPLY", math_node("SUBTRACT", z, 0.015), 7.0, clamp=True)
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    links.new(math_node("MULTIPLY", math_node("MULTIPLY", amount, fade), 0.8), mix.inputs["Factor"])
    a, b = (next(i for i in mix.inputs if i.name == k and i.type == "RGBA") for k in ("A", "B"))
    links.new(sky, a)
    b.default_value = (*preset["cloud_radiance"], 1.0)
    return next(o for o in mix.outputs if o.type == "RGBA")


def setup_light(scene, lighting, preset_name):
    preset = lighting["presets"][preset_name or lighting["default"]]
    world = bpy.data.worlds.new("world")
    scene.world = world
    if bpy.app.version < (5, 0, 0):
        world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    sky = nodes.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
        try:
            sky.sky_type = t
            break
        except TypeError:
            continue
    elev, azim = math.radians(preset["sun_elevation_deg"]), math.radians(preset["sun_azimuth_deg"])
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation, sky.sun_rotation = elev, azim
    for key, prop in (("sky_air_density", "air_density"), ("sky_aerosol_density", "aerosol_density"), ("sky_ozone_density", "ozone_density")):
        if key in preset and hasattr(sky, prop):   # loop 16: clearer sky (less aerosol haze)
            setattr(sky, prop, preset[key])
    if hasattr(sky, "sun_disc"):
        sky.sun_disc = False   # loop 16: the sun lamp is the only direct sun (a sky disc cast a second shadow)
    bg = nodes["Background"]
    bg.inputs["Strength"].default_value = preset["sky_strength"]
    links.new(clouds(nodes, links, sky.outputs["Color"], preset), bg.inputs["Color"])
    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = preset["sun_strength"]
    sun_data.color = preset["sun_color"]
    sun = bpy.data.objects.new("sun", sun_data)
    # loop 30: the lamp shines from the same compass direction as the sky's glow (azimuth from +Y toward +X)
    toward = Vector((math.sin(azim) * math.cos(elev), math.cos(azim) * math.cos(elev), math.sin(elev)))
    sun.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()
    sun_data.angle = math.radians(preset.get("sun_angle_deg", 0.6))
    scene.collection.objects.link(sun)
    scene.view_settings.exposure = preset["exposure"]


def add_camera(scene, cam):
    data = bpy.data.cameras.new(cam["id"])
    data.angle = math.radians(cam["fov_deg"])
    data.clip_end = 60000.0   # context ground reaches 25 km (terrain.CONTEXT_RECT)
    obj = bpy.data.objects.new(cam["id"], data)
    obj.location = Vector(cam["position"])
    direction = Vector(cam["target"]) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(obj)
    return obj


def tour_cameras(tour, n):
    keys = tour["spline"]
    times = [tour_path.duration(keys) * k / max(n - 1, 1) for k in range(n)]
    return [{"id": f"tour_{k:02d}", "position": tour_path.sample(keys, t), "target": tour_path.sample(keys, t, "look"),
             "fov_deg": tour["tour_fov_deg"]} for k, t in enumerate(times)]


def main():
    args = parse_args(sys.argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=args.glb)
    setup_render(scene)
    setup_light(scene, load_json("lighting"), args.preset)
    os.makedirs(args.outdir, exist_ok=True)
    tour = load_json("tour")
    cams = tour["eval_cameras"] + tour.get("check_cameras", []) + tour.get("close_cameras", [])  # check views are unscored
    if args.tour:
        cams = tour_cameras(tour, args.tour)
    if args.only:
        cams = [c for c in cams if c["id"] in args.only.split(",")]
    k, n = (int(v) for v in args.part.split("/"))
    for cam in cams[k::n]:
        scene.camera = add_camera(scene, cam)
        scene.render.filepath = os.path.join(args.outdir, cam["id"] + ".png")
        bpy.ops.render.render(write_still=True)
        print("PREVIEW " + scene.render.filepath)


if __name__ == "__main__":
    main()
