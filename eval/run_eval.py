"""Evaluator harness: build -> publish -> previews -> gates -> automatic sub-scores -> metrics.json.

Run:  python3 eval/run_eval.py [--loop N] [--skip-build] [--skip-previews] [--judge judge.json]

Gates (any fail -> score 0): G1 clean headless build, G2 viewer loads with zero console
errors, G3 web budget. Layout fidelity and visual quality need a judge (separate Evaluator
agent); pass its JSON with --judge {"layout_fidelity": n, "visual_quality": n, "notes": [...]}.
Without a judge those two categories score 0 ("unsure -> score lower").
Functions only. Writes state/previews/latest/metrics.json.
"""
import argparse
import concurrent.futures
import hashlib
import http.server
import json
import os
import re
import shutil
import socketserver
import struct
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LATEST = os.path.join(ROOT, "state", "previews", "latest")
SMOKE_RUNS = ["", "phone"]   # viewer query strings exercised by eval/smoke.mjs
BUDGET = {"initial_mb": 10, "total_mb": 25, "draw_calls": 150, "tris": 1_500_000, "mobile_tris": 400_000}


def bpy_python():
    for cand in (os.environ.get("BPY_PYTHON"), os.path.join(ROOT, ".venv", "bin", "python")):
        if cand and os.path.exists(cand):
            return [cand]
    blender = shutil.which("blender") or os.path.join(ROOT, "tools", "blender", "blender")
    if os.path.exists(blender):
        return [blender, "-b", "--factory-startup", "-P"]
    return [sys.executable]


def run_bpy(script, args, log_path):
    cmd = bpy_python()
    cmd = cmd + [script] + (["--"] if cmd[-1] == "-P" else []) + args
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    log = proc.stdout + proc.stderr
    with open(log_path, "w", encoding="utf-8") as f:
        f.write(log)
    ok = proc.returncode == 0 and "Traceback" not in log
    return ok, log, round(time.time() - t0, 2)


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def glb_stats(path):
    """Triangles and primitive count straight from the GLB JSON chunk (no browser needed)."""
    with open(path, "rb") as f:
        data = f.read()
    length = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20:20 + length])
    tris, prims = 0, 0
    acc = gltf.get("accessors", [])
    # loop 26: count per node, not per mesh (dedup shares meshes between nodes; each node still draws)
    for node in (n for n in gltf.get("nodes", []) if "mesh" in n):
        mesh = gltf["meshes"][node["mesh"]]
        inst = node.get("extensions", {}).get("EXT_mesh_gpu_instancing", {}).get("attributes", {})   # loop 32
        copies = acc[inst["TRANSLATION"]]["count"] if inst else 1
        for p in mesh["primitives"]:
            prims += 1
            if p.get("mode", 4) != 4:
                continue
            idx = p.get("indices")
            count = acc[idx]["count"] if idx is not None else acc[p["attributes"]["POSITION"]]["count"]
            tris += count // 3 * copies
    names = [n.get("name", "") for n in gltf.get("nodes", [])]
    # glTF is +Y up: Blender (x, y) on the ground = (t[0], -t[2])
    ground_xy = {n.get("name", ""): (n.get("translation", [0, 0, 0])[0], -n.get("translation", [0, 0, 0])[2])
                 for n in gltf.get("nodes", [])}
    return {"tris": tris, "primitives": prims, "node_names": names, "ground_xy": ground_xy,
            "animations": len(gltf.get("animations", []))}


def dir_mb(path):
    total = 0
    for base, _, files in os.walk(path):
        total += sum(os.path.getsize(os.path.join(base, f)) for f in files)
    return total / 1e6


def initial_load_mb(web):
    config = json.load(open(os.path.join(web, "config.json"), encoding="utf-8"))
    files = ["index.html", "config.json"] + [f for f in os.listdir(web) if f.endswith((".js", ".css"))] + [ config["scene"]["glb"]]
    files += list(config["data"].values())
    files.append(json.load(open(os.path.join(web, "data", "sky.json"), encoding="utf-8"))["morning"]["url"])
    for base, _, names in os.walk(os.path.join(web, "vendor")):
        files += [os.path.relpath(os.path.join(base, n), web) for n in names if n.endswith(".js")]
    return sum(os.path.getsize(os.path.join(web, f)) for f in files if os.path.exists(os.path.join(web, f))) / 1e6


def serve(root):
    handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=root, **k)  # noqa: E731
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def browser_capture(n_cams):
    script = os.path.join(ROOT, "eval", "capture.mjs")
    httpd = serve(ROOT)
    url = f"http://127.0.0.1:{httpd.server_address[1]}/web/index.html?probe"
    try:
        proc = subprocess.run(["node", script, url, LATEST, str(n_cams)], cwd=ROOT,
                              capture_output=True, text=True, timeout=240)
    finally:
        httpd.shutdown()
    lines = [l for l in proc.stdout.splitlines() if l.startswith("{")]
    if not lines:
        return {"ok": False, "console_errors": [], "error": (proc.stderr or proc.stdout)[-800:]}
    return json.loads(lines[-1])


