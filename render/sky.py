"""Bakes each lighting preset's Blender sky (world only, no sun disc) to a small equirect WebP for the viewer,
so three.js shows and is lit by the same sky as Cycles.

  .venv/bin/python render/sky.py            -> web/assets/sky_<preset>.webp + web/data/sky.json {preset: {"scale", "url"}}

Pixels are linear radiance / scale, stored with the sRGB curve; the viewer multiplies by scale again
(scene.backgroundIntensity and environmentIntensity). Rows below the horizon hold the preset's ground colour.
"""
import json
import math
import os
import sys

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "render"))
import preview  # noqa: E402

W, H = 1024, 512


def bake(name, lighting, tmp):
    """Linear equirect radiance as an (H, W, 3) array, row 0 at the bottom; centre column looks along +Y."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    preview.setup_render(scene)
    preview.setup_light(scene, lighting, name)
    scene.cycles.samples = 4
    scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y = W, H
    cam = bpy.data.cameras.new("pano")
    cam.type = "PANO"
    if hasattr(cam, "panorama_type"):
        cam.panorama_type = "EQUIRECTANGULAR"
    else:
        cam.cycles.panorama_type = "EQUIRECTANGULAR"
    obj = bpy.data.objects.new("pano", cam)
    obj.rotation_euler = (math.pi / 2, 0.0, 0.0)
    scene.collection.objects.link(obj)
    scene.camera = obj
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(tmp)
    px = np.empty(W * H * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    return px.reshape(H, W, 4)[:, :, :3]


def encode(lin, scale):
    v = np.clip(lin / scale, 0.0, 1.0)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.power(np.maximum(v, 1e-9), 1 / 2.4) - 0.055)


def save_webp(rgb, path):
    img = bpy.data.images.new("sky", W, H)
    img.colorspace_settings.name = "Non-Color"   # already encoded
    out = np.ones((H, W, 4), dtype=np.float32)
    out[:, :, :3] = rgb
    img.pixels.foreach_set(out.ravel())
    img.file_format = "WEBP"
    img.save(filepath=path, quality=94)


def main():
    lighting = preview.load_json("lighting")
    web = os.path.join(ROOT, "web")
    index = {}
    for name, p in lighting["presets"].items():
        lin = bake(name, lighting, os.path.join(ROOT, "out", f"sky_{name}.exr")).copy()
        lin[:H // 2 - 1] = np.array(p["web_ground_color"]) * float(lin[H // 2 + 8:].mean())   # ground bounce
        scale = float(np.percentile(lin, 99.95))
        save_webp(encode(lin, scale), os.path.join(web, "assets", f"sky_{name}.webp"))
        row, col = np.unravel_index(np.argmax(lin.sum(axis=2)), lin.shape[:2])
        index[name] = {"url": f"assets/sky_{name}.webp", "scale": round(scale, 5)}
        print("SKY", name, "scale", round(scale, 4), "brightest az(from +Y toward +X) deg", round((col + .5) / W * 360 - 180, 1),
              "elev", round((row + .5) / H * 180 - 90, 1), "mean", lin[H // 2:].mean(axis=(0, 1)))
    with open(os.path.join(web, "data", "sky.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
