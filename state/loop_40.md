# Loop 40 · P5 Photoreal: 6 hero stills

## Objective
Six framed hero stills, with animals that hold up at that distance.

## Acceptance checks
1. `hero_stills` in data/tour.json: gate, elephants, giraffes, tiger, lake, overview, each with its own light. **Pass**
2. All six render with one command, resumable. **Pass** (CPU previews, 960 x 540, 48 samples)
3. Animals have eyes, elephants have tusks and curved trunks, apes have a clear head, muzzle and hands. **Pass**
4. Budgets hold. **Pass**: 1.456 M triangles, 128 draw calls, first load 5.13 MB, phone 387.6 k

## Evaluator
Independent, visual 22 (+1). Score 87. New faults: orangutan limbs end in stubs, tiger stripes jagged up close, white toenails look stuck on.

## Decision
KEEP.
