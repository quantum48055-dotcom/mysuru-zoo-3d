# Loop 08 · P1 Layout

## Carried in
Last kept: loop 7, score 53 (33fe00d). Gates passed last loop, no reverts, so this loop takes the
phase item named in the loop 7 hint: the visitor loop has no spurs to the enclosures, aviary or lake
(penalty rank 6) and the butterfly island has no bridge (rank 4, layout part). User feedback from
loop 3 still holds: keep scale and gateway.

## Objective
Grow the path network from data: a paved 3 m spur from the main loop to a viewing apron at the
visitor side of each of the 12 enclosures (spur and apron computed from layout.json, nearest edge
to the loop), a 4 m Karanji lakeside walk (open polyline in layout.json) from the loop's east corner
along the dry west shore to the aviary, and a timber footbridge on piers from the east-shore
headland by the watch tower to the butterfly island. The build fails if any new path crosses a
footprint or, on the shore, dips into the lake.

## Acceptance checks
1. 12 viewing aprons, one per enclosure, each touching its enclosure's outer kerb; every spur longer
   than 3 m joins the main ribbon (starts inside its kerb) and clears every other footprint by ≥ its
   half width (build check, G1).
2. Lakeside walk: every sample across its full width (2 m steps) stands on dry ground (terrain z = 0),
   clears all footprints, starts inside the main ribbon and ends ≤ 12 m from the aviary footprint.
3. Footbridge: ≥ 150 m long, deck ≥ 1.5 m above the water mid-span, piers ≤ 20 m apart reaching the
   basin floor, both rails present, one end on dry shore and the other on the island mound.
4. No new coplanar faces: spur paving sits below main/apron paving where they overlap.
5. G1–G3 pass, two builds byte-identical, score ≥ 48 (last kept 53 − 5); ≤ 100 draw calls.

Student scope: ≤ 25 min. build/paths.py (spurs, walk, bridge), build/terrain.py (share the lake in
ctx), data/layout.json (walk + bridge entries), scripts/check_layout.py (open polylines),
materials (timber), one unscored check view in tour.json.

## Results
1. 12 viewing aprons (12 m × 3 m, top +0.08 m), each overlapping its enclosure's outer kerb by 0.1 m;
   12 spurs, 5–58 m long (Asiatic elephant 5.4 m … gaur 58.3 m), each starting 0.15 m inside the
   main ribbon's outer kerb; build clearance check passes. **Pass**
2. Lakeside walk `lm_lakeside_walk`, 521 m, 4 m wide: dry check (every 2 m, centre and both kerb
   edges) passes, footprint check passes, starts inside the main ribbon, ends 5.7 m from the aviary
   footprint. **Pass**
3. Footbridge `lm_butterfly_bridge`, 203 m from the headland by the watch tower to the butterfly
   island; deck top 1.6 m (1.95 m above the water) mid-span, 11 pairs of stone columns ≈ 18 m apart
   down to −3.8 m, posts every 3 m and two rails; shore end on dry ground, island end at 0.7 of the
   island radius (deck end follows the mound height). **Pass**
4. Spur and walk paving +0.03 m and kerbs +0.07 m sit under the ribbon (+0.06/+0.14) and aprons
   (+0.08) where they overlap; no coplanar tops. **Pass**
5. G1, G2 (static), G3 pass; two builds byte-identical; 89 draw calls, 89.4 k tris, GLB 2.0 MB;
   score 55 ≥ 48. **Pass**

New: `paths.spurs`, `paths.walk`, `paths.bridge` (with `fillet_open`, `check_branch`, `check_dry`),
`timber` preset, `ctx["lake"]` shared from terrain, `check_layout.py` handles any item with
`points`, unscored `check_paths` view in `tour.json`.

## Evaluator
Separate Evaluator agent (artifacts + rubric only) judged layout 28 (+2) and visual 13 (+1). Its +1
visual credited a smoothed bank edge and cove corner, but the bank code did not change this loop, so
the loop record withdrew that credit: visual 12, bank-edge row kept in PENALTIES.md. Score 55 / 100
(Δ +2): gates pass · layout 28 · visual 12 · web 0 · code health 15. Better: every enclosure has an
apron and spur, a walk reaches the aviary and the lake shore, the butterfly island has a bridge.
Deductions: no vegetation, flat light, identical enclosures, flat islands, plain cam2, white palace,
white aviary pad; new minor: the bridge reads as a thin plank from far away. Code note: paths.py is
now ~460 lines.

## Decision
KEEP: gates pass, 55 ≥ 53 − 5, acceptance passes, and 55 > 53 (new best).

## Next
Loop 9 (P1, last layout loop items): raise the islands as visible mounds with grass tops and glossier
water, and smooth the bank edge; or start P2 early with instanced shade trees if layout is judged done.
