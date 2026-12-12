"""Export the scene to glTF binary (out/zoo_raw.glb), +Y up, metres."""
import os
import bpy


def build(data, ctx):
    out = ctx["out"]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    kwargs = dict(filepath=out, export_format="GLB", export_yup=True, export_apply=True,
                  export_extras=True, use_selection=False)
    bpy.ops.export_scene.gltf(**kwargs)
    return ctx
