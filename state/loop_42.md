# Loop 42 · P5/P6 Light: afternoon sun, clouds and livelier lawns

## Objective
Light the west-facing gateway, add soft clouds, and break up the smooth lawns.

## Acceptance checks
1. New default preset "afternoon": sun from the west-north-west, warmer and brighter. Morning and golden hour stay in the viewer's light button. **Pass**
2. Clouds come from the same sky setup in Cycles and in the baked viewer sky. **Pass**
3. Lawn colour varies at 8 to 13 m scale with a few trodden spots; grass texture has more contrast. **Pass**
4. Forecourt has one joint pattern instead of two, and the red bands have stone texture. **Pass**
5. Budgets hold. **Pass**: 127 draw calls, 1.456 M triangles, first load 5.19 MB, phone 387.4 k

Animals keep the spots they were placed at for the morning light (`placement` in lighting.json).

## Evaluator
Independent, visual 23 (+1). Score 88. New faults: weak bollard shadows, blotchy cloud reflections on the lake from above.

## Decision
KEEP.
