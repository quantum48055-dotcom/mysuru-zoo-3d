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
