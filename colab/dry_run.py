"""Runs colab/render_l4.ipynb end to end without Colab or a GPU: every code cell is executed as it stands, with the
settings cell overridden to tiny CPU sizes and a stand-in "blender" that runs the scripts through the pip bpy module.
It proves the commands, paths, resume and encode steps; it cannot prove the OptiX path or a real Blender binary.
Run: python3 colab/dry_run.py [workdir]"""
import json
import os
import stat
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def stand_in(folder):
    path = os.path.join(folder, "blender")
    py = os.path.join(ROOT, ".venv", "bin", "python")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f'''#!/bin/bash
if [ "$2" = "--version" ]; then echo "Blender 5.3.1 (stand-in)"; exit 0; fi
while [ "$1" != "-P" ]; do shift; done
exec {py} "${{@:2}}"
''')
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)
    return path


def main():
    tmp = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
    os.makedirs(tmp, exist_ok=True)
    cells = [c for c in json.load(open(os.path.join(ROOT, "colab", "render_l4.ipynb"), encoding="utf-8"))["cells"] if c["cell_type"] == "code"]
    env = {"__name__": "notebook"}
    tiny = {"REPO": "", "DRIVE_DIR": os.path.join(tmp, "drive"), "WORK": ROOT, "BLENDER": stand_in(tmp), "DEVICE": "CPU", "STILL_HEIGHT": 90,
            "STILL_SAMPLES": 1, "PANO_WIDTH": 128, "PANO_SAMPLES": 1, "FILM_HEIGHT": 36, "FILM_SAMPLES": 1}
    for k, c in enumerate(cells):
        src = "".join(c["source"])
        if "IPython.display" in src:
            continue
        print(f"--- cell {k}: {src.splitlines()[0][:80]}", flush=True)
        exec(compile(src, f"cell {k}", "exec"), env)
        if k == 0:
            missing = set(tiny) - set(env)
            assert not missing, f"settings renamed: {missing}"
            env.update(tiny)
    made = sorted(os.path.relpath(os.path.join(b, f), tiny["DRIVE_DIR"]) for b, _, fs in os.walk(tiny["DRIVE_DIR"]) for f in fs)
    stills, panos = [m for m in made if m.startswith("stills/")], [m for m in made if m.startswith("panos_")]
    films = [m for m in made if m.endswith(".mp4")]
    assert len(stills) == 6 and len(panos) == 16 and films, (len(stills), len(panos), films)
    print(f"NOTEBOOK_OK {len(stills)} stills, {len(panos)} panoramas, {len([m for m in made if m.startswith('frames_')])} frames, {films}")


if __name__ == "__main__":
    main()
