# Loop 29 · P4 WebGL: phone version

## Objective
A light scene for phones, chosen by the viewer, plus a resolution governor for slow devices.

## Acceptance checks
1. Phone scene ≤ 400 k triangles and clearly smaller than the full one, with no visible loss at phone size.
2. The viewer picks it on small touch screens or low memory (or `?quality=phone`), full otherwise.
3. Slow frames lower the resolution, fast frames restore it. Gates pass.

## Results
1. 128,980 triangles (full: 243,382), 1.38 MB (full: 2.10 MB). Side by side in Cycles at 640×360 the two look the same. **Pass**
2. Smoke test run twice, as a desktop and as a 390×844 touch phone: each picks the right scene; the phone draws 23 to 68 calls. **Pass**
3. 60 ms frames lower the pixel ratio, 12 ms frames restore it. **Pass**

Also: portrait screens now keep at least 45° sideways, so the overview shows most markers (the phone run caught this).
G3 now checks the phone scene's triangles too.

## Evaluator
Layout 30, visual 29 (scene unchanged since loop 28). Web 15 (tour, hotspots, LOD), code 15. Score 89 (+5).

## Decision
KEEP.
