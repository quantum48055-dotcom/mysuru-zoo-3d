"""Tiny mesh helpers shared by build steps. Functions only; deterministic (no randomness here).

Parts are added to one bmesh per object so a landmark exports as one mesh (one draw call per material).
Every part is placed in the object's local frame: origin = layout pos at ground level, +X east, +Y north.
"""
import bmesh
import bpy
from mathutils import Matrix


def tag_faces(geom_verts, mat_index):
    faces = {f for v in geom_verts for f in v.link_faces}
    for f in faces:
        f.material_index = mat_index
    return faces


def box(bm, x0, y0, z0, x1, y1, z1, mat_index=0):
    """Axis-aligned box from two corners."""
    m = Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal(
        (x1 - x0, y1 - y0, z1 - z0, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    return tag_faces(res["verts"], mat_index)


def cone(bm, x, y, z0, z1, r0, r1, segments=12, mat_index=0):
    """Frustum standing on z0 (r0 at the bottom, r1 at the top)."""
    m = Matrix.Translation((x, y, (z0 + z1) / 2))
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                                radius1=r0, radius2=r1, depth=z1 - z0, matrix=m)
    return tag_faces(res["verts"], mat_index)


def link_object(name, mesh, location, zone, layout_id=None, smooth=False):
    if smooth:
        if hasattr(mesh, "shade_smooth"):
            mesh.shade_smooth()
        else:
            for p in mesh.polygons:
                p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (location[0], location[1], location[2] if len(location) > 2 else 0.0)
    if zone:
        obj["zone"] = zone
    if layout_id:
        obj["layout_id"] = layout_id
    bpy.context.scene.collection.objects.link(obj)
    return obj


def bmesh_object(name, bm, materials, location, zone, layout_id=None, smooth=False):
    # Triangulate with a fixed rule before export. (Loop 3: a UV sphere made the exporter's triangle
    # order differ between runs; keep parts to boxes and frustums, which export byte-identically.)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="FIXED", ngon_method="EAR_CLIP")
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for mat in materials:
        mesh.materials.append(mat)
    return link_object(name, mesh, location, zone, layout_id, smooth)
