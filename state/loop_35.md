# Loop 35 · P5 Photoreal: 360° views in the viewer

## Objective
A "Look around in 360°" button on every enclosure card opens that enclosure's panorama.

## Acceptance checks
1. All 16 panoramas open from their card, face their subject, turn by drag or arrow keys, zoom by wheel, and Escape goes back.
2. Loaded only on click, so the first load stays ≤ 9.9 MB; total ≤ 25 MB.
3. URLs live in `web/config.json`, so L4 finals replace them without code changes.

## Results
1. 48 smoke checks (open, look around, return) pass on desktop and phone. The heading is checked against the image column under the view centre: within 0.4 % of a turn. **Pass**
2. First load 4.31 MB; all 16 panoramas together 1.41 MB; total 7.86 MB. **Pass**
3. Yes; local paths or https. **Pass**

These are **CPU previews**: 1600 px wide, 16 samples, denoised, about 28 s each. The L4 finals are for the user to render.

## Evaluator
Scene unchanged (0 px). Layout 30, visual 18, web 20 (+5: panos), code 15. Score 83 (+5).

## Decision
KEEP.
