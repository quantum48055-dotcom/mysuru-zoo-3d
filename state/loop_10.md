# Loop 10 · P2 Content

## Carried in
Last kept: loop 9, score 57 (f820b80). Gates passed last loop, no reverts, so this loop takes the P2
phase item from the loop 9 hint and penalty ranks 1 and 4: no vegetation on the mainland (−6) and the
faint zone/context seam (−1). The `flora.tree` kit from loop 9 is reused. User feedback from loop 3
still holds: keep scale and gateway (no trees on the gate axis or in front of cam2).

## Objective
Seeded shade trees across the mainland and lake shore: rows along both sides of the main loop, trees
ringing every moated enclosure, trees along the lakeside walk, and a two-row perimeter tree belt
straddling the outer edge of the zones so the zone/context colour step is hidden. Two crown variants
(tall broadleaf and a wide flat "rain tree" canopy) and two foliage tones for variety. One merged
object per zone (`flora_trees_zNN`), at most 3 materials each; keep-outs for footprints, paths,
spurs, aprons, walks, bridge, plaza, water and camera sight lines.

## Acceptance checks
1. Coverage: ≥ 250 mainland trees in total, every zone z01–z06 has trees, ≥ 40 % of the main loop
   length has a tree within 12 m of its kerb, every enclosure has ≥ 4 trees within 15 m of its outer kerb.
2. Clearance (build check, ValueError → G1): no trunk inside any footprint (+2 m), within 2 m of any
   ribbon/spur/walk/bridge kerb, on the plaza, in the lake (ground below 0), within 45 m of the
   gateway, or within the sight corridor of cam2, cam3 and the low check views.
3. Belt: ≥ 70 % of the outer zone boundary (outside the gate gap) has a belt tree within 10 m.
4. Determinism: two builds byte-identical (run_eval determinism check).
5. G1–G3 pass, score ≥ 52 (last kept 57 − 5); draw calls ≤ 110.

Student scope: ≤ 25 min. build/flora.py (variants, site scatter, keep-outs, belt, report),
build/paths.py (record keep-out lines for spurs/walks/bridge/plaza in ctx), build/materials.py
(second foliage tone).

## Results
1. Coverage: 823 mainland trees (path 140, moat 151, walk 58, belt 474), every zone planted
   (z01 127, z02 98, z03 117, z04 156, z05 136, z06 189); 91.6 % of the main loop has a tree within
   12 m of its kerb; every enclosure has ≥ 7 trees within 15 m of its outer kerb. **Pass**
2. Clearance: `flora.check_sites` runs in every build and raises on any trunk inside a footprint (+2 m),
   within 2 m of a ribbon/spur/walk/bridge kerb, on the plaza or an apron, in the water or on an island,
   within 45 m of the gateway, or within 18 m of a low camera's sight line; build passes. **Pass**
3. Belt: 94.5 % of the outer zone boundary (outside the gate gap) has a belt tree within 10 m
   (two staggered rows, 4 m jitter, 18 % random gaps so the rows don't read as hedges). **Pass**
4. Determinism: two builds byte-identical. **Pass**
5. G1, G2 (static), G3 pass; 108 draw calls, 140.5 k tris, GLB 5.1 MB (initial 7.5 / 10 MB);
   score 60 ≥ 52. **Pass**

## Evaluator
Separate Evaluator agent (artifacts + rubric only): layout 29 (=), visual 16 (+3) for the mainland
trees and their shadows; it held back 3 of the 6 vegetation points (faceted toy canopies, flat ground,
regular rows). Score 60 / 100 (Δ +3): gates pass · layout 29 · visual 16 · web 0 · code health 15.

## Decision
KEEP: gates pass, 60 ≥ 57 − 5, acceptance passes, and 60 > 57 (new best).

## Next
Loop 11 (P2): ground cover and shrubs (low clumps along moats, lake shore and belt edges) plus
canopy variety (per-tree hue jitter, smooth-shaded crowns) to answer ranks 1 and 8; keep draw calls
≤ 115 and the GLB ≤ 6 MB.
