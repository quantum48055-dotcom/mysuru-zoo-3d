# Loop 17 · P2 Content

## Carried in
Last kept: loop 16, score 64 (f6e976a). Gates passed, no reverts. Top penalty (3 points, effort M):
all 12 enclosures are identical terracotta trays with one hut and a moat. Loop 16 planned this loop for
per-species floors and features, elephants and giraffes first. User feedback from loop 3 still holds:
keep scale and gateway.

## Objective
Per-species enclosure habitats from data/species.json. Each species gets a "habitat" block (floor type,
pools, mud wallows, boulders, climbing frames, feeder, house height). The flat earth top becomes a
seeded, vertex-coloured floor mesh per enclosure (`floor_<id>`, one terrain-material draw call, so the
draw-call count stays flat) with mottled colour, dipped wallows, boulders, logs and timber frames.
Elephants get a pool and a mud wallow; giraffes a tall house and a raised feeder. Fauna placement keeps
animals off every new feature.

## Acceptance checks
1. All 12 enclosures take their floor from species.json; at least 4 distinct floor types; build report lists them.
2. Both elephant pads have a pool and a wallow; the giraffe house roof is ≥ 7 m above the pad (others 3.6 m);
   each primate pad has a climbing frame.
3. Fauna build check keeps animals clear of pools, wallows, boulders, frames and feeder (G1 fails otherwise).
4. Budgets: draw calls ≤ 115, web GLB ≤ 7.2 MB, two builds byte-identical; G1–G3 pass; score ≥ 59.

Student scope: ≤ 25 min, data/species.json, build/enclosures.py, build/fauna.py (obstacles from enclosures).
