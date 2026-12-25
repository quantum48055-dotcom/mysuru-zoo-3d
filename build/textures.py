"""Seeded, tileable detail textures (loop 31): albedo multipliers and tangent-space normal maps drawn with
numpy, no external images. Each is multiplied with the per-corner "Col" colour, so one tile serves every tint.

TILES[name] = {"size_m", "px", "mean"}: metres covered by one tile and the mean linear albedo, which
bake.py divides out so adding detail does not darken the scene.
"""
import bpy
import numpy as np

PX = 512


def periodic_noise(rng, px, beta, lo=1.0, hi=None):
    """Tileable noise by filtering white noise in frequency space (power ~ f^-beta between lo and hi cycles per tile)."""
    f = np.fft.fftfreq(px) * px
    r = np.hypot(*np.meshgrid(f, f))
    amp = np.where((r >= lo) & (r <= (hi or px)), np.maximum(r, 1e-6) ** (-beta / 2), 0.0)
    n = np.fft.ifft2(np.fft.fft2(rng.standard_normal((px, px))) * amp).real
    return n / n.std()


def strokes(rng, px, count, length, width, lean):
    """Height and stroke-value fields of `count` short tapered strokes (grass blades, twigs), wrapped at the edges."""
    height, value = np.zeros((px, px)), np.full((px, px), 0.5)
    x, y = rng.uniform(0, px, count), rng.uniform(0, px, count)
    ang, ln = rng.uniform(0, 2 * np.pi, count), rng.uniform(*length, count)
    val, top = rng.uniform(0, 1, count), rng.uniform(0.45, 1.0, count)
    steps = int(max(length) * 1.6)
    for k in range(steps):
        t = k / (steps - 1)
        bend = ang + lean * t * (val - 0.5)
        for off in np.arange(-width, width + 0.1, 0.8):
            ix = np.floor(x + ln * t * np.cos(bend) - off * (1 - t) * np.sin(bend)).astype(int) % px
            iy = np.floor(y + ln * t * np.sin(bend) + off * (1 - t) * np.cos(bend)).astype(int) % px
            h = top * (0.35 + 0.65 * t) * (1 - 0.35 * abs(off) / max(width, 1))
            order = np.argsort(h, kind="stable")
            ix, iy, h, v = ix[order], iy[order], h[order], val[order]
            win = h > height[iy, ix]
            height[iy[win], ix[win]], value[iy[win], ix[win]] = h[win], v[win]
    return height, value


