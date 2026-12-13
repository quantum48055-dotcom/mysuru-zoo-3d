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

## Results
1. Both backdrops are GLB nodes at their layout pos: 26 of 26 ids placed. **Pass**
2. Hills: ellipse 1500 × 900 m (inside the layout radius), seeded world-space relief, summit near
   300 m, rim at z −2 m below the ground; palace 48 × 76 m on a plinth, gilded dome top at 45 m. **Pass**
3. cam1–cam3 unchanged in `data/tour.json`; `check_south` shows the massif, `check_west` the palace. **Pass**
4. Context ground (0.28, 0.30, 0.16) vs zone ground (0.24, 0.31, 0.14): within 0.04 per channel. **Pass**
5. G1, G2 (static), G3 pass; two builds byte-identical; 75 draw calls, 83.7 k tris, GLB 1.73 MB;
   score 51 ≥ 44. **Pass**

New: `build/backdrops.py` (polar-grid massif, onion domes from frustums), `hill` and `gilt` presets,
`tour.json` `check_cameras` rendered after the scored three by `render/preview.py`.

## Evaluator
Separate Evaluator agent (artifacts + rubric only). Score 51 / 100 (Δ +2): gates pass · layout 25 ·
visual 11 · web 0 · code health 15. Better: all 26 ids read; Chamundi reads as a believable massif at
the right scale; palace silhouette reads (gilded dome, corner domes); seam colour step roughly halved.
Deductions: seam still a straight line (cam1 left and bottom right, cam3 horizon); palace flat
over-bright white with no arches; a thin blue line where the context ground ends (check_west
horizon); no vegetation; perfect-ellipse lake; identical enclosures; flat hazy light; empty cam2
forecourt. No z-fighting, floaters or black faces.

## Decision
KEEP: gates pass, 51 ≥ 49 − 5, acceptance passes, and 51 > 49 (new best).

## Next
Loop 7 (P1): irregular Karanji shoreline with sloped banks and mounded islands; extend the context
ground past the horizon so its edge line disappears.
