"""Procedural material factory (archetypes + presets). Filled in P3; Loop 1 has one placeholder."""
import bpy


def make_principled(name, base_color, roughness=0.8):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def build(data, ctx):
    ctx["materials"]["ground"] = make_principled("mat_ground", (0.28, 0.33, 0.18), 0.95)
    return ctx
