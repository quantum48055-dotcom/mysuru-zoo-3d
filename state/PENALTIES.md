# Penalties (ranked by points lost ÷ fix effort)

Loop 9 eval: score 57 / 100 (layout 29, visual 13, web 0, code 15), gates G1 G2 G3 pass (G2 static only).
Both lake islands are now grass-topped mounds with sand rims and seeded tree clumps that cast shadows and
reflect in the water (+1 layout, +1 visual). The bank stair-step is gone in the geometry and colour (one
vertex-coloured terrain material; loop record crops of check_lake bottom-left show a smooth band where loop 8
had 5 m steps) and the cove join is rounded (largest shore turn 32° → 17°), but the Evaluator could not see a
gain at 640×360 and gave no credit, so that row stays at a lower rank.

| Rank | Category | Points lost | Effort | Why | Fix |
|---|---|---|---|---|---|
| 1 | Visual quality | 6 | M | No vegetation on the mainland, flat untextured ground; trees only on the islands (cam1 x~0-640 y~200-360, cam3 x~0-640 y~230-360, check_paths whole frame) | P2: reuse flora.tree for seeded trees and shrubs along paths, spurs, moats, boundary, lake shore; ground noise |
| 2 | Visual quality | 2 | S | Flat hazy light, low contrast, weak shadows (all cams); overhead water matte (check_lake x~0-640 y~100-360) | Lower, stronger sun, slightly lower exposure; glossier water with shore-depth darkening (P3) |
| 3 | Visual + layout | 3 | M | All 12 enclosures identical terracotta trays with one hut and moat (check_paths; cam1 x~110-525 y~115-290); 2 visual + 1 layout | Per-species floors and features from species.json (rock, pool, mud, tall giraffe house) |
| 4 | Visual quality | 1 | S | Zone/context seam a faint colour step (cam1 x~0-250 diagonal; cam3 horizon y~192-200) | Noise-masked blend band at zone edges, or a perimeter tree belt in P2 |
| 5 | Visual quality | 1 | S | Palace flat over-bright white, no arches or stone tone (check_west x~285-360 y~165-198) | Warm stone tint, arch insets |
| 6 | Visual quality | 1 | S | Aviary bare wire frame on a bright white pad (check_lake x~130-180 y~95-112; cam1 x~260-300 y~55-70) | Semi-transparent netting, darker pad or grass inside |
| 7 | Visual quality | 1 | S | Butterfly bridge reads as a thin flat plank, no visible piers or rails (check_lake x~385-505 y~150-195) | Wider, darker deck, visible rails and piers |
| 8 | Visual quality | 2 | M | cam2: plain slab gateway, empty foreground, tiny bust (cam2 x~160-440 y~105-215) | Forecourt paving, bollards, signage plinths, cornice detail (keep scale per user feedback) |
| 9 | Visual quality | 1 | S | Evaluator still reads the bank edge as aliased and the cove as sharp (check_lake x~0-130 y~290-360, x~470-490 y~120-140) although loop 9 removed the steps and rounded the join; likely below 640×360 resolution | Check in a close unscored view next time it matters; no code change planned |
| 10 | Web experience | 25 | M | No browser load time, tour, hotspots, panos or LOD yet | P4–P5 (browser download blocked, see BLOCKERS.md) |
