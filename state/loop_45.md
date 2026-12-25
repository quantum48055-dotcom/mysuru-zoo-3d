# Loop 45 · P6 Penalties: lived-in pens and a real-looking town

## Objective
Remove the "bare rectangles, stained wallows, plain boxes" penalties.

## Acceptance checks
1. Every pen has shade trees and shrubs, clear of animals, ponds, house and the 360° views. **Pass**: 121 plants
2. Wallows have a churned rim, hoof prints and a larger wet centre; worn trails link house, water and feeding places. **Pass**
3. Town houses have windows, doors and roof rooms, with garden trees between them. **Pass**
4. Budgets hold. **Pass** at the third try: 130 draw calls, 1.483 M triangles, first load 5.73 MB, phone 395.2 k

## Evaluator
Independent, visual 25 (+1). Score 90. It noted three trees in bad spots (hiding the lake-side pavilion, a hut roof and a wallow). They were moved after scoring by a rule that keeps trees off the visitor side; the score was not raised for that.

## Decision
KEEP.