def static_viewer_check():
    """Fallback for G2 when no headless Chromium exists: syntax + every referenced file resolves."""
    errors = []
    web = os.path.join(ROOT, "web")
    for js in ["web/" + f for f in sorted(os.listdir(web)) if f.endswith(".js")] + ["eval/probe.js"]:
        p = subprocess.run(["node", "--check", js], cwd=ROOT, capture_output=True, text=True)
        if p.returncode:
            errors.append(p.stderr.strip()[-300:])
    html = open(os.path.join(web, "index.html"), encoding="utf-8").read()
    imap = json.loads(re.search(r'<script type="importmap">(.*?)</script>', html, re.S).group(1))
    for target in imap["imports"].values():
        if not os.path.exists(os.path.join(web, target)):
            errors.append(f"importmap target missing: {target}")
    config = json.load(open(os.path.join(web, "config.json"), encoding="utf-8"))
    for rel in [v["glb"] for v in config["lod"].values() if isinstance(v, dict)] + list(config["data"].values()) + list(config["panos"].values()):
        if not os.path.exists(os.path.join(web, rel)):
            errors.append(f"config reference missing: {rel}")
    tool = os.path.join(ROOT, "node_modules", ".bin", "gltf-transform")
    tool = tool if os.path.exists(tool) else shutil.which("gltf-transform")
    if tool:
        p = subprocess.run([tool, "validate", os.path.join(web, config["scene"]["glb"])],
                           capture_output=True, text=True)
        if p.returncode or re.search(r"\b[1-9]\d* errors?\b", p.stdout + p.stderr, re.I):
            errors.append("glTF validator reported errors")
    smoke = viewer_smoke()
    errors += smoke["errors"]
    return {"ok": not errors, "console_errors": errors, "mode": "static+smoke", "smoke": smoke}


def viewer_smoke():
    """Runs the real viewer code in Node (jsdom page, stub WebGL): features, draw calls, triangles. No pixels."""
    out = []
    for query in SMOKE_RUNS:
        p = subprocess.run(["node", "eval/smoke.mjs", query], cwd=ROOT, capture_output=True, text=True, timeout=120)
        lines = [l for l in p.stdout.splitlines() if l.startswith("{")]
        out.append(json.loads(lines[-1]) if lines else {"errors": ["smoke: no output " + p.stderr[-300:]], "checks": {}, "views": []})
    return {"errors": [e for r in out for e in r["errors"]], "checks": {k: v for r in out for k, v in r["checks"].items()},
            "views": [dict(x, query=r.get("query", "")) for r in out for x in r["views"]]}


def chromium_available():
    probe = ("import('playwright').then(p=>{const fs=require('fs');"
             "process.exit(fs.existsSync(p.chromium.executablePath())?0:1)}).catch(()=>process.exit(1))")
    return subprocess.run(["node", "-e", probe], cwd=ROOT, capture_output=True).returncode == 0


def code_health():
    pts, notes = 0, []
    py = []
    for base, _, files in os.walk(ROOT):
        if any(s in base for s in ("node_modules", ".venv", "tools", ".git", "out")):
            continue
        py += [os.path.join(base, f) for f in files if f.endswith(".py")]
    classes = [os.path.relpath(f, ROOT) for f in py if re.search(r"^\s*class\s", open(f, encoding="utf-8").read(), re.M)]
    if classes:
        notes.append(f"classes found in {classes}")
    else:
        pts += 4
    try:
        for n in ("layout", "tour", "lighting", "species"):
            json.load(open(os.path.join(ROOT, "data", n + ".json"), encoding="utf-8"))
        pts += 3
    except Exception as e:  # noqa: BLE001
        notes.append(f"data json invalid: {e}")
    docs_ok = all(os.path.exists(os.path.join(ROOT, d)) and os.path.getsize(os.path.join(ROOT, d)) > 200
                  for d in ("README.md", "ASSETS.md"))
    if docs_ok and "OpenStreetMap" in open(os.path.join(ROOT, "README.md"), encoding="utf-8").read():
        pts += 4
    else:
        notes.append("README.md / ASSETS.md missing, short, or no OSM credit")
    return pts, notes


