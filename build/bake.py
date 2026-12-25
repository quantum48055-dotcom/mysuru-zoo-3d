"""Bake step: folds flat opaque materials into one vertex-coloured material per object.

Loop 28: every slot whose material is a plain non-metal preset (stone, paving, plaster, roof, bark, ...)
or an existing vertex-coloured one gets its colour written to a per-corner "Col" attribute and moves to the
shared material "solid". One object then needs one draw call instead of one per material. Water, netting and metals
keep their own material, because their roughness, alpha or metalness differs.
"""
import bpy

import materials

ATTR = materials.TERRAIN_ATTR
VERTEX_COLOURED = {"mat_terrain", "mat_foliage_vc"}
KEEP = {"mat_water_vc", "mat_netting", "mat_water"}


def flat_colours():
    """Material name -> base colour for every preset that may be folded in (metals stay out)."""
    return {"mat_" + k: p["base_color"] for k, p in materials.PRESETS.items()
            if not p.get("metallic") and "mat_" + k not in KEEP}


def fold(obj, solid, flat):
    """Write per-corner colours and remap slots. Returns (slots before, slots after)."""
    mesh = obj.data
    names = [m.name if m else "" for m in mesh.materials]
    foldable = [n in flat or n in VERTEX_COLOURED for n in names]
    if not any(foldable):
        return len(names), len(names)
    old = mesh.color_attributes.get(ATTR)
    src = [tuple(d.color)[:3] for d in old.data] if old else None   # POINT domain
    loops = mesh.loops
    out = [1.0] * (4 * len(loops))
    for poly in mesh.polygons:
        name = names[poly.material_index] if names else ""
        for li in poly.loop_indices:
            c = flat.get(name) or (src[loops[li].vertex_index] if src else (1.0, 1.0, 1.0))
            out[4 * li:4 * li + 3] = c
    if old:
        mesh.color_attributes.remove(old)
    attr = mesh.color_attributes.new(ATTR, "FLOAT_COLOR", "CORNER")
    attr.data.foreach_set("color", out)
    kept = [m for m, f in zip(list(mesh.materials), foldable) if not f]
    remap, k = {}, 1
    for i, f in enumerate(foldable):
        remap[i] = 0 if f else k
        k += 0 if f else 1
    index = [remap[p.material_index] for p in mesh.polygons]
    mesh.materials.clear()
    for m in [solid] + kept:
        mesh.materials.append(m)
    mesh.polygons.foreach_set("material_index", index)
    mesh.update()
    return len(names), 1 + len(kept)


def build(data, ctx):
    solid = materials.make_vertex_colored("mat_solid", ATTR, roughness=0.92)
    ctx["materials"]["solid"] = solid
    flat = flat_colours()
    before = after = 0
    for obj in sorted(bpy.context.scene.objects, key=lambda o: o.name):
        if obj.type == "MESH":
            a, b = fold(obj, solid, flat)
            before, after = before + a, after + b
    print(f"BAKE slots {before} -> {after}")
    return ctx
