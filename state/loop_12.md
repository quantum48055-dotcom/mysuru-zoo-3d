# Loop 12 · P2 Content

## Carried in
Last kept: loop 11, score 62 (094eb26). Gates passed, no reverts, so this loop takes the loop 11 hint and
penalty ranks 3 (ground clumps read as an even pale speckle / flat dark discs, shore shrubs as one beaded
line, −1) and 9 (regimented tree rows, part of −1). GLB 5.69 MB, 102 draw calls. User feedback from loop 3
still holds: keep scale and gateway (nothing new within 45 m of the gate or in cam2's corridor).

## Objective
Natural grouping of the vegetation. Ground cover is placed in noise-masked clusters (seeded value-noise
mask, 3–9 clumps per cluster, varied size) as low 3D tufts tinted close to the lawn instead of an even
pale speckle of flat discs. Shore shrubs are planted in loose groups of 2–5 with gaps between groups and
a spread across the dry shore band instead of one evenly spaced line. Mainland tree rows are loosened:
step jitter along the row, across-row offset jitter and random gaps, still clear of every keep-out.

## Acceptance checks
1. Clustered ground cover: ≥ 500 clumps, Clark–Evans nearest-neighbour ratio R ≤ 0.75 (random = 1,
   loop 11's spaced dart throwing ≥ 1); mean clump colour within 0.06 (RGB distance) of the lawn
   base colour (0.24, 0.31, 0.14).
2. Shore groups: ≥ 15 shore shrub groups with ≥ 2 shrubs each; shore shrubs' distance to the shoreline
   has a standard deviation ≥ 1.5 m.
3. Loose rows: path-row trees' distance to the main path kerb has std ≥ 1.0 m, and nearest-neighbour
   spacing among path-row trees has coefficient of variation ≥ 0.25.
4. Clearance build checks (check_sites, check_low) still pass; draw calls ≤ 110, GLB ≤ 6 MB; two builds
   byte-identical.
5. G1–G3 pass, score ≥ 57 (last kept 62 − 5).

Student scope: ≤ 25 min, build/flora.py only.

## Results
1. Clustered ground cover: 1111 tufts in 363 noise-masked clusters; Clark–Evans R 0.258 (≤ 0.75);
   mean tuft colour 0.046 from the lawn base (≤ 0.06). **Pass**
2. Shore groups: 287 shore shrubs, 88 groups with ≥ 2 shrubs; distance-to-shoreline std 2.38 m (≥ 1.5). **Pass**
3. Loose rows: 140 path-row trees, kerb-distance std 2.70 m (≥ 1.0), nearest-neighbour CV 0.326 (≥ 0.25). **Pass**
4. check_sites/check_low pass; 102 draw calls (≤ 110), GLB 5.96 MB (≤ 6; a first pass at 6.32 MB was cut by
   fewer cluster centres and 5-segment tufts); two builds byte-identical. **Pass**
5. G1, G2 (static), G3 pass; score 62 ≥ 57. **Pass**

## Evaluator
Separate Evaluator agent (artifacts + rubric only): layout 29 (=), visual 18 (=). Loop 11 rank 3 retired (+1):
speckle and dark discs gone, shore shrubs in scattered groups. −1 new: row jitter put a tall columnar tree in
cam3's left foreground (x~45-105 y~145-355). Tufts near-invisible at 640x360, so the lawn reads flat; perimeter
belts still straight lines. Score 62 / 100 (Δ 0): gates pass · layout 29 · visual 18 · web 0 · code health 15.

## Decision
KEEP: gates pass, 62 ≥ 62 − 5 and acceptance passes. Not a new best (ties loop 11), so previews/best stay.

## Next
Loop 13 (P2): clear cam3's foreground column tree (widen the low-camera keep-out near the camera position),
break the perimeter belt into irregular groups, then palms/bamboo per the phase plan. Light/water (rank 1)
remains the cheapest visual win when P3 starts.
