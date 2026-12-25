"""Procedural material factory (archetypes + presets). P3 grows this into the full factory;
the blockout needs flat archetypes only: ground, context, water, stone, bronze, earth, plaster,
roof, steel, paving, hill, gilt, bank (lake shore mud), timber (footbridge deck), meadow and sand
(island top and beach), bark, foliage and foliage_dark (legacy crown tones), foliage_vc (flora: per-plant "Col" colours), water_vc (lake: shallow rim to deep centre), netting (aviary: semi-transparent), and terrain: white base colour times the
"Col" colour attribute, so lake-zone grounds blend grass to mud per vertex (COLOR_0 in the GLB)."""
import bpy

PRESETS = {
    "ground": {"base_color": (0.175, 0.250, 0.070), "roughness": 0.95},
    "context": {"base_color": (0.255, 0.255, 0.105), "roughness": 0.97},   # loop 33: dry pasture
    "water": {"base_color": (0.03, 0.075, 0.08), "roughness": 0.03},
    "asphalt": {"base_color": (0.075, 0.075, 0.078), "roughness": 0.95},
    "bank": {"base_color": (0.30, 0.25, 0.17), "roughness": 0.95},
    "stone": {"base_color": (0.64, 0.545, 0.415), "roughness": 0.85},
    "stone_base": {"base_color": (0.36, 0.235, 0.165), "roughness": 0.88},   # loop 38: gateway plinth and joints, reddish granite
    "stone_trim": {"base_color": (0.74, 0.665, 0.53), "roughness": 0.85},    # loop 38: cornices, frames, copings
    "stone_panel": {"base_color": (0.60, 0.40, 0.235), "roughness": 0.88},   # loop 38: recessed panels, ochre sandstone
    "sign_water": {"base_color": (0.10, 0.27, 0.36), "roughness": 0.7},      # loop 38: lake on the entrance map boards
    "palace": {"base_color": (0.66, 0.50, 0.29), "roughness": 0.9},         # loop 47: warm lit sandstone
    "bronze": {"base_color": (0.30, 0.20, 0.11), "roughness": 0.45, "metallic": 0.9},
    "earth": {"base_color": (0.26, 0.08, 0.04), "roughness": 0.97},     # loop 25: Mysuru red laterite
    "plaster": {"base_color": (0.78, 0.74, 0.66), "roughness": 0.9},
    "roof": {"base_color": (0.45, 0.17, 0.10), "roughness": 0.8},
    "steel": {"base_color": (0.22, 0.24, 0.25), "roughness": 0.5, "metallic": 0.8},
    "hill": {"base_color": (0.13, 0.17, 0.08), "roughness": 1.0},
    "gilt": {"base_color": (0.62, 0.43, 0.14), "roughness": 0.35, "metallic": 0.9},
    "paving": {"base_color": (0.50, 0.40, 0.26), "roughness": 0.92},    # loop 25: warm sandstone slabs
    "timber": {"base_color": (0.22, 0.13, 0.07), "roughness": 0.8},    # loop 22: darker deck
    "meadow": {"base_color": (0.13, 0.25, 0.06), "roughness": 0.95},
    "sand": {"base_color": (0.42, 0.35, 0.22), "roughness": 0.95},
    "bark": {"base_color": (0.16, 0.11, 0.07), "roughness": 0.9},
    "foliage": {"base_color": (0.06, 0.16, 0.04), "roughness": 0.85},
    "foliage_dark": {"base_color": (0.035, 0.10, 0.03), "roughness": 0.85},
}
TERRAIN_ATTR = "Col"
WATER_ROUGHNESS = 0.05   # loop 16: glossy lake surface, depth colour from the "Col" attribute (terrain.WATER_RINGS)


