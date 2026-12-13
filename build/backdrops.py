"""Distant backdrops from data/layout.json landmarks of kind "backdrop": the Chamundi Hills massif
south of the zoo and a low-poly Mysore Palace silhouette to the west-north-west. Both sit outside the
zoo zones, so they are their own chunk (zone "bg") and are always built. Each is one object named by
its layout id, origin at its layout pos. Relief is seeded (layout "seed"), so builds are identical."""
import math
import random

import bmesh

from meshkit import bmesh_object, box, cone

RIM_Z = -2.0            # hill rim sits below the ground plane, so no face is coplanar with it
HILL_ASPECT = 0.6       # massif is longer east-west than north-south (ry = radius * aspect)


def hill_height(x, y, r, peak, waves):
    """Height at local (x, y) with normalised radius r (0 summit, 1 rim): a broad dome plus seeded
    plane waves in world space (ridges and saddles that run across the massif, not radial spokes);
    the relief fades out at the rim so the edge stays sunk below the ground."""
    base = (1.0 - r ** 2.2) ** 2.4
    relief = sum(amp * math.sin(kx * x + ky * y + ph) for kx, ky, amp, ph in waves)
    fade = math.sin(math.pi * 0.5 * min(1.0, (1.0 - r) * 3.0))
    return RIM_Z + (peak - RIM_Z) * max(0.0, base * (1.0 + relief * fade))


def chamundi(lm, mats, seed):
    """Polar grid (rings x segments) over an ellipse of the layout radius; summit at the centre."""
    rx = lm["radius"]
    ry = rx * HILL_ASPECT
    peak = lm["height"]
    rng = random.Random(seed * 31 + 7)
    waves = []
    for wavelength, amp in ((1400, 0.16), (900, 0.12), (600, 0.09), (380, 0.06), (240, 0.04), (160, 0.025)):
        th = rng.uniform(0.0, math.pi)
        k = 2 * math.pi / wavelength
        waves.append((k * math.cos(th), k * math.sin(th), amp, rng.uniform(0.0, 2 * math.pi)))
    rings, segs = 22, 96
    bm = bmesh.new()
    top = bm.verts.new((0.0, 0.0, hill_height(0.0, 0.0, 0.0, peak, waves)))
    grid = []
    for i in range(1, rings + 1):
        r = i / rings
        row = []
        for j in range(segs):
            a = 2 * math.pi * j / segs
            x, y = rx * r * math.cos(a), ry * r * math.sin(a)
            row.append(bm.verts.new((x, y, hill_height(x, y, r, peak, waves))))
        grid.append(row)
    for j in range(segs):
        bm.faces.new((top, grid[0][j], grid[0][(j + 1) % segs]))
    for i in range(rings - 1):
        a_row, b_row = grid[i], grid[i + 1]
        for j in range(segs):
            k = (j + 1) % segs
            bm.faces.new((a_row[j], b_row[j], b_row[k], a_row[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bmesh_object(lm["id"], bm, [mats["hill"]], lm["pos"], "bg", lm["id"], smooth=True)


def onion(bm, x, y, z, r, h, mat_index):
    """Faceted onion dome from frustums: drum, bulge, taper and a finial; total height h."""
    cone(bm, x, y, z, z + h * 0.18, r * 0.8, r * 0.8, segments=8)                           # drum
    cone(bm, x, y, z + h * 0.18, z + h * 0.42, r * 0.8, r, segments=8, mat_index=mat_index)
    cone(bm, x, y, z + h * 0.42, z + h * 0.72, r, r * 0.45, segments=8, mat_index=mat_index)
    cone(bm, x, y, z + h * 0.72, z + h * 0.9, r * 0.45, r * 0.08, segments=8, mat_index=mat_index)
    cone(bm, x, y, z + h * 0.9, z + h, r * 0.06, r * 0.02, segments=6, mat_index=mat_index)  # finial


def palace(lm, mats):
    """Indo-Saracenic block read from 1.5 km: plinth, two storeys (long axis north-south), a central
    tower with a gilded onion dome on the east facade, and four corner towers with small domes."""
    h = lm["height"]
    W, D = 48.0, 76.0                      # east-west, north-south
    bm = bmesh.new()
    box(bm, -W / 2 - 6, -D / 2 - 6, -0.5, W / 2 + 6, D / 2 + 6, 1.5)                           # plinth
    box(bm, -W / 2, -D / 2, 1.5, W / 2, D / 2, 12.0, mat_index=1)                               # ground floor
    box(bm, -W / 2 + 3, -D / 2 + 3, 12.0, W / 2 - 3, D / 2 - 3, 19.0, mat_index=1)              # first floor
    box(bm, -W / 2 + 2.5, -D / 2 + 2.5, 19.0, W / 2 - 2.5, D / 2 - 2.5, 20.2)                   # parapet slab
    box(bm, W / 2 - 2, -12.0, 1.5, W / 2 + 8, 12.0, 15.0, mat_index=1)                          # east porch
    tx = W / 2 - 4
    box(bm, tx - 7, -7.0, 1.5, tx + 7, 7.0, 27.0, mat_index=1)                                  # central tower
    box(bm, tx - 7.6, -7.6, 27.0, tx + 7.6, 7.6, 28.0)
    onion(bm, tx, 0.0, 28.0, 6.4, h - 28.0, 2)                                                  # gilded dome
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * (W / 2 - 3), sy * (D / 2 - 3)
            cone(bm, cx, cy, 1.5, 24.0, 4.2, 4.2, segments=8, mat_index=1)                      # corner tower
            onion(bm, cx, cy, 24.0, 3.6, 8.0, 2)
    return bmesh_object(lm["id"], bm, [mats["stone"], mats["plaster"], mats["gilt"]], lm["pos"], "bg", lm["id"])


def build(data, ctx):
    layout = data["layout"]
    for lm in layout["landmarks"]:
        if lm.get("kind") != "backdrop":
            continue
        if lm["id"] == "lm_chamundi_hills":
            ctx["objects"].append(chamundi(lm, ctx["materials"], ctx["seed"]))
        elif lm["id"] == "lm_mysore_palace":
            ctx["objects"].append(palace(lm, ctx["materials"]))
    return ctx