def web_experience(capture, layout, tour, config):
    pts, notes = 0, []
    load_ms = (capture.get("metrics") or {}).get("load_ms")
    if load_ms is not None and load_ms <= 3000:
        pts += 5
    else:
        notes.append("load time not measured in a browser" if load_ms is None else f"load {load_ms} ms > 3000")
    # loop 26: a feature scores only when its data exists AND its smoke (or browser) checks pass
    smoke = (capture.get("smoke") or {}).get("checks", {})
    works = lambda word: all(v for k, v in smoke.items() if word in k)  # noqa: E731
    checks = [("tour", bool(tour.get("spline"))), ("hotspots", any(e.get("hotspot") for e in layout.get("enclosures", []))),
              ("panos", bool(config.get("panos"))), ("lod", bool(config.get("lod")))]
    for name, ok in checks:
        ok = ok and works({"tour": "tour", "hotspots": "hotspot", "panos": "pano", "lod": "LOD"}[name])
        pts += 5 if ok else 0
        if not ok:
            notes.append(f"no working {name} yet")
    return pts, notes


def layout_auto(layout, ground_xy, tol_m=1.0):
    """A layout id counts once a GLB node of that name sits within tol_m of its layout pos."""
    items = layout.get("landmarks", []) + layout.get("enclosures", [])
    if not items:
        return 0, ["no landmarks or enclosures defined in data/layout.json"]
    placed, misplaced = [], []
    for it in items:
        xy = ground_xy.get(it["id"])
        if xy is None:
            continue
        if "pos" not in it or abs(xy[0] - it["pos"][0]) <= tol_m and abs(xy[1] - it["pos"][1]) <= tol_m:
            placed.append(it["id"])
        else:
            misplaced.append(it["id"])
    missing = sorted({it["id"] for it in items} - set(placed) - set(misplaced))
    notes = [f"placed per layout.json: {sorted(placed)}"] if placed else []
    notes += [f"in GLB but off its layout pos: {misplaced}"] if misplaced else []
    notes += [f"missing in GLB: {missing}"] if missing else []
    return round(30 * len(placed) / len(items)), notes


def run_previews(raw, jobs=3):
    """Previews in a few parallel processes: import and denoise are single-threaded, so the views overlap well."""
    t0 = time.time()
    stamp = os.path.join(LATEST, "inputs.sha256")   # same bytes in -> same pixels out, so an unchanged scene is not re-rendered
    key = "".join(sha256(f) for f in [raw] + [os.path.join(ROOT, p) for p in ("render/preview.py", "data/lighting.json", "data/tour.json")])
    if os.path.exists(stamp) and open(stamp, encoding="utf-8").read() == key:
        return True, 0.0
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        res = list(pool.map(lambda k: run_bpy("render/preview.py", ["--glb", raw, "--outdir", LATEST, "--part", f"{k}/{jobs}"],
                                              os.path.join(ROOT, "out", f"preview_{k}.log")), range(jobs)))
    ok = all(r[0] for r in res)
    if ok:
        with open(stamp, "w", encoding="utf-8") as f:
            f.write(key)
    return ok, round(time.time() - t0, 2)


def run_builds(raw, alt):
    """The build, its determinism twin and the phone (lite) build side by side."""
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        c = pool.submit(run_bpy, "build/build_scene.py", ["--lite", "--out", raw.replace(".glb", "_lite.glb")], os.path.join(ROOT, "out", "build_lite.log"))
        a = pool.submit(run_bpy, "build/build_scene.py", ["--out", raw], os.path.join(ROOT, "out", "build.log"))
        b = pool.submit(run_bpy, "build/build_scene.py", ["--out", alt], os.path.join(ROOT, "out", "build_check.log")) if alt else None
        ok, log, secs = a.result()
        return (ok and c.result()[0], log, secs), (b.result() if b else None)


