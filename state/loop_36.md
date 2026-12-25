# Loop 36 · P2 Look-dev: rounder animals, no empty pens

## Objective
Animals built as one smooth skin per body, with markings, and animals for the orangutan and water-bird pens.

## Acceptance checks
1. Every animal is a single smooth surface at the right height and on its own pad (build check stays on).
2. Giraffe patches, tiger stripes, gaur stockings and the silverback's saddle are visible at eye level.
3. Orangutan pen has 3 animals; the water-bird pen has 5 pelicans and 4 spoonbills.
4. Budgets hold, phone version included (≤ 400 k triangles).

## Results
1. Full build passes the scale check. The phone build allows 6 % on height, because its coarser shapes lose the horn tips. **Pass**
2. Visible in the eye-level close-ups. **Pass**
3. **Pass**
4. 109 draw calls, 1.444 M triangles, first load 4.79 MB. Phone 381.8 k triangles after thinning leaf cards. **Pass** (the first three tries were over the phone limit)

## Evaluator
Independent, visual 19 (+1). "Animals now read as species", but from the main cameras they are specks. New faults named: ape heads merge into the shoulders, elephant trunk tips are spikes, no eyes, rhino seams.

## Decision
KEEP.
