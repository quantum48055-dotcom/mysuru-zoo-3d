# Loop 26 · P4 WebGL: guided tour

## Carried in
Loop 25 kept at 74. Web experience was 0 of 25. The user asked on 2026-12-25 to run all remaining loops back to back.

## Objective
A guided tour from a spline in `data/tour.json`, followed by the viewer (play, pause, scrub, end), with a Blender-side twin of the sampler.

## Acceptance checks
1. `scripts/check_tour.py`: camera clearance ≥ 3 m everywhere, speed ≤ 32 m/s, turn rate ≤ 26°/s, no stop hidden.
2. The viewer follows the spline within 3 m, shows the stop's name, pauses on drag, ends at the last key.
3. Scored previews unchanged (no scene edit). G1–G3 pass.

## Results
1. 26 keys, 164.6 s, 16 stops: clearance 6.4 m, 30.4 m/s, 22.1°/s, no stop hidden. **Pass**
2. New `eval/smoke.mjs` runs the real `index.html`, `main.js` and vendored three.js in Node (jsdom page, stub WebGL2) and clicks the controls: 6 of 6 tour checks pass. It sees no pixels, no shader errors and no load time. **Pass**
3. 0 px changed in all 15 views; gates pass. **Pass**

Harness: `run_eval.py` now scores a web feature only when its smoke checks pass, not when its data merely exists.
The draw-call estimate was wrong: it counted shared meshes once. Counted per node it is **136, not 120** (the smoke test sees 132 after culling). Limit 150, so the budget is tighter than logged before.
Builds and previews run in parallel; previews are reused when the scene bytes, lighting and cameras are identical.

## Evaluator
No scene change, so layout 30 and visual 29 carry over from loop 25 (0 px diff). Web 5 (tour), code 15. Score 79 (+5).

## Decision
KEEP.
