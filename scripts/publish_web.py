"""Student step: out/zoo_raw.glb -> gltf-transform -> web/assets/zoo.glb, data/*.json -> web/data/.

web/data/ is a generated copy so the viewer can be served from web/ alone; edit data/, not web/data/.
Run: python3 scripts/publish_web.py [--glb out/zoo_raw.glb]
"""
import argparse
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def gltf_transform_bin():
    local = os.path.join(ROOT, "node_modules", ".bin", "gltf-transform")
    return local if os.path.exists(local) else shutil.which("gltf-transform")


def optimize(src, dst):
    tool = gltf_transform_bin()
    if not tool:
        raise SystemExit("gltf-transform not found; run scripts/bootstrap.sh")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    # P4 adds simplify, meshopt, KTX2/WebP. Loop 1 keeps a lossless pass.
    subprocess.run([tool, "dedup", src, dst], check=True)
    subprocess.run([tool, "prune", dst, dst], check=True)
    subprocess.run([tool, "weld", dst, dst], check=True)


def copy_data():
    out = os.path.join(ROOT, "web", "data")
    os.makedirs(out, exist_ok=True)
    for name in ("layout", "tour", "lighting", "species"):
        shutil.copy2(os.path.join(ROOT, "data", name + ".json"), out)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--glb", default=os.path.join(ROOT, "out", "zoo_raw.glb"))
    args = p.parse_args()
    optimize(args.glb, os.path.join(ROOT, "web", "assets", "zoo.glb"))
    copy_data()
    print("PUBLISHED web/assets/zoo.glb and web/data/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
