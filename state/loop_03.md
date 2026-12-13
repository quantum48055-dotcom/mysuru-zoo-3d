# Loop 03 · P0 Foundation

## Objective
Walking skeleton: build the first real geometry from `data/layout.json` and carry it all the way
through GLB → web viewer → Cycles previews → score. Ground for every zone plus the surrounding
context, Karanji Lake as a lowered basin with a water surface, a generic entrance gateway block
(no logo) and the founder's bust on its plinth. Every layout object is named by its layout id and
placed with its origin at the layout `pos`.

## Acceptance checks
1. The published GLB has nodes `lm_entrance_gate`, `lm_founder_bust` and `lm_karanji_lake`, each
   within 1 m of its `pos` in `data/layout.json` (checked by `eval/run_eval.py`, which now counts a
   layout id only when it is placed, not just named).
2. The lake reads as water: the ground dips into a basin inside the lake ellipse and a separate
   water surface sits ≥ 0.25 m below the shore, so there is no coplanar ground/water overlap.
3. The world doesn't end at the zone edges: a context ground surrounds the zones without
   overlapping them (cam1 shows no sky gaps below the horizon).
4. Cycles previews: cam2 (re-aimed this loop at the gateway, since the old aim looked at empty
   ground 300 m south of it) shows the gateway; cam1 shows the lake.
5. G1–G3 pass, two builds byte-identical, score ≥ 10 (last kept 15 − 5).

Student scope: ≤ 25 min. No paths, enclosures, islands or backdrop hills yet (P1).

## Results
1. GLB nodes `lm_entrance_gate` (-340, 120), `lm_founder_bust` (-312, 120), `lm_karanji_lake` (640, 215)
   sit exactly on their layout pos; `run_eval.py` now counts an id only when it is placed within 1 m. **Pass**
2. Ground drops to −0.9 m at the shoreline and −3.5 m inside the basin (5 m grid); water surface at −0.35 m,
   1 % larger than the shoreline so its rim hides under the shore. **Pass**
3. `ground_context` covers −3.5…4 km around the zones with a hole that follows the zone outlines (no overlap). **Pass**
4. cam2 (re-aimed: was looking at empty ground 300 m south of the gate) shows the gateway with the bust
   through the opening; cam1 shows the lake. **Pass**
5. G1, G2 (static), G3 pass; two builds byte-identical; score 24 ≥ 10. **Pass**

Also: morning preset exposure 0.0 → −1.0 (previews were washed out). A UV-sphere bust made the glTF
exporter's triangle order differ between runs; the bust is now built from frustums and
`meshkit.bmesh_object` triangulates with a fixed rule, so builds are byte-identical again.

## Evaluator
Separate Evaluator agent (artifacts + rubric only). Score 24 / 100 (Δ +9): gates pass · layout 4 ·
visual 5 · web 0 · code health 15. Deductions: flat untextured blockout, no scale cues (cam1); lake reads as
a flat disc with no bank (cam1) and a white strip at grazing angle (cam3); no path to the gate (cam2);
empty horizon, no hills (cam3). No z-fighting, floaters or black faces.

## Decision
KEEP: gates pass, 24 ≥ last kept 15 − 5, acceptance passes, and 24 > 15 (new best).

## Next
Loop 4 (P1): block out all 12 moated enclosures and the remaining point landmarks from layout.json,
each named by id at its pos (the Evaluator's top penalty: layout 3 → ~23 of 26 items).
