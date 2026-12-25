"""Bake step: folds flat opaque materials into one vertex-coloured material per object.

Loop 28: every slot whose material is a plain non-metal preset (stone, paving, plaster, roof, bark, ...)
or an existing vertex-coloured one gets its colour written to a per-corner "Col" attribute and moves to the
shared material "solid". One object then needs one draw call instead of one per material. Water, netting and metals
keep their own material, because their roughness, alpha or metalness differs.
Loop 31: grounds and enclosure floors use "turf" and "soil" instead, with tiling detail textures (build/textures.py)
on box-projected UVs in metres.
Loop 48: animals use "hide". Loop 38: stone and paving faces use "masonry" on every object that has them (one extra slot at most).
"""
import math

import bpy

import materials
import textures

ATTR = materials.TERRAIN_ATTR
VERTEX_COLOURED = {"mat_terrain", "mat_foliage_vc"}
KEEP = {"mat_water_vc", "mat_netting", "mat_water"}


INSTANCED = ("plant_", "patch_")       # prototype meshes shared by many objects: finished in treekit / verges
DETAIL = (("ground_", "turf"), ("verge_", "soil"), ("floor_", "soil"), ("lm_chamundi", "turf"), ("fauna_", "hide"))   # object name prefix -> detail texture


WATER_M = {"lm_karanji_lake": 34.0}            # other water shares its object's stone tile size
TILE_M = {"lm_chamundi_hills": 420.0}      # loop 46: the lawn tile blown up reads as forest and clearings from 3 km
MASONRY = {"mat_stone", "mat_stone_base", "mat_stone_trim", "mat_stone_panel", "mat_paving", "mat_earth"}

PLAIN = ("props_", "bg_")          # small or far objects: not worth a second draw call


def detail_of(name):
    return next((tex for prefix, tex in DETAIL if name.startswith(prefix)), None)


def uv_warp(x, y):
    """Slow sideways drift of the UVs in metres (stretch under 20 %), zero for far-away single quads."""
    if abs(x) > 3000 or abs(y) > 3000:
        return 0.0, 0.0
    return (2.2 * math.sin(y / 17.0 + 0.6 * math.sin(x / 41.0)) + 1.4 * math.sin(x / 23.0 + 1.1),
            2.2 * math.sin(x / 19.0 + 0.7 * math.sin(y / 37.0)) + 1.4 * math.sin(y / 29.0 + 2.3))


def box_uv(obj, size_m, warp=True):
    """UVs in tiles of size_m, projected along each face's dominant axis (world space, so tiles line up)."""
    mesh, (ox, oy, oz) = obj.data, obj.location
    uv = [0.0] * (2 * len(mesh.loops))
    co = [(v.co.x + ox, v.co.y + oy, v.co.z + oz) for v in mesh.vertices]
    for poly in mesh.polygons:
        n = [abs(c) for c in poly.normal]
        a, b = (0, 1) if n[2] >= 0.5 else ((1, 2) if n[0] >= n[1] else (0, 2))
        for li in poly.loop_indices:
            p = co[mesh.loops[li].vertex_index]
            wx, wy = uv_warp(p[0], p[1]) if warp else (0.0, 0.0)   # breaks up the visible tile grid; stone courses stay straight
            uv[2 * li], uv[2 * li + 1] = (p[a] + wx) / size_m, (p[b] + wy) / size_m
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", uv)


def flat_colours():
    """Material name -> base colour for every preset that may be folded in (metals stay out)."""
    return {"mat_" + k: p["base_color"] for k, p in materials.PRESETS.items()
            if not p.get("metallic") and "mat_" + k not in KEEP}


def fold(obj, solid, flat, gain=(1.0, 1.0, 1.0), masonry=None):
    """Write per-corner colours and remap slots; masonry = (material, gain) for stone faces.
    Returns (slots before, slots after, True if any face is masonry)."""
    mesh = obj.data
    names = [m.name if m else "" for m in mesh.materials]
    foldable = [n in flat or n in VERTEX_COLOURED for n in names]
    if not any(foldable):
        return len(names), len(names), False
    old = mesh.color_attributes.get(ATTR)
    src = [tuple(d.color)[:3] for d in old.data] if old else None   # POINT domain
    loops = mesh.loops
    out = [1.0] * (4 * len(loops))
    used = {p.material_index for p in mesh.polygons}
    stone = [bool(masonry) and n in MASONRY and i in used for i, n in enumerate(names)]
    for poly in mesh.polygons:
        name = names[poly.material_index] if names else ""
        k = masonry[1] if stone and stone[poly.material_index] else gain
        for li in poly.loop_indices:
            c = flat.get(name) or (src[loops[li].vertex_index] if src else (1.0, 1.0, 1.0))
            out[4 * li:4 * li + 3] = [a * g for a, g in zip(c, k)]
    if old:
        mesh.color_attributes.remove(old)
    attr = mesh.color_attributes.new(ATTR, "FLOAT_COLOR", "CORNER")
    attr.data.foreach_set("color", out)
    slots = ([solid] if any(f and not s and i in used for i, (f, s) in enumerate(zip(foldable, stone))) else []) + ([masonry[0]] if any(stone) else [])
    slots = slots or [solid]
    kept = [m for m, f in zip(list(mesh.materials), foldable) if not f]
    remap, k = {}, len(slots)
    for i, f in enumerate(foldable):
        remap[i] = (len(slots) - 1 if stone[i] else 0) if f else k
        k += 0 if f else 1
    index = [remap[p.material_index] for p in mesh.polygons]
    mesh.materials.clear()
    for m in slots + kept:
        mesh.materials.append(m)
    mesh.polygons.foreach_set("material_index", index)
    mesh.update()
    return len(names), len(slots) + len(kept), any(stone)


def build(data, ctx):
    solid = materials.make_vertex_colored("mat_solid", ATTR, roughness=0.92)
    ctx["materials"]["solid"] = solid
    flat = flat_colours()
    materials.add_ripple(ctx["materials"]["water_vc"], textures.make_ripple(ctx["seed"]), 0.12)
    detail = {}
    for tex in textures.TILES:
        albedo, normal, mean, size_m = textures.make(tex, ctx["seed"])
        detail[tex] = (materials.make_detailed("mat_" + tex, ATTR, albedo, normal), tuple(1.0 / m for m in mean), size_m)
    before = after = 0
    for obj in sorted(bpy.context.scene.objects, key=lambda o: o.name):
        if obj.type == "MESH" and not obj.data.name.startswith(INSTANCED):
            tex = detail_of(obj.name)
            mat, gain, size_m = detail[tex] if tex else (solid, (1.0, 1.0, 1.0), 0.0)
            a, b, stone = fold(obj, mat, flat, gain, None if tex or obj.name.startswith(PLAIN) else detail["masonry"][:2])
            if any(m and m.name == "mat_water_vc" for m in obj.data.materials) and not (tex or stone):
                box_uv(obj, WATER_M.get(obj.name, 6.0), warp=False)
            if tex or stone:
                box_uv(obj, TILE_M.get(obj.name) or size_m or detail["masonry"][2], warp=bool(tex))
            before, after = before + a, after + b
    print(f"BAKE slots {before} -> {after}")
    return ctx