def normal_map(height, strength):
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.dstack([-gx, -gy, np.ones_like(gx)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def turf(rng):
    """Lawn, 12 m and 1024 px (loop 46): overlapping blades over dark thatch, with crisp-edged patches that also read from
    the air: straw where it is dry, dark clover, and small bare spots."""
    px = 1024
    h, v = strokes(rng, px, 95000, (5, 14), 0.9, 2.4)
    big, mid = periodic_noise(rng, px, 1.9, 3.0, 40.0), periodic_noise(rng, px, 1.7, 5.0, 60.0)
    fine = periodic_noise(rng, px, 0.8, 30.0, 200.0)

    def patch(n, edge, soft):
        return np.clip((n + 0.22 * fine - edge) / soft, 0, 1)
    straw, clover, bare = patch(big, 0.5, 0.6), patch(-mid, 0.75, 0.35), patch(mid, 2.15, 0.4) * 0.8
    lum = 0.26 + 0.50 * h + 0.20 * (v - 0.5) + 0.02 * fine
    dry = np.clip(straw + np.clip((v - 0.80) * 5.0, 0, 1) * 0.45, 0, 1)
    rgb = np.dstack([lum * (0.90 + 0.62 * dry), lum * (0.98 + 0.12 * dry), lum * (0.84 - 0.06 * dry)])
    rgb *= (1.0 - 0.40 * clover * (1 - straw))[..., None]
    soil_rgb = np.dstack([0.78 + 0.05 * fine, 0.60 + 0.04 * fine, 0.44 + 0.03 * fine])
    rgb = rgb * (1 - bare[..., None]) + soil_rgb * bare[..., None]
    return rgb, normal_map(h * (1 - 0.8 * bare) + 0.10 * mid, 1.5)


def soil(rng):
    """Trodden earth: fractal grain, small stones, faint cracks and a few straws."""
    grain, lumps = periodic_noise(rng, PX, 1.0, 6.0, 200.0), periodic_noise(rng, PX, 1.8, 5.0, 40.0)
    stones = np.clip(periodic_noise(rng, PX, 0.6, 14.0, 34.0) - 1.75, 0, 1)
    crack = np.exp(-(periodic_noise(rng, PX, 2.0, 5.0, 24.0) / 0.05) ** 2)
    straw_h, _ = strokes(rng, PX, 420, (10, 24), 0.4, 0.6)
    lum = 0.60 + 0.055 * grain + 0.06 * lumps + 0.22 * stones - 0.10 * crack + 0.16 * (straw_h > 0)
    rgb = np.dstack([lum, lum * (0.985 + 0.02 * stones), lum * (0.95 + 0.05 * stones)])
    return rgb, normal_map(0.10 * grain + 0.22 * lumps + 0.9 * stones - 0.22 * crack, 0.9)


def masonry(rng):
    """Dressed stone in running bond, 6 courses of 3 blocks: tone per block, rounded edges, dark joints, tooling grain."""
    courses, per = 6, 3
    y, x = np.meshgrid(np.arange(PX) / PX * courses, np.arange(PX) / PX * per, indexing="ij")
    row = np.floor(y).astype(int)
    x = (x + 0.5 * (row % 2)) % per
    col = np.floor(x).astype(int)
    wob = 0.012 * periodic_noise(rng, PX, 1.6, 6.0, 60.0)                  # hand-cut edges
    edge = np.minimum(np.minimum(x - col, 1 + col - x) * 2.0, np.minimum(y - row, 1 + row - y)) + wob   # block is 2:1
    joint, round_ = np.clip(1 - edge / 0.035, 0, 1), np.clip(edge / 0.10, 0, 1) ** 0.5
    tone = rng.uniform(-0.085, 0.085, (courses, per))[row, col]
    warm = rng.uniform(-0.03, 0.03, (courses, per))[row, col]
    grain, stain = periodic_noise(rng, PX, 0.7, 20.0, 240.0), periodic_noise(rng, PX, 2.0, 3.0, 30.0)
    pits = np.clip(periodic_noise(rng, PX, 0.8, 30.0, 90.0) - 1.9, 0, 1)
    lum = 0.66 + tone + 0.022 * grain + 0.035 * stain - 0.10 * pits - 0.30 * joint
    rgb = np.dstack([lum * (1 + warm), lum, lum * (1 - warm)])
    return rgb, normal_map(1.6 * round_ + 0.05 * grain - 0.4 * pits, 0.8)


def hide(rng):
    """Animal skin, tinted by the vertex colour: folded wrinkles, pores and dusty blotches."""
    a, b = periodic_noise(rng, PX, 1.7, 5.0, 40.0), periodic_noise(rng, PX, 1.7, 5.0, 40.0)
    fold = np.exp(-(a / 0.09) ** 2) + 0.8 * np.exp(-(b / 0.08) ** 2)              # thin lines where the noise crosses zero
    pores, dust = periodic_noise(rng, PX, 0.5, 60.0, 240.0), periodic_noise(rng, PX, 2.0, 3.0, 20.0)
    lum = 0.66 - 0.085 * np.clip(fold, 0, 1) + 0.02 * pores + 0.018 * dust
    rgb = np.dstack([lum * (1.0 + 0.02 * np.clip(dust, -1, 1)), lum, lum * (1.0 - 0.02 * np.clip(dust, -1, 1))])
    return rgb, normal_map(-1.1 * np.clip(fold, 0, 1) + 0.10 * pores + 0.15 * a, 0.45)


def ripple(rng):
    """Small wind ripples for every water surface: only the normal map is used."""
    h = 0.6 * periodic_noise(rng, PX, 1.6, 6.0, 40.0) + 0.4 * periodic_noise(rng, PX, 1.4, 14.0, 90.0)
    return np.ones((PX, PX, 3)), normal_map(h, 0.45)


def make_ripple(seed):
    return image("tex_ripple_n", ripple(np.random.default_rng([seed, 78]))[1], False)


TILES = {"hide": {"make": hide, "size_m": 1.0}, "masonry": {"make": masonry, "size_m": 2.4}, "turf": {"make": turf, "size_m": 12.0}, "soil": {"make": soil, "size_m": 4.4}}


def draw_leaf(rgba, depth, cx, cy, ang, length, width, value, z, box, rib=0.18):
    """Rasterise one pointed leaf (root at cx, cy) into rgba within box (x0, y0, x1, y1); higher z wins."""
    dx, dy = np.cos(ang), np.sin(ang)
    x0, x1 = sorted((cx, cx + dx * length))
    y0, y1 = sorted((cy, cy + dy * length))
    i0, i1 = max(box[0], int(x0 - width)), min(box[2], int(x1 + width) + 1)
    j0, j1 = max(box[1], int(y0 - width)), min(box[3], int(y1 + width) + 1)
    if i1 <= i0 or j1 <= j0:
        return
    xx, yy = np.meshgrid(np.arange(i0, i1) + 0.5 - cx, np.arange(j0, j1) + 0.5 - cy)
    t = (xx * dx + yy * dy) / length
    s = (-xx * dy + yy * dx) / width
    half = np.clip(np.sin(np.pi * np.clip(t, 0, 1) ** 0.75), 0, 1) * 0.5
    d = z + 0.15 * t
    win = (t > 0) & (t < 1) & (np.abs(s) < half) & (d > depth[j0:j1, i0:i1])
    lum = value * (0.80 + 0.30 * t) * (1.0 + rib * np.exp(-(s / 0.05) ** 2)) * np.where(s > 0, 1.06, 0.92)
    px = rgba[j0:j1, i0:i1]
    px[win, 0], px[win, 1], px[win, 2], px[win, 3] = (lum * 0.98)[win], lum[win], (lum * 0.80)[win], 1.0
    depth[j0:j1, i0:i1][win] = d[win]


def leaf_atlas(rng):
    """1024 px atlas, row 0 at the bottom: broad cluster (top left), fine cluster (top right), hanging narrow
    leaves (bottom left), solid canopy and bark strips (bottom right). RGB is a tint multiplier, A the cut-out."""
    n, h = 1024, 512
    rgba, depth = np.zeros((n, n, 4)), np.full((n, n), -1.0)
    rgba[:, :, 0:3] = (0.45, 0.48, 0.36)           # colour under the cut-out, so mip levels do not go black
    for (bx, by), count, ln, wd in (((0, h), 190, (44, 78), 0.40), ((h, h), 340, (30, 52), 0.38)):
        for k in range(count):
            a, r = rng.uniform(0, 2 * np.pi), 215 * rng.uniform(0, 1) ** 0.62      # loop 44: thinner towards the edge, sky shows through
            length = rng.uniform(*ln)
            lean = a + rng.uniform(-1.1, 1.1)
            draw_leaf(rgba, depth, bx + 256 + r * np.cos(a) * 0.92, by + 256 + r * np.sin(a) * 0.92, lean, min(length, 1.05 * (250 - 0.92 * r) + 18),
                      length * wd, rng.uniform(0.28, 1.0), rng.uniform(0, 1), (bx + 3, by + 3, bx + h - 3, by + h - 3))
    for k in range(260):                              # narrow leaves hang from the top edge downwards
        x, y = rng.uniform(20, h - 20), rng.uniform(150, h - 8)
        length = rng.uniform(60, 120)
        draw_leaf(rgba, depth, x, y, -np.pi / 2 + rng.uniform(-0.45, 0.45), min(length, y - 4), 11, rng.uniform(0.28, 1.0), rng.uniform(0, 1), (3, 3, h - 3, h - 3), 0.3)
    rgba[256:h, h:n] = (0.30, 0.32, 0.22, 1.0)       # solid canopy: packed small leaves over dark gaps
    for k in range(3200):
        draw_leaf(rgba, depth, rng.uniform(h, n), rng.uniform(256, h), rng.uniform(0, 2 * np.pi), rng.uniform(18, 32), 11, rng.uniform(0.22, 0.95), rng.uniform(0, 1), (h, 256, n, h))
    ridges = periodic_noise(rng, 512, 1.2, 4.0, 80.0)
    rows = np.minimum(np.arange(256) // 3, 511)       # stretched upwards: furrowed bark
    bark = 0.62 + 0.15 * ridges[rows, :] + 0.05 * periodic_noise(rng, 512, 0.6, 20.0, 200.0)[:256, :]
    rgba[0:256, h:n] = np.dstack([bark, bark * 0.97, bark * 0.92, np.ones_like(bark)])
    solid = rgba[256:h, h:n, :3].mean(axis=(0, 1))
    return np.clip(rgba, 0, 1), solid


def make_leaf_atlas(seed):
    """(image, mean linear rgb of the leafy parts)."""
    rgba, mean = leaf_atlas(np.random.default_rng([seed, 77]))
    n = rgba.shape[0]
    img = bpy.data.images.new("tex_leaves", n, n, alpha=True)
    px = rgba.astype(np.float32).copy()
    px[:, :, :3] = np.round(to_srgb(rgba[:, :, :3]) * 255) / 255
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img, mean


def to_srgb(lin):
    lin = np.clip(lin, 0.0, 1.0)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.maximum(lin, 1e-9) ** (1 / 2.4) - 0.055)


def image(name, rgb, colour):
    n = rgb.shape[0]
    img = bpy.data.images.new(name, n, n, alpha=False)
    img.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    px = np.ones((n, n, 4), dtype=np.float32)
    px[:, :, :3] = np.round((to_srgb(rgb) if colour else np.clip(rgb, 0, 1)) * 255) / 255
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def make(name, seed):
    """Returns (albedo image, normal image, mean linear albedo rgb, tile size in metres)."""
    spec = TILES[name]
    rng = np.random.default_rng([seed, sum(name.encode())])
    rgb, nrm = spec["make"](rng)
    rgb = np.clip(rgb, 0.0, 1.0)
    return image("tex_" + name, rgb, True), image("tex_" + name + "_n", nrm, False), rgb.mean(axis=(0, 1)), spec["size_m"]