def rescore(judge_path):
    path = os.path.join(LATEST, "metrics.json")
    m, judge = json.load(open(path, encoding="utf-8")), json.load(open(judge_path, encoding="utf-8"))
    for key in ("layout_fidelity", "visual_quality"):
        m["scores"][key] = judge.get(key, m["scores"][key])
    m["notes"] += judge.get("notes", [])
    m["judged"], m["score"] = True, sum(m["scores"].values()) if m["gates_pass"] else 0
    with open(path, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2)
    print(json.dumps({"score": m["score"], "gates": m["gates"], "scores": m["scores"]}))
    return 0 if m["gates_pass"] else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--loop", type=int, default=0)
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--skip-previews", action="store_true")
    ap.add_argument("--no-determinism", action="store_true")
    ap.add_argument("--judge", default="")
    ap.add_argument("--rescore", action="store_true", help="apply --judge to the latest metrics.json without rebuilding")
    args = ap.parse_args()
    if args.rescore:
        return rescore(args.judge)
    os.makedirs(LATEST, exist_ok=True)
    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    raw = os.path.join(ROOT, "out", "zoo_raw.glb")
    m = {"loop": args.loop, "gates": {}, "scores": {}, "notes": []}

    g1, build_s = True, None
    if not args.skip_build:
        alt = "" if args.no_determinism else os.path.join(ROOT, "out", "zoo_raw_check.glb")
        (g1, log, build_s), twin = run_builds(raw, alt)
        rep = re.search(r"BUILD_REPORT (\{.*\})", log)
        m["build"] = json.loads(rep.group(1)) if rep else None
        if g1 and not args.no_determinism:
            m["deterministic"] = twin[0] and sha256(alt) == sha256(raw)
    if g1:
        p = subprocess.run([sys.executable, "scripts/publish_web.py", "--glb", raw], cwd=ROOT, capture_output=True, text=True)
        g1 = p.returncode == 0
        if not g1:
            m["notes"].append("publish failed: " + (p.stderr or p.stdout)[-400:])
    if g1 and not args.skip_previews:
        ok, prev_s = run_previews(raw)
        m["preview_s"] = prev_s
        if not ok:
            m["notes"].append("preview render failed (see out/preview.log)")
    m["gates"]["G1"] = g1
    m["build_s"] = build_s

    web = os.path.join(ROOT, "web")
    layout = json.load(open(os.path.join(ROOT, "data", "layout.json"), encoding="utf-8"))
    tour = json.load(open(os.path.join(ROOT, "data", "tour.json"), encoding="utf-8"))
    config = json.load(open(os.path.join(web, "config.json"), encoding="utf-8"))
    glb = os.path.join(web, config["scene"]["glb"])
    stats = glb_stats(glb) if os.path.exists(glb) else {"tris": 0, "primitives": 0, "node_names": [], "ground_xy": {}, "animations": 0}

    if chromium_available():
        capture = browser_capture(len(tour["eval_cameras"]))
        capture["mode"] = "browser"
    else:
        capture = static_viewer_check()
        m["notes"].append("G2 checked statically: no headless Chromium on this machine (see state/BLOCKERS.md)")
    m["viewer"] = capture
    m["gates"]["G2"] = bool(capture.get("ok")) and not capture.get("console_errors")

    met = capture.get("metrics") or {}
    views = (capture.get("smoke") or {}).get("views", [])   # loop 26: stub-GL counts after culling, else GLB estimate
    draw_calls = met.get("calls", max([stats["primitives"]] + [v["calls"] for v in views]))
    tris = met.get("triangles", stats["tris"])
    m["web"] = {"glb_mb": round(os.path.getsize(glb) / 1e6, 3) if os.path.exists(glb) else None,
                "initial_mb": round(initial_load_mb(web), 3), "total_mb": round(dir_mb(web), 3),
                "draw_calls": draw_calls, "tris": tris, "draw_calls_source": "browser" if met else "glb-estimate",
                "frame_ms": met.get("frame_ms"), "load_ms": met.get("load_ms")}
    w = m["web"]
    phone = os.path.join(web, config["lod"]["phone"]["glb"])
    w["phone_tris"], w["phone_mb"] = glb_stats(phone)["tris"], round(os.path.getsize(phone) / 1e6, 3)
    m["gates"]["G3"] = (w["phone_tris"] <= BUDGET["mobile_tris"] and w["initial_mb"] <= BUDGET["initial_mb"] and w["total_mb"] <= BUDGET["total_mb"]
                        and draw_calls <= BUDGET["draw_calls"] and tris <= BUDGET["tris"])

    # loop 28: node positions come from the raw GLB (quantisation moves offsets into the web GLB's node matrices)
    ground_xy = glb_stats(raw)["ground_xy"] if os.path.exists(raw) else {}
    lay, lay_notes = layout_auto(layout, {k: v for k, v in ground_xy.items() if k in stats["node_names"]})
    web_pts, web_notes = web_experience(capture, layout, tour, config)
    code_pts, code_notes = code_health()
    if m.get("deterministic"):
        code_pts += 4
    elif "deterministic" in m:
        code_notes.append("two builds differ (not deterministic)")
    judge = json.load(open(args.judge, encoding="utf-8")) if args.judge else {}
    m["scores"] = {"layout_fidelity": judge.get("layout_fidelity", lay), "visual_quality": judge.get("visual_quality", 0),
                   "web_experience": web_pts, "code_health": code_pts}
    m["notes"] += lay_notes + web_notes + code_notes + judge.get("notes", [])
    m["judged"] = bool(judge)
    gates_ok = all(m["gates"].values())
    m["score"] = sum(m["scores"].values()) if gates_ok else 0
    m["gates_pass"] = gates_ok
    with open(os.path.join(LATEST, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2)
    print(json.dumps({"score": m["score"], "gates": m["gates"], "scores": m["scores"], "web": w}, indent=None))
    return 0 if gates_ok else 1


if __name__ == "__main__":
    sys.exit(main())
