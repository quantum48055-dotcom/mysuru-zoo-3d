# Loop 11 · P2 Content

## Carried in
Last kept: loop 10, score 60 (2f44336). Gates passed, no reverts, so this loop takes the P2 phase item
from the loop 10 hint and penalty ranks 1 (faceted toy canopies, same hue, −2) and 8 (bare ground,
regular rows, −2). GLB is 5.1 MB (initial 7.5 / 10 MB), 108 draw calls. User feedback from loop 3
still holds: keep scale and gateway (nothing new within 45 m of the gate or in cam2's corridor).

## Objective
Canopy variety and low vegetation. Replace the faceted two-frustum crowns with smooth-shaded,
seeded irregular lathe crowns (round broadleaf with 1–2 offset lobes, wide rain tree, and a new
tall columnar ashoka) whose foliage is vertex-coloured per tree (hue/value jitter plus a darker
underside), on one vertex-coloured foliage material. Add seeded shrub clusters along the moat
rings, the dry lake shore and the inner edge of the perimeter belt, and low ground-cover clumps
scattered over open mainland ground, all conforming to the terrain and sharing the zone's flora object.

## Acceptance checks
1. Variety: 3 crown shapes on the mainland (each ≥ 10 % of trees); foliage colours span ≥ 0.08 in
   hue-free green value (max − min of mean RGB across trees) and every tree differs from its nearest
   neighbour's colour.
2. Low vegetation: ≥ 600 shrubs (moat ≥ 150, shore ≥ 80, belt ≥ 150) and ≥ 400 ground-cover clumps;
   every zone has both.
3. Clearance (build check, ValueError → G1): no shrub or clump overlaps a footprint, kerb, plaza,
   apron, water, island, the 45 m gate zone or a low camera corridor (radius-aware).
4. Budget: draw calls ≤ 115, GLB ≤ 6 MB; two builds byte-identical.
5. G1–G3 pass, score ≥ 55 (last kept 60 − 5).

Student scope: ≤ 25 min. build/flora.py (lathe crowns, colours, shrubs, ground cover, checks),
build/materials.py (vertex-coloured foliage material).
