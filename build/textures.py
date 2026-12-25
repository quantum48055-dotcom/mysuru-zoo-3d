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
    """Short lawn: overlapping blades, dry blades mixed in, darker thatch between, soft clover patches."""
    h, v = strokes(rng, PX, 26000, (7, 19), 1.0, 2.4)
    patch = periodic_noise(rng, PX, 1.6, 5.0, 24.0)   # no slower waves: they would show the tiling
    lum = 0.34 + 0.42 * h + 0.16 * (v - 0.5) + 0.035 * patch
    dry = np.clip((v - 0.80) * 5.0, 0, 1) * 0.5 + np.clip(patch - 1.2, 0, 1) * 0.12
    rgb = np.dstack([lum * (0.92 + 0.42 * dry), lum * (1.0 + 0.02 * dry), lum * (0.86 - 0.10 * dry)])
    return rgb, normal_map(h + 0.10 * patch, 1.1)


def soil(rng):
    """Trodden earth: fractal grain, small stones, faint cracks and a few straws."""
    grain, lumps = periodic_noise(rng, PX, 1.0, 6.0, 200.0), periodic_noise(rng, PX, 1.8, 5.0, 40.0)
    stones = np.clip(periodic_noise(rng, PX, 0.6, 14.0, 34.0) - 1.75, 0, 1)
    crack = np.exp(-(periodic_noise(rng, PX, 2.0, 5.0, 24.0) / 0.05) ** 2)
    straw_h, _ = strokes(rng, PX, 420, (10, 24), 0.4, 0.6)
    lum = 0.60 + 0.055 * grain + 0.06 * lumps + 0.22 * stones - 0.10 * crack + 0.16 * (straw_h > 0)
    rgb = np.dstack([lum, lum * (0.985 + 0.02 * stones), lum * (0.95 + 0.05 * stones)])
    return rgb, normal_map(0.10 * grain + 0.22 * lumps + 0.9 * stones - 0.22 * crack, 0.9)


TILES = {"turf": {"make": turf, "size_m": 4.0}, "soil": {"make": soil, "size_m": 4.4}}


def to_srgb(lin):
    lin = np.clip(lin, 0.0, 1.0)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.maximum(lin, 1e-9) ** (1 / 2.4) - 0.055)


def image(name, rgb, colour):
    img = bpy.data.images.new(name, PX, PX, alpha=False)
    img.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    px = np.ones((PX, PX, 4), dtype=np.float32)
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
