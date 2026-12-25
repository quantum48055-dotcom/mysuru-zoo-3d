# Loop 32 · Look-dev: leafy trees as instances

## Objective
Replace the balloon trees with leafy prototypes and draw every plant as a GPU instance.

## Acceptance checks
1. New plant kit: 20 seeded prototypes with leaf cards from an atlas drawn in code; every plant shares one of them.
2. Denser belt and lake-shore rows (two to three deep) and groves on the open lawns, same clearance checks.
3. ≤ 1.5 M triangles, phone ≤ 400 k, ≤ 120 draw calls, first load ≤ 9.9 MB; deterministic; all shaders compile.

## Results
1. `build/treekit.py` and `textures.leaf_atlas`. 1,104 trees, 1,090 shrubs, 3,206 grass patches are instances. **Pass**
2. Belt 378 → 656 trees, 87 grove trees. **Pass**
3. 1.254 M triangles, phone 365 k, 103 draw calls. Web GLB 5.83 → **2.70 MB**, first load 3.65 MB. **Pass**

The phone scene now comes from its own `--lite` build. The first try had 452 k phone triangles; the check caught it.

## Evaluator
Separate Evaluator: visual 17 (+2). Layout 30, web 15, code 15. Score 77 (+2).

## Decision
KEEP.
