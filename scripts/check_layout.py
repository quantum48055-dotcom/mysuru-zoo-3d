"""Sanity checks for data/layout.json. Functions only.

  python3 scripts/check_layout.py      -> exit 0 if every check passes, prints problems otherwise

Checks: required fields, everything (except kind=backdrop) inside extent_m, enclosures inside
their zone and not overlapping each other or a landmark footprint, polylines (main path, walks,
bridges: any item with "points") never cross an enclosure, every species id exists in
data/species.json, ids unique.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name):
    with open(os.path.join(ROOT, "data", name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def footprint(item):
    x, y = item["pos"]
    if "size" in item:
        w, h = item["size"]
        return [x - w / 2, y - h / 2, x + w / 2, y + h / 2]
    rx, ry = item.get("radii") or [item.get("radius", 0)] * 2
    return [x - rx, y - ry, x + rx, y + ry]


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def inside(a, outer):
    return a[0] >= outer[0] and a[1] >= outer[1] and a[2] <= outer[2] and a[3] <= outer[3]


def segment_hits(p, q, box, steps=200):
    for i in range(steps + 1):
        t = i / steps
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        if box[0] < x < box[2] and box[1] < y < box[3]:
            return True
    return False


def check(layout, species):
    errs = []
    ext = [layout["extent_m"]["x"][0], layout["extent_m"]["y"][0], layout["extent_m"]["x"][1], layout["extent_m"]["y"][1]]
    zones = {z["id"]: z["rect"] for z in layout["zones"]}
    sp_ids = {s["id"] for s in species["species"]}
    ids = [z["id"] for z in layout["zones"]] + [l["id"] for l in layout["landmarks"]] + [e["id"] for e in layout["enclosures"]]
    errs += [f"duplicate id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for item in layout["landmarks"] + layout["enclosures"]:
        errs += [f"{item['id']}: missing {k}" for k in ("id", "confidence", "source") if k not in item]
        if "points" in item:
            errs += [f"{item['id']}: point {p} outside extent" for p in item["points"]
                     if not (ext[0] <= p[0] <= ext[2] and ext[1] <= p[1] <= ext[3])]
            continue
        if item.get("kind") != "backdrop" and not inside(footprint(item), ext):
            errs.append(f"{item['id']}: outside extent_m")
    boxes = {e["id"]: footprint(e) for e in layout["enclosures"]}
    for e in layout["enclosures"]:
        if not inside(boxes[e["id"]], zones.get(e["zone"], [0, 0, 0, 0])):
            errs.append(f"{e['id']}: not inside its zone {e['zone']}")
        errs += [f"{e['id']}: unknown species {s}" for s in e["species"] if s not in sp_ids]
    names = sorted(boxes)
    for i, a in enumerate(names):
        errs += [f"enclosures overlap: {a} / {b}" for b in names[i + 1:] if overlaps(boxes[a], boxes[b])]
        errs += [f"{a} overlaps landmark {l['id']}" for l in layout["landmarks"]
                 if "pos" in l and l.get("kind") not in ("backdrop", "lake") and overlaps(boxes[a], footprint(l))]
    for path in [l for l in layout["landmarks"] if "points" in l]:
        pts = path["points"]
        for p, q in zip(pts, pts[1:]):
            errs += [f"{path['id']} segment {p}->{q} crosses {eid}" for eid, box in boxes.items() if segment_hits(p, q, box)]
    return errs


def main():
    errs = check(load("layout"), load("species"))
    for e in errs:
        print("LAYOUT:", e)
    print(f"layout check: {len(errs)} problem(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
