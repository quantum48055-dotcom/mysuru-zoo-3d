"""Compares the viewer's AgX (web/agx.js) and three.js's built-in one (r187) with Blender's AgX view transform.

  .venv/bin/python eval/agx_match.py   -> AGX_MATCH {"mean": .., "max": ..} in 0-255 display levels

Both take the same linear colours: greys plus this project's own material colours at several exposures.
"""
import json
import os
import re
import sys

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))
import materials  # noqa: E402

TO_2020 = np.array([[0.6274, 0.3293, 0.0433], [0.0691, 0.9195, 0.0113], [0.0164, 0.0880, 0.8956]])
FROM_2020 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])
INSET = np.array([[0.856627153315983, 0.0951212405381588, 0.0482516061458583],
                  [0.137318972929847, 0.761241990602591, 0.101439036467562],
                  [0.11189821299995, 0.0767994186031903, 0.811302368396859]])
OUTSET = np.array([[1.1271005818144368, -0.11060664309660323, -0.016493938717834573],
                   [-0.1413297634984383, 1.157823702216272, -0.016493938717834257],
                   [-0.14132976349843826, -0.11060664309660294, 1.2519364065950405]])
EV = (-12.47393, 4.026069)


BUILT_IN = [-0.00232, 0.1191, 0.4298, -6.868, 31.96, -40.14, 15.5]   # three.js agxDefaultContrastApprox, x^0 .. x^6


def viewer_curve():
    src = open(os.path.join(ROOT, "web", "agx.js"), encoding="utf-8").read()
    return json.loads(re.search(r"AGX_CURVE = (\[.*?\])", src).group(1))


def three_agx(c, curve):
    c = np.log2(np.maximum((INSET @ TO_2020 @ c.T).T, 1e-10))
    x = np.clip((c - EV[0]) / (EV[1] - EV[0]), 0, 1)
    x = np.polynomial.polynomial.polyval(x, curve)
    lin = np.clip((FROM_2020 @ np.maximum((OUTSET @ x.T).T, 0.0).T ** 2.2).T, 0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** 0.41666 - 0.055) * 255


def blender_agx(c, tmp):
    scene = bpy.context.scene
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.0
    scene.render.image_settings.file_format = "PNG"
    img = bpy.data.images.new("agx", len(c), 1, float_buffer=True)
    img.pixels.foreach_set(np.hstack([c, np.ones((len(c), 1))]).astype(np.float32).ravel())
    img.save_render(tmp, scene=scene)
    out = bpy.data.images.load(tmp)
    out.colorspace_settings.name = "Non-Color"
    px = np.empty(len(c) * 4, dtype=np.float32)
    out.pixels.foreach_get(px)
    return px.reshape(-1, 4)[:, :3] * 255


def main():
    base = [(v, v, v) for v in (0.02, 0.05, 0.1, 0.18, 0.3, 0.5, 0.8)] + [p["base_color"] for p in materials.PRESETS.values()]
    c = np.array([np.array(b) * e for e in (0.25, 0.6, 1.0, 2.0) for b in base], dtype=np.float64)
    ref = blender_agx(c, os.path.join(ROOT, "out", "agx.png"))
    for name, curve in (("viewer", viewer_curve()), ("three built-in", BUILT_IN)):
        d = np.abs(three_agx(c, curve) - ref)
        print("AGX_MATCH " + json.dumps({"curve": name, "samples": len(c), "mean": round(float(d.mean()), 2),
                                         "p95": round(float(np.percentile(d, 95)), 1), "max": round(float(d.max()), 1)}))


if __name__ == "__main__":
    main()
