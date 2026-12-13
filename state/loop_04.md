# Loop 04 · P1 Layout

## User feedback carried in
The user looked at the loop 3 previews (2026-12-13) and said the scale and the entrance gateway
look right. Keep both as they are: 1 unit = 1 m, gateway 24 × 8 × 9 m on the west edge.

## Objective
Block out all 12 moated enclosures and the remaining in-zoo point landmarks from
`data/layout.json`, each one object named by its layout id with its origin at its layout `pos`:
bandstand, refreshment centre, reptile house, amphitheatre, aviary frame (60 × 40 × 20 m),
bird watch tower, and the two lake islands. Enclosures are open and moated, not caged: a raised
earth pad, a water moat ring of `moat_width`, and a low visitor-side kerb wall, plus a small
night-house block for scale. Paths, the Chamundi backdrop and the palace silhouette stay for
later loops.

## Acceptance checks
1. `run_eval.py` counts all 12 enclosures and the 8 point landmarks above as placed (within 1 m of
   their `pos`), so layout ids placed go from 3 to 23 of 26 (missing only `lm_main_path`,
   `lm_chamundi_hills`, `lm_mysore_palace`).
2. Every enclosure has a moat ring of `moat_width` m between kerb and pad, with water at least
   0.1 m above the ground plane (no coplanar ground/water); hippo and water-bird enclosures add a
   pond on the pad.
3. Islands sit inside the lake ellipse with their tops above the water surface.
4. G3 holds with headroom: ≤ 100 draw calls (estimate), ≤ 400 k triangles.
5. G1–G3 pass, two builds byte-identical, score ≥ 19 (last kept 24 − 5).

Student scope: ≤ 25 min. Boxes and frustums only (deterministic export, see loop 3).

## Results
1. All 12 enclosures and the 8 point landmarks are placed within 1 m of their `pos`: 23 of 26 ids
   (missing `lm_main_path`, `lm_chamundi_hills`, `lm_mysore_palace`). **Pass**
2. Each enclosure: 0.5 m stone kerb (1.1 m high), water moat ring of `moat_width` with its top at
   +0.15 m, raised earth pad (+1.0 m) on stone retaining walls, night house in the pad's north-east
   corner; hippo and water birds get a rimmed pond on the pad. **Pass**
3. Islands are frustums from the basin floor (−3.6 m) to +0.6 m, earth beach band above the water
   (−0.35 m), both inside the lake ellipse. **Pass**
4. 65 draw calls (GLB estimate), 77.7 k triangles, GLB 1.56 MB. **Pass**
5. G1, G2 (static), G3 pass; two builds byte-identical; score 46 ≥ 19. **Pass**

New builders: `build/enclosures.py`, landmark kinds pavilion, kiosk, building, amphitheatre, aviary,
tower, island; `meshkit` gains `box_top`, `ring`, `sector`; materials earth, plaster, roof, steel.

## Evaluator
Separate Evaluator agent (artifacts + rubric only). Score 46 / 100 (Δ +22): gates pass · layout 22 ·
visual 9 · web 0 · code health 15. Deductions: no main path (cam1, cam2); no vegetation anywhere, so
no scale cues (all cams); hard green/beige seam at the zone edge (cam1); lake a flat disc with a white
grazing strip (cam3); empty horizon (cam3); all 12 enclosures identical; butterfly island has no
bridge. No z-fighting, floaters or black faces.

## Decision
KEEP: gates pass, 46 ≥ last kept 24 − 5, acceptance passes, and 46 > 24 (new best).

## Next
Loop 5 (P1): main visitor path ribbon along `lm_main_path` (5 m, raised a few cm, paved) plus an
approach plaza from the gate to the bust; then boundary wall on `zoo_boundary` to hide the seam.
