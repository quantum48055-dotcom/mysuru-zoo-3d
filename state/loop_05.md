# Loop 05 · P1 Layout

## Carried in
Last kept: loop 4, score 46 (eb00f0c). Gates passed last loop, no reverts, so this loop takes the
phase item and the top penalty: there is no main path (cam1, cam2), and nothing leads from the
gate to the founder's bust. User feedback from loop 3 still holds: keep scale and gateway as they are.

## Objective
Build the main visitor loop `lm_main_path` as one paved ribbon (5 m wide, top a few cm above the
ground, stone kerbs both sides), following its layout points with smoothed corners, plus a paved
entrance plaza from the gateway's inner face past the founder's bust. The ribbon tucks under the
plaza, so the plaza is the one surface visitors see at the gate.

## Acceptance checks
1. `lm_main_path` is in the GLB, so layout ids placed go from 23 to 24 of 26; the path centreline
   stays within 6 m of its layout polyline (corners become 12 m-radius arcs).
2. No enclosure footprint (kerb included) or landmark footprint is crossed by the paved ribbon
   (centreline at least half the width plus kerb away), checked in code during the build.
3. Ribbon top at +0.06 m, kerbs at +0.14 m, plaza top at +0.16 m with its ends covering the ribbon:
   no coplanar faces with the ground (z = 0) or with each other.
4. Plaza `plaza_entrance` spans from the gate's inner face to past the bust; the bust stands on it.
5. G1–G3 pass, two builds byte-identical, score ≥ 41 (last kept 46 − 5); ≤ 100 draw calls.

Student scope: ≤ 25 min. Polyline with filleted corners, no curves, no booleans.

## Results
1. `lm_main_path` is in the GLB: 24 of 26 ids placed (missing only the two backdrops). The
   filleted centreline stays within 4.1 m of the layout polyline. **Pass**
2. The build checks the whole ribbon against every enclosure and landmark footprint outside the
   plaza and fails on any hit; closest is `en_asiatic_elephant` at 10.2 m clearance. **Pass**
3. Ribbon paving +0.06 m, kerbs +0.14 m, bottom −0.05 m; plaza top +0.16 m and the ribbon's two ends
   end 3 m inside it. No face is coplanar with the ground or with another surface. **Pass**
4. `plaza_entrance` runs from 8 m outside the gate's west face to 24 m east of the bust
   (64 × 36 m), with four planters and two benches; the bust stands on it. **Pass**
5. G1, G2 (static), G3 pass; two builds byte-identical; 71 draw calls, 78.8 k tris, GLB 1.61 MB;
   score 49 ≥ 41. **Pass**

New: `build/paths.py` (fillet, clip, sweep, clearance check), `paving` material preset.

## Evaluator
Separate Evaluator agent (artifacts + rubric only). Score 49 / 100 (Δ +3): gates pass · layout 24 ·
visual 10 · web 0 · code health 15. Better: the visitor loop now reads in cam1 and cam3 and a lit
apron replaces the gate shadow strip in cam2. Deductions: backdrops missing; no vegetation; identical
enclosures; zone-edge seam; flat lake; path pale with corners that read sharp at distance; apron
reads as a pale wedge in cam1; a small dark block left of the bust in cam2. No z-fighting, floaters
or black faces.

## Decision
KEEP: gates pass, 49 ≥ 46 − 5, acceptance passes, and 49 > 46 (new best).

## Next
Loop 6 (P1): Chamundi Hills ridge + palace silhouette backdrops (last 2 layout ids), and extend the
zone ground to hide the green/beige seam.
