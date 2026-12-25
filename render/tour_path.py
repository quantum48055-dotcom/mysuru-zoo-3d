"""Shared camera spline sampler (Blender side). Mirrors web/tour.js: both read data/tour.json "spline".

Keys are {"t": s, "pos": [x, y, z], "look": [x, y, z], "stop": layout id or null, "label": str or null},
in Blender axes (metres, +Z up). Interpolation is a cubic Hermite spline in time with finite-difference
(Catmull-Rom) tangents and zero velocity at both ends, so Cycles frames and the web tour match.
"""


def tangent(keys, i, field):
    if i == 0 or i == len(keys) - 1:
        return [0.0, 0.0, 0.0]
    a, b = keys[i - 1], keys[i + 1]
    return [(q - p) / (b["t"] - a["t"]) for p, q in zip(a[field], b[field])]


def sample(keys, t, field="pos"):
    """Point of the spline at time t (seconds, clamped to the key range)."""
    t = min(max(t, keys[0]["t"]), keys[-1]["t"])
    i = 0
    while i < len(keys) - 2 and t > keys[i + 1]["t"]:
        i += 1
    a, b = keys[i], keys[i + 1]
    h = b["t"] - a["t"]
    u = (t - a["t"]) / h
    ma, mb = tangent(keys, i, field), tangent(keys, i + 1, field)
    h00, h10 = 2 * u**3 - 3 * u**2 + 1, u**3 - 2 * u**2 + u
    h01, h11 = -2 * u**3 + 3 * u**2, u**3 - u**2
    return [h00 * p + h10 * h * m + h01 * q + h11 * h * n
            for p, m, q, n in zip(a[field], ma, b[field], mb)]


def duration(keys):
    return keys[-1]["t"] - keys[0]["t"]
