# Loop 20 · P2 Content

## Carried in
Last kept: loop 19, score 67 (9a23e98); best 67 (loop 19). Gates passed, no reverts in the last 3 loops.
Top penalty (rank 1, 1 point, effort S): near Karanji Lake water is a flat dark navy with no shore-depth
darkening and no visible shoreline edge (check_lake y~240-360). Watch row 8: wallow puddles are hard-edged
flat discs that read as holes; logs read navy-grey. Budget: initial load 9.827 of 10 MB (target 9.9), 119
draw calls (target 120). User feedback from loop 3 still holds: keep scale and gateway.

## Objective
Lake shore and water pass, no new draw calls: lake water colour driven by distance from the shore in metres
(warm shallow band over mud, teal-green shelf, blue-green mid, deep centre) with a low-frequency seeded colour
drift so the near water is not one flat tone; a dark wet-mud band at the lake waterline on the bank (terrain
vertex colours) so the shoreline edge reads. Same pass, small: puddles fade from wet mud at the rim to water at
the centre and sit on a shallow dish; logs get a warm mid-brown bark tone.

## Acceptance checks
1. Lake water has ≥ 6 colour rings set by shore distance in metres (shallow band ≤ 10 m wide is visibly warmer
   and lighter than the deep centre), plus a seeded colour drift; segments reduced so the vertex count does not
   grow by more than 300.
2. Lake-bank vertices near the waterline (z about −0.25 to −0.5) take a dark wet-mud tone, between the pale
   bank and the water; check_lake shows a darker edge line along the shore.
3. Puddles: rim colour matches the wet wallow heart, centre is the water colour; logs mean tone is warm brown
   (R > G > B) in check_asian_elephants / check_tiger.
4. Budgets: initial load ≤ 9.9 MB, draw calls ≤ 120, two builds byte-identical; G1–G3 pass; score ≥ 62.

Student scope: ≤ 25 min, build/terrain.py, build/enclosures.py.

## Results
Session paused by a usage limit after the first evaluator attempt (no other loop started); resumed and scored once.
1. Lake water has 6 rings set by distance from the rim (0, 6, 15, 32, 60, 110 m) plus the centre, warm shallow
   shelf to deep blue-green, seeded colour drift past 5 m; 240 segments keep the vertex count of the old 4 x 360. **Pass**
2. Bank vertices darken to wet mud from z −0.12 to the waterline; check_lake shows a dark edge along the shore
   instead of the pale sand step (on the 5 m terrain grid it shows sawtooth teeth). **Pass (teeth)**
3. Puddles fade from a wet-mud rim to the water colour (edge step ~25 → ~16 levels); logs 60/55/51, warm brown. **Pass**
4. Initial load 9.831 MB, 119 draw calls, two builds byte-identical, G1, G2 (static), G3 pass, score 67. **Pass**

## Evaluator
Separate Evaluator agent: layout 30 (±0), visual 22 (±0). Rank-1 point not credited: the lake change shows in
cam1 only as a 1–2 px darker rim; open water still reads flat navy-teal; new sawtooth teeth on the mud band.
Score 67 / 100 (Δ 0): gates pass · layout 30 · visual 22 · web 0 · code health 15.

## Decision
KEEP: gates pass, 67 ≥ last kept 67 − 5, acceptance passes. Best stays loop 19 (67, not higher).

## Next
Loop 21 (P2): lake rank 1 again: smooth the mud band (shore-distance field or a denser shoreline ring instead of
the 5 m grid) and make the near-shore teal strong enough to show in cam1 (x~310-635 y~45-110). Then aviary netting.
