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


def cone(bm, x, y, z0, z1, r0, r1, segments=12, mat_index=0, caps=True):
    """Frustum standing on z0 (r0 at the bottom, r1 at the top); caps=False leaves both ends open
    (for parts whose ends are always hidden, e.g. a trunk buried below and inside a crown)."""
    m = Matrix.Translation((x, y, (z0 + z1) / 2))
    res = bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segments,
                                radius1=r0, radius2=r1, depth=z1 - z0, matrix=m)
    return tag_faces(res["verts"], mat_index)


def box_top(bm, x0, y0, z0, x1, y1, z1, side_index=0, top_index=1):
    """Box whose upward face gets top_index and the rest side_index (e.g. earth pad on stone walls)."""
    faces = box(bm, x0, y0, z0, x1, y1, z1, side_index)
    for f in faces:
        f.normal_update()
        if f.normal.z > 0.9:
            f.material_index = top_index
    return faces


def ring(bm, x0, y0, x1, y1, width, z0, z1, mat_index=0):
    """Rectangular ring of four non-overlapping boxes: outer rect (x0, y0, x1, y1), band width inwards."""
    box(bm, x0, y1 - width, z0, x1, y1, z1, mat_index)                    # north
    box(bm, x0, y0, z0, x1, y0 + width, z1, mat_index)                    # south
    box(bm, x0, y0 + width, z0, x0 + width, y1 - width, z1, mat_index)    # west
    box(bm, x1 - width, y0 + width, z0, x1, y1 - width, z1, mat_index)    # east


def sector(bm, r0, r1, a0, a1, z0, z1, segments=12, mat_index=0):
    """Closed annular sector solid: radii r0..r1, angles a0..a1 (radians, 0 = east), heights z0..z1."""
    import math
    rows = []
    for k in range(segments + 1):
        a = a0 + (a1 - a0) * k / segments
        c, s = math.cos(a), math.sin(a)
        rows.append([bm.verts.new((r * c, r * s, z)) for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))])
    faces = []
    for k in range(segments):
        a, b = rows[k], rows[k + 1]
        for i in range(4):
            j = (i + 1) % 4
            faces.append(bm.faces.new((a[i], a[j], b[j], b[i])))
    faces.append(bm.faces.new(tuple(reversed(rows[0]))))
    faces.append(bm.faces.new(tuple(rows[-1])))
    for f in faces:
        f.material_index = mat_index
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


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
