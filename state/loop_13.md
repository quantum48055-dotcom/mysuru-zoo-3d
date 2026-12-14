# Loop 13 · P2 Content

## Carried in
Last kept: loop 12, score 62 (86f30ad). Gates passed, no reverts, so this loop takes the loop 12 hint:
penalty rank 3 (row jitter put a tall columnar tree in cam3's left foreground, −1), the straight-belt half
of rank 9, then the phase item (palms, bamboo). GLB 5.96 MB, 102 draw calls; the perimeter belt holds 497
of 808 mainland trees, so it is where the size for palms and bamboo comes from. User feedback from loop 3
still holds: keep scale and gateway (nothing new within 45 m of the gate or in cam2's corridor).

## Objective
Camera clearance, a grouped perimeter belt, and the first palms and bamboo. No tree trunk or crown stands
within a clearance radius of a low camera position. The outer belt becomes irregular groups (3–7 trees
scattered across the edge band) separated by open gaps instead of two staggered jittered rows. Coconut
palms (leaning ringed trunk, drooping folded fronds) stand in small groups along the Karanji lakeside walk
and the main loop; bamboo clumps (vase of plumes over a few culms) stand beside the moats. All plants go
into the existing per-zone flora objects (no new draw calls).

## Acceptance checks
1. Camera clearance: no mainland tree, palm or bamboo within 35 m (trunk distance minus crown radius) of
   any eval/check camera below 60 m; build check fails the build otherwise. (Amended mid-loop: the 35 m
   radius alone left cam3's column tree in place, since it stands 50 m out, so a foreground view-cone
   keep-out was added: no crown inside a low camera's half FOV + 5° within 70 m.)
2. Grouped belt: belt trees in ≥ 25 groups; ≥ 15 % of outer-edge samples (every 5 m, away from the gate)
   have no belt tree within 12 m (open gaps), while ≥ 60 % are still covered (seam stays mostly hidden).
3. Palms and bamboo: ≥ 60 palms and ≥ 20 bamboo clumps, all passing the clearance rules (check_sites).
4. Budgets: draw calls ≤ 110, GLB ≤ 6.2 MB, two builds byte-identical.
5. G1–G3 pass, score ≥ 57 (last kept 62 − 5).

Student scope: ≤ 25 min, build/flora.py only.

## Results
1. Camera clearance: nearest crown rim to a low camera 36.3 m (≥ 35); 11 plants dropped by the radius and
   view-cone rules; check_sites enforces both. cam3's foreground column tree is gone. **Pass**
2. Grouped belt: 378 belt trees (was 497) in 120 groups; 20.2 % of outer-edge samples open (≥ 15 %), 79.8 %
   covered (≥ 60 %). **Pass**
3. Palms and bamboo: 71 palms (lakeside walk and main loop groups), 38 bamboo clumps beside the moats, all
   through check_sites. **Pass**
4. 102 draw calls (≤ 110), GLB 6.17 MB (≤ 6.2), two builds byte-identical. Mainland trees 808 → 792. **Pass**
5. G1, G2 (static), G3 pass; score 62 ≥ 57. **Pass**

## Evaluator
Separate Evaluator agent (artifacts + rubric only): layout 29 (=), visual 18 (=). Loop 12 rank 3 retired (+1):
cam3 foreground tree and the crown over the path edge are gone. −1 new: a lone thin palm over the cam2
boundary wall on the skyline with pale frond tips, and palm crowns crowding neighbouring trees at cam3's
left edge. Belts in cam1 now break into clumps with gaps, but the north lake-shore belt is still one tree
deep and the ground still flat, so rank 9 stays; the thinner east belt shows more zone seam (folded into
rank 7). Bamboo is not identifiable at 640x360; close-ups show plume blobs on thin stalks (watch item).
Score 62 / 100 (Δ 0): gates pass · layout 29 · visual 18 · web 0 · code health 15.

## Decision
KEEP: gates pass, 62 ≥ 62 − 5 and acceptance passes. Not a new best (ties loops 11 and 12), so previews/best stay.

## Next
Loop 14 (P2): palm placement (keep palms off the cam2 skyline beyond the wall, give palm groups clearance
from broadleaf crowns), fuller bamboo plumes, then fences, benches, kiosks and plain species signage per the
phase plan. GLB is 6.17 MB, so new props need instancing-friendly, low-vertex meshes.
