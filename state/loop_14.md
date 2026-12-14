# Loop 14 · P2 Content

## Carried in
Last kept: loop 13, score 62 (b81f784). Gates passed, no reverts, so this loop takes the loop 13 hint:
penalty rank 3 (a lone palm on cam2's skyline above the wall, palms crowding broadleaf crowns at cam3's
left edge, −1), fuller bamboo, then the phase item (fences, benches, kiosks, plain species signage).
Size: the spec's G3 limit is 10 MB initial / 25 MB total; the "6 MB" figure was a per-loop growth budget
set by loops 12–13 (hint: GLB ≤ 6.3 MB), not a spec limit. This loop keeps a growth budget of ≤ 6.45 MB so
P4 (meshopt, instancing) still has headroom. User feedback from loop 3 still holds: keep scale and gateway
(nothing new within 45 m of the gate or in cam2's corridor).

## Objective
Palm placement, fuller bamboo, and the first street furniture. No palm stands inside an eye-level
camera's view cone within 400 m (no palm silhouettes over the gate wall); every palm keeps crown room from
every other tree. Palms get a thicker trunk and darker frond tips; bamboo clumps get more culms and more
plumes. A new build/props.py places, in one vertex-coloured object per zone (no new materials): benches on
the verge of the main loop and the lakeside walk, a few small kiosks beside the main loop, one plain sign
board (no text, no logo) in front of each enclosure, and a low timber railing on the visitor side of each
moat, all clear of paths, footprints, trunks, water, the gate and camera corridors.

## Acceptance checks
1. Palms: none inside an eye-level (z < 5 m) camera's half FOV + 5° within 400 m; every palm trunk
   ≥ 0.75 × (r_palm + r_other) from every other tree or palm trunk; check_sites fails the build otherwise.
2. Bamboo: every clump has ≥ 7 culms and ≥ 5 plumes (generator counts in FLORA_REPORT).
3. Props: ≥ 40 benches, ≥ 3 kiosks, 12 signs (one per enclosure), railings on all 12 moats; every prop
   clear of path keep-out, footprints (except its own enclosure's railing), trunks (1 m), water, the gate
   (45 m) and low-camera sight corridors; build check fails otherwise.
4. Budgets: draw calls ≤ 110, GLB ≤ 6.45 MB, two builds byte-identical.
5. G1–G3 pass, score ≥ 57 (last kept 62 − 5).

Student scope: ≤ 25 min, build/flora.py, new build/props.py, build_scene.py step list.

## Results
1. Palms: 49 palms (was 71); none inside an eye-level camera's view cone within 400 m (26 candidates
   dropped as "skyline"); closest palm trunk 0.755 × (r_palm + r_other) from another trunk (≥ 0.75),
   enforced by check_palms. Thicker trunks, darker frond tips. **Pass**
2. Bamboo: 31 clumps, each 7 culms and 6 plumes (centre + 5). **Pass**
3. Props: 40 benches, 4 kiosks, 12 signs (one per enclosure; water birds' sign moved off cam3's corridor
   to another side), railings on all 12 moats (30 m viewing stretch each, 123/132 posts kept clear),
   one props_zNN object per zone; check_props enforces clearance. **Pass**
4. 107 draw calls (≤ 110), web GLB 6.37 MB (≤ 6.45; spec G3 10 MB initial), two builds byte-identical. **Pass**
5. G1, G2 (static), G3 pass; score 62 ≥ 57. **Pass**

## Evaluator
Separate Evaluator agent (artifacts + rubric only): layout 29 (=), visual 18 (=). +1: the lone palm on
cam2's skyline and the thin trunk through the gate opening are gone. −1: cam3's palms now stand in the
midground among the cypresses, trunks crossing cypress crowns and fronds overlapping round crowns. New
kiosk (cam1) and bench (cam3) show no artifacts but are too small at 640x360 to score. Light unchanged.
Score 62 / 100 (Δ 0): gates pass · layout 29 · visual 18 · web 0 · code health 15.

## Decision
KEEP: gates pass, 62 ≥ 62 − 5 and acceptance passes. Ties the best (62), so previews/best stay.

## Next
Loop 15 (P2): the top penalty (flat hazy light, matte water) is P3 work, so stay on P2: thin palms out of
cam3's cypress midground (no palm crown overlapping a column tree in a low camera's view), then begin the
stylized low-poly signature animals (start with elephants and giraffe, static poses), keeping GLB ≤ 6.8 MB.
