# Loop 16 · P2 Content (P3 light/water item pulled forward)

## Carried in
Last kept: loop 15, score 63 (cc9d247). Gates passed, no reverts. The score has been 62–63 for four
loops while P2 content was added, and loop 15's evaluator judged that the rank 1 penalty (flat hazy
light, washed sky, matte water, 2 points, effort S) would gain more than more animals, since the animals
are 3–6 px specks in the scored cameras. The loop 15 hint allows the Teacher to pull a P3 look-dev item
forward when the score stays flat, and the spec ranks penalties by points lost ÷ fix effort, so this loop
takes rank 1. The remaining signature animals move to loop 17 (P2 still has loops 17–22 for them).
User feedback from loop 3 still holds: keep scale and gateway.

## Objective
Light and water pass. Retune the morning preset in data/lighting.json (lower, stronger sun, dimmer sky
fill, lower exposure) so the scored cameras gain contrast and colour; Blender previews and the three.js
viewer both read the same preset. Water gets shore-depth colour: a vertex-coloured surface that runs from
a lighter shallow rim to a deep centre, kept glossy.

## Acceptance checks (luma = Rec.601 mean over the 640×360 PNG; loop 15 baseline in brackets)
1. Contrast: luma std dev higher than loop 15 in cam1, cam2 and cam3 [29.2, 31.9, 35.2], and cam1 mean
   luma lower by ≥ 10 [166.8].
2. Sky: mean saturation of the top 150 rows of cam2 higher than loop 15 [0.097].
3. Water: in check_lake the rim band is brighter than the lake centre by ≥ 8 luma; water roughness ≤ 0.08;
   the viewer takes its lights from data/lighting.json (no hard-coded values).
4. Budgets: draw calls ≤ 115, web GLB ≤ 7.0 MB, two builds byte-identical; G1–G3 pass; score ≥ 58.

Student scope: ≤ 25 min, data/lighting.json, build/materials.py, build/terrain.py (water mesh), render
check of web/main.js light setup.
