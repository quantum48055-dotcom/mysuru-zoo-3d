# Loop 06 · P1 Layout

## Carried in
Last kept: loop 5, score 49 (6e1f754). Gates passed last loop, no reverts, so this loop takes the
phase item and the top two penalties: the two backdrop ids (`lm_chamundi_hills`,
`lm_mysore_palace`) are the only layout ids not built, and a hard green/beige seam shows where the
zone grounds meet the context ground. User feedback from loop 3 still holds: keep scale and gateway.

## Objective
Build both backdrops from `data/layout.json` in a new step `build/backdrops.py`: a low-poly Chamundi
Hills massif (seeded, deterministic relief, rim sunk below the ground) and a low-poly Mysore Palace
silhouette (plinth, two storeys, central tower with gilded dome, four corner domes, long axis
north-south, facade east). Soften the seam by moving the context ground colour toward a drier green.
Neither backdrop falls inside the three fixed eval cameras (both lie south/west, the cameras look
north-east), so add two unscored check views in `data/tour.json` `check_cameras` that preview.py
renders after the scored three, so the Evaluator can verify them.

## Acceptance checks
1. `lm_chamundi_hills` and `lm_mysore_palace` are GLB nodes at their layout pos: 26 of 26 ids placed.
2. Hills: footprint within the layout radius, peak within 10 % of the layout height (300 m), rim at
   z −2 m so no face is coplanar with the ground; palace top within 10 % of 45 m.
3. The three scored cameras are unchanged; both check views show their backdrop.
4. Context ground colour is within 0.06 per channel of the zone ground colour (seam softened).
5. G1–G3 pass, two builds byte-identical, score ≥ 44 (last kept 49 − 5); ≤ 100 draw calls.

Student scope: ≤ 25 min. Frustums and boxes for the palace, one polar grid for the hills.
