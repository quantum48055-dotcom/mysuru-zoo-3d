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

## Results
1. Contrast: luma std dev 30.5 / 35.1 / 39.6 in cam1 / cam2 / cam3 (loop 15: 29.2 / 31.9 / 35.2); cam1 mean
   luma 120.6 (166.8, −46). The sky texture's own sun disc is now off, so the sun lamp is the only direct
   sun (a first try left the disc on and cast a second soft shadow; the evaluator caught it). **Pass**
2. Sky: cam2 top-150-row saturation 0.213 (0.097), from lower aerosol and higher ozone density in the
   sky texture. **Pass**
3. Water: check_lake rim band 75.1 vs centre 57.5 luma (+17.6; loop 15 +6.6); water_vc roughness 0.05;
   web/main.js now takes hemisphere colours, background and exposure from data/lighting.json. **Pass**
4. 109 draw calls (≤ 115), web GLB 6.55 MB (≤ 7.0), two builds byte-identical; G1, G2 (static), G3 pass;
   score 64 ≥ 58. **Pass**

## Evaluator
Separate Evaluator agent (artifacts + rubric only), run on the final previews: layout 29 (=), visual
20 (+1). +1: one lower, stronger sun with consistent long shadows, lower exposure, deeper blue sky, gate
shadow in cam2. One point stays on the water: the near half of the overhead lake still reads as one flat
navy tone. The darker exposure makes the context ground grey-olive, and the seam to the zoo ground still
shows (folded into the seam row). Score 64 / 100 (Δ +1): gates pass · layout 29 · visual 20 · web 0 ·
code health 15.

## Decision
KEEP: gates pass, 64 > 63 and acceptance passes. New best (64): previews/best refreshed.

## Next
Loop 17: top penalty is now the 12 identical terracotta enclosure trays (3 points, effort M). Take
per-species floors and features from species.json, starting with mud and a pool on the elephant pads
and a tall house for the giraffes, since those pads carry animals. The remaining signature animals
follow in loop 18 (P2 runs to loop 22).