def make_principled(name, base_color, roughness=0.8, metallic=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    mat.diffuse_color = (*base_color, 1.0)
    return mat


def make_vertex_colored(name, attr, roughness=0.95):
    """Principled with Base Color from a colour attribute (glTF: COLOR_0, base colour factor 1)."""
    mat = make_principled(name, (1.0, 1.0, 1.0), roughness)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    node = nodes.new("ShaderNodeVertexColor")
    node.layer_name = attr
    links.new(node.outputs["Color"], nodes.get("Principled BSDF").inputs["Base Color"])
    mat.diffuse_color = (*PRESETS["ground"]["base_color"], 1.0)
    return mat


def make_detailed(name, attr, albedo, normal, roughness=0.95, bump=0.6):
    """Vertex colour x tiling albedo, plus a tangent-space normal map (glTF: COLOR_0 x baseColorTexture)."""
    mat = make_vertex_colored(name, attr, roughness)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    vcol = next(n for n in nodes if n.bl_idname == "ShaderNodeVertexColor")
    tex, ntex, nmap = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeNormalMap")
    tex.image, ntex.image = albedo, normal
    nmap.inputs["Strength"].default_value = bump
    mul = nodes.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    links.new(vcol.outputs["Color"], next(i for i in mul.inputs if i.name == "A" and i.type == "RGBA"))
    links.new(tex.outputs["Color"], next(i for i in mul.inputs if i.name == "B" and i.type == "RGBA"))
    links.new(next(o for o in mul.outputs if o.type == "RGBA"), bsdf.inputs["Base Color"])
    links.new(ntex.outputs["Color"], nmap.inputs["Color"])
    links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def add_ripple(mat, normal, strength):
    """Loop 47: ripple normal map on an existing water material."""
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    tex, nmap = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeNormalMap")
    tex.image = normal
    nmap.inputs["Strength"].default_value = strength
    links.new(tex.outputs["Color"], nmap.inputs["Color"])
    links.new(nmap.outputs["Normal"], nodes.get("Principled BSDF").inputs["Normal"])


def make_leafy(name, attr, atlas, roughness=0.8):
    """Vertex colour x leaf atlas with a hard alpha cut-out (glTF alphaMode MASK), single sided."""
    mat = make_vertex_colored(name, attr, roughness)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    vcol = next(n for n in nodes if n.bl_idname == "ShaderNodeVertexColor")
    tex, mul, clip = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeMix"), nodes.new("ShaderNodeMath")
    tex.image = atlas
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    clip.operation = "GREATER_THAN"
    clip.inputs[1].default_value = 0.4
    links.new(vcol.outputs["Color"], next(i for i in mul.inputs if i.name == "A" and i.type == "RGBA"))
    links.new(tex.outputs["Color"], next(i for i in mul.inputs if i.name == "B" and i.type == "RGBA"))
    links.new(next(o for o in mul.outputs if o.type == "RGBA"), bsdf.inputs["Base Color"])
    links.new(tex.outputs["Alpha"], clip.inputs[0])
    links.new(clip.outputs[0], bsdf.inputs["Alpha"])
    mat.use_backface_culling = True
    return mat


NETTING = {"base_color": (0.05, 0.055, 0.055), "roughness": 0.8, "alpha": 0.28}   # loop 21: aviary net


def make_netting(name, base_color, roughness, alpha):
    """Semi-transparent dark mesh netting (glTF alphaMode BLEND, double-sided)."""
    mat = make_principled(name, base_color, roughness)
    mat.node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value = alpha
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        try:
            mat.blend_method = "BLEND"
        except (TypeError, AttributeError):
            pass
    mat.use_backface_culling = False
    mat.diffuse_color = (*base_color, alpha)
    return mat


def build(data, ctx):
    for key, p in PRESETS.items():
        ctx["materials"][key] = make_principled("mat_" + key, p["base_color"], p["roughness"], p.get("metallic", 0.0))
    ctx["materials"]["terrain"] = make_vertex_colored("mat_terrain", TERRAIN_ATTR)
    ctx["materials"]["foliage_vc"] = make_vertex_colored("mat_foliage_vc", TERRAIN_ATTR, roughness=0.85)
    ctx["materials"]["water_vc"] = make_vertex_colored("mat_water_vc", TERRAIN_ATTR, roughness=WATER_ROUGHNESS)
    ctx["materials"]["netting"] = make_netting("mat_netting", **NETTING)
    return ctx
