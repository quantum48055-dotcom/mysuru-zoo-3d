# Loop 24 · P3 Look-dev

## Carried in
Last kept: loop 23, score 72 (7ef3b81), the best so far. Gates passed, no reverts in the last 3 loops.
Top penalty (rank 1, 2 points, M): cam2 shows the plain gateway over a bare, empty foreground; the forecourt is a thin
pale strip and everything nearer than ~45 m is flat context ground (cam2 x~160-440 y~105-215, x~0-640 y~215-360).
Budget: initial load 9.677 of 9.9 MB (about 0.22 MB headroom), 120 of 120 draw calls. User feedback from loop 3 still
holds: keep the scale and the gateway look, so the gate object itself is not touched this loop.

## Objective
Give the entrance a real forecourt with no new draw calls, all inside the existing `plaza_entrance` object (its four
materials: paving, stone, earth, plaster): extend the plaza 16 m further west of the gate, add a 20 m paved approach
walk running west from it past cam2, stone inlay bands (a centre band on the gate axis and cross bands every 6 m) laid
as thin raised strips, a row of stone bollards along both approach edges and across the plaza's outer edge, and two
plain sign plinths (stone base, blank plaster board, no text or logo) flanking the gate's outer face.

## Acceptance checks
1. cam2 foreground (x~0-640 y~215-360) is no longer one flat field: paved approach with visible inlay lines in
   perspective and a bollard row (evaluator, visual); luminance std in x~160-480 y~230-360 up vs loop 23.
2. Gate object unchanged (same vertices); scale and look kept.
3. Draw calls ≤ 120; initial load ≤ 9.9 MB.
4. Two builds byte-identical; G1–G3 pass; score ≥ 67.

Student scope: ≤ 25 min, build/paths.py.

## Results
1. cam2 foreground is now a paved approach: a centre band on the gate axis converging from x~0 y~270 to x~230 y~228,
   cross bands every 6 m, a bollard row on the right (x~473-600 y~207-287), blank sign plinths at both piers.
   Luminance std in x~160-480 y~230-360: 5.5 to 14.3. **Pass**
2. Gate code untouched; piers and lintel differ by 2 isolated px. **Pass**
3. 120 draw calls (unchanged, all new geometry in `plaza_entrance` with its existing four materials); initial load
   9.823 MB (+0.146, about 0.08 MB left), GLB 7.46 MB. **Pass**
4. Two builds byte-identical, G1, G2 (static), G3 pass, score 73. **Pass**
Other views: only check_west (approach end in its corner, 244 px) and cam1 (3 px) moved; flora and props unchanged.

## Evaluator
Separate Evaluator agent: layout 30 (±0), visual 28 (+1): bare-foreground rank mostly retired. New leftovers: the paving
is a flat cool grey with no joints, the "dark red" inlay (earth material) renders pale tan-pink and reads as dirt,
the left foreground (x~0-150 y~300-360) is still empty. No new artifacts.
Score 73 / 100 (Δ +1): gates pass · layout 30 · visual 28 · web 0 · code health 15.

## Decision
KEEP: gates pass, 73 > last kept 72, acceptance passes. New best (73).

## Next
Loop 25 is the NEEDS-YOU midpoint check-in: score curve from loops.csv, cam2 before/after, and the Teacher may spend
≤ 10 min re-planning loops 26-50 (P4 WebGL is blocked on a headless browser; byte headroom is now ~0.08 MB, so the
next content needs a size saving first). Candidate objective: warmer, jointed forecourt paving and the flat ground
(rank 2), paid for by trimming bytes elsewhere.
