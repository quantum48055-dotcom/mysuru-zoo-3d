"""Landmark blocks from data/layout.json "landmarks", one builder per kind. Walking skeleton: the
generic entrance gateway (no logo, no branding) and the founder's bust on its plinth. Each landmark
is one object named by its layout id, origin at its layout pos. Other kinds arrive in P1."""
import bmesh

from meshkit import bmesh_object, box, cone


def gate(lm, mats):
    """Gateway on the west edge: span (24 m) runs north-south, depth (8 m) east-west, height 9 m.
    Two piers with caps, a lintel over a 14 m opening, and short boundary-wall stubs either side."""
    span, depth = lm["size"]
    h = lm["height"]
    hs, hd = span / 2, depth / 2
    pier = 5.0
    inner = hs - pier                     # half-width of the opening
    bm = bmesh.new()
    for ya, yb in ((inner, hs), (-hs, -inner)):                                   # north, south piers
        box(bm, -hd, ya, 0.0, hd, yb, h - 0.6)
        box(bm, -hd - 0.4, ya - 0.3, h - 0.6, hd + 0.4, yb + 0.3, h)              # pier caps
    for ya, yb in ((hs - 0.5, hs + 16.0), (-hs - 16.0, -hs + 0.5)):               # boundary-wall stubs
        box(bm, -0.35, ya, 0.0, 0.35, yb, 2.4)
    box(bm, -hd + 0.5, -inner - 0.2, h - 2.8, hd - 0.5, inner + 0.2, h - 0.75)    # lintel
    return bmesh_object(lm["id"], bm, [mats["stone"]], lm["pos"], lm["zone"], lm["id"])


def monument(lm, mats):
    """Stepped stone plinth with a stylized bronze bust facing west (toward the gate)."""
    w = lm["size"][0]
    h = lm["height"]
    bm = bmesh.new()
    box(bm, -w / 2, -w / 2, 0.0, w / 2, w / 2, 0.35)
    box(bm, -w / 2 + 0.5, -w / 2 + 0.5, 0.35, w / 2 - 0.5, w / 2 - 0.5, h - 1.25)
    box(bm, -w / 2 + 0.3, -w / 2 + 0.3, h - 1.25, w / 2 - 0.3, w / 2 - 0.3, h - 1.1)
    top = h - 1.1
    # Low-poly faceted bust built from frustums (stylized; P2/P3 may refine it).
    cone(bm, 0.0, 0.0, top, top + 0.42, 0.42, 0.30, segments=8, mat_index=1)          # chest + shoulders
    cone(bm, 0.0, 0.0, top + 0.42, top + 0.6, 0.30, 0.11, segments=8, mat_index=1)    # shoulder slope
    cone(bm, 0.0, 0.0, top + 0.58, top + 0.74, 0.11, 0.10, segments=8, mat_index=1)   # neck
    cone(bm, 0.0, 0.0, top + 0.72, top + 0.92, 0.16, 0.20, segments=8, mat_index=1)   # jaw to temples
    cone(bm, 0.0, 0.0, top + 0.92, top + 1.1, 0.20, 0.08, segments=8, mat_index=1)    # crown
    return bmesh_object(lm["id"], bm, [mats["stone"], mats["bronze"]], lm["pos"], lm["zone"], lm["id"])


BUILDERS = {"gate": gate, "monument": monument}


def build(data, ctx):
    for lm in data["layout"]["landmarks"]:
        fn = BUILDERS.get(lm.get("kind"))
        if fn and lm.get("zone") in ctx["zones"]:
            ctx["objects"].append(fn(lm, ctx["materials"]))
    return ctx
