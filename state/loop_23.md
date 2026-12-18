# Loop 23 · P3 Look-dev

## Carried in
Last kept: loop 22, score 71 (b3dd538), the best so far. Gates passed, no reverts in the last 3 loops.
Top penalty (rank 1, 1 point, S): the drab grey-olive context ground meets the greener zoo ground in a visible colour
step (cam1 x~0-300 y~0-130), the straight east seam still shows (cam1 x~380-640 y~150-360), and in the low views
the context plane is a large dull grey-green field (check_west, check_south x~0-640 y~200-360). Budget: initial load
9.880 of 9.9 MB (about 0.02 MB left), 120 of 120 draw calls. User feedback from loop 3 still holds: keep scale and gateway.

## Objective
Remove the zone/context seam and warm the context ground with no new draw calls, paying for it with a size saving:
every zone ground becomes vertex-coloured (the existing terrain material): a faint seeded lawn mottle, and a
noise-varied blend band (70 m ± 55 %) along the outer edge of the zone union that reaches the context colour exactly
at the edge. Flat zones (no lake dip) move from a 5 m to a 10 m grid, which pays for the colour attribute. The context
preset warms from 0.28/0.30/0.16 to 0.31/0.29/0.15 (dry grass).

## Acceptance checks
1. Seam: zone ground vertices on the outer zone edge carry exactly the context colour; cam1 x~0-300 y~0-130 shows no
   straight colour step where context meets zoo ground (evaluator, visual).
2. Warmer context: check_west and check_south ground (x~0-640 y~200-360) R−B up by ≥ 5 levels vs loop 22.
3. Size: initial load drops by ≥ 0.1 MB (headroom for later loops); draw calls ≤ 120.
4. Two builds byte-identical; G1–G3 pass; score ≥ 66.

Student scope: ≤ 25 min, build/terrain.py, build/materials.py.

## Results
1. Seam: zone grounds now all use the vertex-coloured terrain material; vertices on the outer zone edge take the
   context colour exactly and blend inwards over a 70 m ± 55 % noise band. cam1 west edge y75: loop 22 jumped G−R 2 to 8
   within one 4 px cell at x~220-224, now a ramp from −2 to 7 over x~228-268; the east step at x~484-492 y280 is a soft
   ramp too; check_paths and check_lake show the same. **Pass**
2. Context warmer: check_west R−B 11.3 to 18.2 (+7.0), check_south 11.9 to 18.7 (+6.8). **Pass**
3. Initial load 9.677 MB (was 9.880, −0.20 MB), GLB 7.31 MB, 120 draw calls (unchanged). Flat zones z01-z03 on a
   10 m grid: 308 KB to 105 KB with colour. **Pass**
4. Two builds byte-identical, G1, G2 (static), G3 pass, score 72. **Pass**

## Evaluator
Separate Evaluator agent: layout 30 (±0), visual 27 (+1): seam rank retired; context field warmer but still
featureless; lawn mottle not visible at 640x360; the blend band takes the green out of the outer zoo lawn (reads as
dry grass, watch row at 0 points). Only hue changed (no pixel moved more than 20 levels in brightness); no new artifacts.
Score 72 / 100 (Δ +1): gates pass · layout 30 · visual 27 · web 0 · code health 15.

## Decision
KEEP: gates pass, 72 > last kept 71, acceptance passes. New best (72).

## Next
Loop 24: gateway forecourt (new rank 1): forecourt paving, bollards, signage plinths merged into existing objects
(keep gateway scale and look per user feedback). About 0.22 MB of size headroom now; still 0 draw calls spare.
Loop 25 is the NEEDS-YOU midpoint check-in (score curve).
