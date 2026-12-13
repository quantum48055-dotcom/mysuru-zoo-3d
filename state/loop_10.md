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
