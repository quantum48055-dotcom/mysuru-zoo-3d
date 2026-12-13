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
