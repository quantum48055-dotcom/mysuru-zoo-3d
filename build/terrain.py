"""Terrain. Loop 1: one flat ground per zone (harness smoke test). P1 adds real relief."""
import bpy


def zone_ground(zone, mat):
    x0, y0, x1, y1 = zone["rect"]
    mesh = bpy.data.meshes.new("ground_" + zone["id"])
    verts = [(x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0), (x0, y1, 0.0)]
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("ground_" + zone["id"], mesh)
    obj["zone"] = zone["id"]
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build(data, ctx):
    zones = [z for z in data["layout"]["zones"] if z["id"] in ctx["zones"]]
    ctx["objects"] += [zone_ground(z, ctx["materials"]["ground"]) for z in zones]
    return ctx
