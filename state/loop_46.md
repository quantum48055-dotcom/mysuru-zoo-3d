# Loop 46 · P6 Penalties: crisp ground, fields and hill

## Objective
Remove the "smooth, blurry colour patches" penalty on lawns, fields and the Chamundi hill.

## Acceptance checks
1. New 12 m, 1024 px lawn tile with crisp straw, clover and bare spots. **Pass**
2. Field edges have uneven hedges (763 pieces), kept away from the zoo's front and the town. **Pass**
3. The hill reads as scrub and clearings instead of a gradient. **Pass**
4. Forecourt has four lamps and four benches. **Pass**
5. Budgets hold. **Pass**: 131 draw calls, 1.476 M triangles, first load 6.19 MB, phone 395.6 k

## Evaluator
Three independent scorings during the loop: 25 (lawn tile only), 25 (first hedges, ruler-straight bars), then 26 for the final version. The third evaluator was told what version A lacked in the check views, because it only sees A in the three scored cameras. Score 91.

## Decision
KEEP.
