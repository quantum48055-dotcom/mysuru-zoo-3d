"""Loop 43: walls, windows, doors and tiled hip roofs for the animal houses, visitor buildings and kiosks.

Everything is vertex coloured (material "terrain", folded to "solid" by bake.py), so a dressed house costs no
extra draw call. Coordinates are object-local metres; no randomness beyond the seeded tone per roof course.
"""
import random
import zlib

PLASTER, STAIN = (0.70, 0.63, 0.50), (0.42, 0.34, 0.24)
PLINTH, TRIM = (0.30, 0.205, 0.15), (0.80, 0.74, 0.62)
GLASS, TIMBER = (0.035, 0.045, 0.05), (0.17, 0.095, 0.045)
TILE, RIDGE = (0.42, 0.135, 0.07), (0.30, 0.095, 0.05)


def quad(bm, col, pts, colours, mat):
    """Quad or triangle with its own vertices (hard edges); colours: one tuple, or one per corner."""
    vs = [bm.verts.new(p) for p in pts]
    many = isinstance(colours[0], tuple)
    for i, v in enumerate(vs):
        v[col] = (*(colours[i] if many else colours), 1.0)
    f = bm.faces.new(vs)
    f.material_index = mat
    return f


def block(bm, col, x0, y0, z0, x1, y1, z1, colour, mat, low=None):
    """Box without a bottom face; low = colour at the foot of the walls (rain splash)."""
    c, d = colour, low or colour
    for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        quad(bm, col, [(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], [d, d, c, c], mat)
    quad(bm, col, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], c, mat)


def on_wall(bm, col, side, rect, a, b, z0, z1, out, colour, mat):
    """Block of thickness out on one wall (n, s, e, w) of rect, from a to b along that wall."""
    x0, y0, x1, y1 = rect
    if side in "sn":
        y = y0 if side == "s" else y1
        block(bm, col, a, y - out if side == "s" else y, z0, b, y if side == "s" else y + out, z1, colour, mat)
    else:
        x = x0 if side == "w" else x1
        block(bm, col, x - out if side == "w" else x, a, z0, x if side == "w" else x + out, b, z1, colour, mat)


def hip_roof(bm, col, x0, y0, x1, y1, z, pitch, mat, seed="roof", course=0.55):
    """Hip roof in stepped tile courses over the eave rectangle; returns its top height."""
    rng = random.Random(zlib.crc32(seed.encode()))
    half = min(x1 - x0, y1 - y0) / 2
    n = max(3, round(half / course))
    block(bm, col, x0, y0, z - 0.14, x1, y1, z, TIMBER, mat)              # eave board
    quad(bm, col, [(x0, y1, z - 0.14), (x1, y1, z - 0.14), (x1, y0, z - 0.14), (x0, y0, z - 0.14)], TIMBER, mat)
    for i in range(n):
        a, b = half * i / n, half * (i + 1) / n
        za, zb = z + pitch * a + (0.05 if i else 0.02), z + pitch * b
        lo = [(x0 + a, y0 + a, za), (x1 - a, y0 + a, za), (x1 - a, y1 - a, za), (x0 + a, y1 - a, za)]
        hi = [(x0 + b, y0 + b, zb), (x1 - b, y0 + b, zb), (x1 - b, y1 - b, zb), (x0 + b, y1 - b, zb)]
        for k in range(4):
            j = (k + 1) % 4
            t = rng.uniform(0.82, 1.18)
            edge, body = tuple(v * t * 0.72 for v in TILE), tuple(min(1.0, v * t * 1.08) for v in TILE)
            short = sum((p - q) ** 2 for p, q in zip(hi[k], hi[j])) < 1e-6
            pts = [lo[k], lo[j], hi[j]] + ([] if short else [hi[k]])
            quad(bm, col, pts, [edge, edge, body, body][:len(pts)], mat)
            if i:                                                         # the tile edge's front, so no sky shows between courses
                quad(bm, col, [(*lo[k][:2], z + pitch * a), (*lo[j][:2], z + pitch * a), lo[j], lo[k]], RIDGE, mat)
    top = z + pitch * half
    if abs((x1 - x0) - (y1 - y0)) > 0.4:                                  # ridge cap
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = max(0.12, (x1 - x0) / 2 - half), max(0.12, (y1 - y0) / 2 - half)
        block(bm, col, cx - rx, cy - ry, top - 0.06, cx + rx, cy + ry, top + 0.09, RIDGE, mat)
    return top


def house(bm, col, rect, z, h, over, mat, doors="s", seed="house", pitch=0.42, bars=False, door=(1.5, 2.2)):
    """Plastered house on a plinth: windows on every wall, a framed door on each side named in doors, hip roof."""
    x0, y0, x1, y1 = rect
    block(bm, col, x0, y0, z, x1, y1, z + h, PLASTER, mat, low=STAIN)
    block(bm, col, x0 - 0.12, y0 - 0.12, z - 0.05, x1 + 0.12, y1 + 0.12, z + 0.42, PLINTH, mat)
    sill = h * 0.55 if h > 5.0 else min(1.35, h * 0.42)
    head = min(sill + 1.15, h - 0.5)
    for side in "snew":
        a, b = (x0, x1) if side in "sn" else (y0, y1)
        dw, dh = door
        n = max(1, int((b - a) / 3.0))
        slots = [a + (b - a) * (k + 0.5) / n for k in range(n)]
        hole = None
        if side in doors:
            hole = slots.pop(len(slots) // 2)
            on_wall(bm, col, side, rect, hole - dw / 2 - 0.14, hole + dw / 2 + 0.14, z + 0.02, z + dh + 0.16, 0.13, TRIM, mat)
            on_wall(bm, col, side, rect, hole - dw / 2, hole + dw / 2, z + 0.02, z + dh, 0.16, TIMBER, mat)
        for c in slots:
            on_wall(bm, col, side, rect, c - 0.62, c + 0.62, z + sill - 0.1, z + head + 0.1, 0.05, TRIM, mat)
            on_wall(bm, col, side, rect, c - 0.5, c + 0.5, z + sill, z + head, 0.065, GLASS, mat)
            for d in ((-0.25, 0.0, 0.25) if bars else (0.0,)):
                on_wall(bm, col, side, rect, c + d - 0.03, c + d + 0.03, z + sill, z + head, 0.09, TRIM if not bars else TIMBER, mat)
    return hip_roof(bm, col, x0 - over, y0 - over, x1 + over, y1 + over, z + h + 0.14, pitch, mat, seed)
