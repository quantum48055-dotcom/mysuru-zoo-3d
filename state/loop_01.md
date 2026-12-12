# Loop 01 · P0 Foundation

## Objective
Create the repo layout, `scripts/bootstrap.sh`, state files and the eval harness, so a clean
clone → bootstrap → build → eval runs green.

## Acceptance checks
1. Every path in the spec's REPO LAYOUT exists. **Pass**
2. `scripts/bootstrap.sh` on a fresh checkout finishes in under 5 minutes and writes `out/versions.json`. **Pass** (25 s; pip bpy 5.3.1, Node 22, gltf-transform 4.5.1, Playwright 1.63 with no browser)
3. `build/build_scene.py` runs headless with no traceback and writes `out/zoo_raw.glb`; two builds are byte-identical. **Pass**
4. `eval/run_eval.py` writes `state/previews/latest/metrics.json` with G1–G3 and the four sub-scores, plus 3 Cycles CPU previews at 640×360. **Pass**
5. `state/STATE.json` and `state/loops.csv` are updated by `scripts/state.py log`. **Pass**

## Evaluator
Score 15 / 100: G1, G2 (static check only), G3 pass · layout 0 · visual 0 · web 0 · code health 15.
No separate Evaluator agent this loop: there is no scene to judge yet, and both judged
categories already sit at 0 ("unsure → score lower"). It starts once Loop 3 has a skeleton.

## Blockers
download.blender.org and the Playwright browser download are not reachable here; fallbacks in
`state/BLOCKERS.md` (pip bpy; static G2 with no viewer screenshots).

## Decision
KEEP (first loop, gates pass, acceptance passes).

## Next
Loop 2: research → `ref/brief.md` and a real `data/layout.json` (zones, landmarks, enclosures
with ids and approximate positions in metres from the zoo centre).
