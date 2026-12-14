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
   any eval/check camera below 60 m; build check fails the build otherwise.
2. Grouped belt: belt trees in ≥ 25 groups; ≥ 15 % of outer-edge samples (every 5 m, away from the gate)
   have no belt tree within 12 m (open gaps), while ≥ 60 % are still covered (seam stays mostly hidden).
3. Palms and bamboo: ≥ 60 palms and ≥ 20 bamboo clumps, all passing the clearance rules (check_sites).
4. Budgets: draw calls ≤ 110, GLB ≤ 6.2 MB, two builds byte-identical.
5. G1–G3 pass, score ≥ 57 (last kept 62 − 5).

Student scope: ≤ 25 min, build/flora.py only.
