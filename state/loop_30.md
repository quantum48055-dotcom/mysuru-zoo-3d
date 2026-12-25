# Loop 30 · P4 WebGL: time of day

## Objective
A morning / golden-hour toggle in the viewer, with the same sun, sky and tone curve as Blender.

## Acceptance checks
1. One button (or T) switches sun, sky, exposure and shadows; smoke test covers both presets.
2. Viewer light matches Blender: same sky, same sun direction, AgX within 5 display levels for 95 % of samples.
3. Every shader the viewer builds compiles. Gates pass.

## Results
1. Works in the desktop and phone runs. The shadow map (4096, phone 2048) is drawn once per preset, not per frame. **Pass**
2. `render/sky.py` bakes Blender's own sky per preset (6 to 7 KB each), used as background, reflections and fill light. `web/agx.js` refits the tone curve: mean error 2.1 levels, 95 % within 5.0; three's built-in curve was 9.5 and 16.5. **Pass**
3. New check: `eval/smoke.mjs` compiles all 14 generated shaders with the Khronos reference compiler (glslang): 0 errors. **Pass**

Bug found and fixed: in Blender the sun lamp and the sky's glow disagreed (lamp from the north-east, glow in the south-east). Both now use the same compass bearing, so shadows in every preview moved. Golden hour retuned (warmer, lower sun).

## Evaluator
Separate Evaluator agent, fresh scale: loop 29 visual 13, loop 30 visual 14. **The old visual scores had drifted upward**, so the last kept score is restated from 89 to 73 on the new scale.
Layout 30, visual 14, web 15, code 15. Score 74 (+1 on the same scale).

## Decision
KEEP.
