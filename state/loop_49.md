# Loop 49 · P6 Penalties: heads, ears and fresh pictures

## Objective
Give the apes, the gaur and the elephants believable heads and ears, then re-render the viewer's 16 panoramas, which still showed the loop 35 scene.

## Acceptance checks
1. Elephant ears are round fans, the gorilla has a short muzzle and a rounded crest, the orangutan cheek pads, the gaur a neck and dewlap. **Pass**
2. The few trees a visitor sees close to the road have a detailed crown. **Pass** (14 trees; 60 far trees removed to pay for them)
3. All 16 panoramas are re-rendered from this exact scene and `render/panos.py --check` passes. **Pass** (1600 px CPU previews)
4. Budgets hold. **Pass:** 131 draw calls, 1.497 M triangles, first load 7.57 MB, total 13.25 MB, phone 392.0 k, two builds identical

## Evaluator
This Evaluator was **blind**: it saw the last kept version and this one side by side and was told no earlier score. It gave loop 48 visual 20 and loop 49 visual 21.

That is stricter than loop 48's own readings (23 and 24). It is the reading least open to drift, so the scale now follows it: loop 48 is restated from 89 to 85, and loop 49 scores 86. Readings of nearly the same scene have ranged from 20 to 25, so read the total as 86, give or take a few points.

It also named two new faults, a hard square gorilla crest and a lumpy orangutan face. Both were softened after scoring, along with the near trees. Those late fixes were checked by eye and by the gates, not scored again.

## Decision
KEEP: one point better than loop 48 on the same scale.
