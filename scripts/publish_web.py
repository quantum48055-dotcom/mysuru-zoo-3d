"""Student step: out/zoo_raw.glb -> scripts/optimize.mjs (meshopt) -> web/assets/zoo.glb, data/*.json -> web/data/.

web/data/ is a generated copy so the viewer can be served from web/ alone; edit data/, not web/data/.
Run: python3 scripts/publish_web.py [--glb out/zoo_raw.glb]   (needs out/zoo_raw_lite.glb beside it: build_scene.py --lite)
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def optimize(src, web):
    """One GLB per config.json "lod" level, side by side."""
    lods = [v for v in json.load(open(os.path.join(web, "config.json"), encoding="utf-8"))["lod"].values() if isinstance(v, dict)]
    os.makedirs(os.path.join(web, "assets"), exist_ok=True)
    # loop 32: the phone level starts from the --lite build (coarse plants, no grass) and simplifies grounds on top
    procs = [subprocess.Popen(["node", "scripts/optimize.mjs", src.replace(".glb", "_lite.glb") if "simplify" in v else src, os.path.join(web, v["glb"])]
                              + ([str(v["simplify"])] if "simplify" in v else []), cwd=ROOT) for v in lods]
    if any([p.wait() for p in procs]):
        raise SystemExit("scripts/optimize.mjs failed")
    # loading screen: real sizes, for servers that send no Content-Length
    path = os.path.join(web, "config.json")
    config = json.load(open(path, encoding="utf-8"))
    for v in config["lod"].values():
        if isinstance(v, dict):
            v["bytes"] = os.path.getsize(os.path.join(web, v["glb"]))
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps(config, indent=2, ensure_ascii=False) + "\n")


def copy_data():
    out = os.path.join(ROOT, "web", "data")
    os.makedirs(out, exist_ok=True)
    for name in ("layout", "tour", "lighting", "species"):
        shutil.copy2(os.path.join(ROOT, "data", name + ".json"), out)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--glb", default=os.path.join(ROOT, "out", "zoo_raw.glb"))
    args = p.parse_args()
    optimize(os.path.abspath(args.glb), os.path.join(ROOT, "web"))
    copy_data()
    print("PUBLISHED web/assets/*.glb and web/data/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
