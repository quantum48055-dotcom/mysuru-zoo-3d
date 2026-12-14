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

## Results
1. All 12 enclosures take their floor from species.json: 4 floor types (mud 2, dry 3, grass 6, sand 1);
   HABITAT_REPORT in the build log lists them. **Pass**
2. Both elephant pads have a pool and a wallow; giraffe house walls 7.4 m (roof top 7.8 m) above the pad,
   others 3.2 m (roof 3.6 m); gorilla, chimpanzee and orangutan pads each have a climbing frame. **Pass**
3. fauna.fits() now takes enclosures.obstacles_world() (pools, wallows, boulders, logs, frames, feeder,
   house); all 8 animals placed and checked. **Pass**
4. Web GLB 7.12 MB (≤ 7.2), two builds byte-identical, G1, G2 (static), G3 pass, score 66 ≥ 59. Draw-call
   estimate 118, over the 115 target (spec limit 150): the estimate counts unique GLB meshes, and the
   pools now make enclosure meshes unique so gltf-transform dedup no longer shares them. Per node the count
   is flat (each enclosure is still 5 primitives: 4 shell + 1 floor). **Partial**
   Watch: initial load is 9.49 of the 10 MB budget; later loops should trim (floor grid, meshopt in P4).
   First build had a wallow dipping through the retaining wall top (pale shard); walls now stop 0.5 m down.

## Evaluator
Separate Evaluator agent (artifacts + rubric only): layout 30 (+1), visual 21 (+1). The identical trays are
gone; floors read as grass, sand, dry and mud in cam1, mottling is real. One point held for crude features
(blurry wallows with a blocky core, flat pool discs, feeder reads as a lamp post, frames are specks).
No floaters, black faces or z-fighting. Score 66 / 100 (Δ +2): gates pass · layout 30 · visual 21 · web 0 ·
code health 15.

## Decision
KEEP: gates pass, 66 > 64. Acceptance 3 of 4 (draw-call estimate 118 > 115 target). New best (66).

## Next
Loop 18 (P2): remaining signature animals (rhinos, hippo, white tiger, gorilla, chimpanzee, gaur) in
fauna_zNN, sized to read at 640x360; keep GLB ≤ 7.5 MB and initial load ≤ 10 MB. If budget is tight,
coarsen the floor grid (CELL 2 → 3 m) first.
