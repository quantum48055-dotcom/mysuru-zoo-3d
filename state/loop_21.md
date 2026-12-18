# Loop 21 · P2 Content

## Carried in
Last kept: loop 20, score 67 (03a2d2f); best 67 (loop 19). Gates passed, no reverts in the last 3 loops.
Top penalty (rank 1, 1 point, effort S): the lake water still reads flat navy-teal in cam1 and the loop 20
wet-mud band shows sawtooth teeth at the 5 m terrain grid. Rank 2 (1 point, S): the aviary is a bare frame on a
grey pad. Budget: initial load 9.831 of 9.9 MB, 119 of 120 draw calls. User feedback from loop 3 still holds:
keep scale and gateway.

Teacher finding: the water meets the bank where the bank is 0.35 m deep, about 7-8 m inside the water rim, so
loop 20's warm 0-6 m shelf sat under the bank and never showed; the wet band (z −0.12 to −0.34, about 4 m wide)
was narrower than one 5 m grid cell, which is what makes the teeth.

## Objective
Lake shore pass two plus aviary netting, at most one new draw call: drive the bank's wet-mud colour from the
distance to the shoreline in metres over a band wider than a grid cell; measure the lake colour rings from the
visible water edge and make the near-shore band a lighter teal-green over the first ~50 m; give the aviary a
semi-transparent net shell and a ring footing so grass shows inside.

## Acceptance checks
1. Wet-mud tone on lake-zone ground set by shoreline distance in metres, ramp ≥ 6 m wide (more than one grid
   cell); check_lake shows a continuous dark edge without isolated teeth along the near shore (x~20-80 y~285-330).
2. Lake rings start at the visible water edge (≥ 7 m in from the rim) with a teal-green band lighter than the
   centre by ≥ 15 levels in check_lake near shore, and the lake body in cam1 (x~310-635 y~45-110) changes
   measurably (mean green or blue differs from loop 20 by ≥ 3 levels near the shore).
3. Aviary: a semi-transparent net shell (4 walls + roof, alpha < 0.5) and a ring footing; check_lake shows
   ground colour inside the aviary instead of the grey pad.
4. Budgets: initial load ≤ 9.9 MB, draw calls ≤ 120, two builds byte-identical; G1–G3 pass; score ≥ 62.

Student scope: ≤ 25 min, build/terrain.py, build/landmarks.py, build/materials.py.

## Results
1. Wet mud now comes from the signed distance to the shoreline in metres (`terrain.shore_dist`), ramping over 11 m
   (+0.5 to −10.5 m), wider than two grid cells; check_lake x~20-80 y~285-330 shows a smooth dark edge, teeth gone
   (per-column jitter of the darkest row 1.71 → 0.67 px). **Pass**
2. Lake rings start at the visible water edge (7 m in from the rim): warm shallows, then a light teal-green band
   over the first ~55 m, then deeper blue-green. check_lake near shore 50/90/99 vs centre 31/69/85 (+21 green);
   cam1 near shore (x~330-600 y~95-108) 103/129/138, was 96/122/134 (+7 green). **Pass**
3. Aviary: semi-transparent net shell (4 walls + roof, alpha 0.28, double-sided, glTF BLEND) and a 1.2 m ring
   footing; check_lake x~135-180 y~95-112 now 82/92/78 (ground through the net), was 122/128/115 (grey pad). **Pass**
4. Initial load 9.845 MB, 120 draw calls (one new primitive: the net), two builds byte-identical, G1, G2 (static),
   G3 pass, score 69. **Pass**

## Evaluator
Separate Evaluator agent: layout 30 (±0), visual 24 (+2): lake rank 1 and aviary rank 2 earned and retired; no new
artifacts; open lake body in cam1 barely moved and the net shows little planting inside (watch row, 0 points).
Score 69 / 100 (Δ +2): gates pass · layout 30 · visual 24 · web 0 · code health 15.

## Decision
KEEP: gates pass, 69 > last kept 67, acceptance passes. New best (69).

## Next
Loop 22 (P2): butterfly bridge (rank 1): wider darker deck, rails and piers merged into the existing bridge object
(no draw calls left: 120 of the 120 target). Then the palace stone tint and arches.
