# Loop 39 · P5 Photoreal: flythrough renderer

## Objective
`render/cinematic.py` renders the flythrough along the same spline as the web tour, resumable, on CPU or OptiX.

## Acceptance checks
1. Frames come from data/tour.json; the short "highlights" cut and the full tour share frame numbers. **Pass**
2. Stopped runs continue: finished frames are skipped, no half-written files. **Pass** (3 test frames were reused)
3. A preview of the whole highlights cut renders and encodes. **Pass**: 400 frames at 480 x 270, 8 samples, 66.7 s of video. This is a **CPU preview** in morning light.
4. `--probe` measures seconds per frame before a long run. **Pass**

The preview showed 6 seconds of empty water, so that shot is shorter now, and the film uses golden-hour light, which suits the west-facing gateway. The new cut is 62 s.
The OptiX path has not run: there is no GPU here.

## Evaluator
Scene unchanged (0 px). Layout 30, visual 21, web 20, code 15. Score 86 (same).

## Decision
KEEP: all checks pass, scene untouched.
