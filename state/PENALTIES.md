# Penalties (ranked by points lost ÷ fix effort)

Loop 7 eval: score 53 / 100, gates G1 G2 G3 pass (G2 static only). Karanji Lake has an irregular
shoreline with mud banks, the watch tower stands on dry shore, islands are irregular mounds, and the
context ground reaches 25 km so no background line shows past it.

| Rank | Category | Points lost | Effort | Why | Fix |
|---|---|---|---|---|---|
| 1 | Visual quality | 6 | M | No vegetation, flat untextured ground (all cams; cam1 and cam3 large empty green fields) | P2: seeded instanced trees and shrubs along paths, moats, boundary, lake shore; ground noise/texture |
| 2 | Visual quality | 2 | S | Zone/context seam still a straight colour step (cam1 x~0-250 diagonal and x~490-640 y~140-240 under contrast; cam3 horizon strip) | Soft 60-100 m noise-masked blend band at zone edges, or a perimeter tree belt in P2 |
| 3 | Visual quality | 2 | S | Flat hazy light, low contrast, weak shadows (all cams) | Stronger, lower sun, slightly lower exposure; full look-dev in P3 |
| 4 | Visual + layout | 2 | S | Islands flat tan stains, not mounded; butterfly island has no bridge; overhead water matte (check_lake islands and water; cam3 y~205); counts 1 visual + 1 layout | Raise islands as low mounds with grass tops, add a footbridge from the east shore to the butterfly island, glossier water with shore-depth darkening |
| 5 | Visual + layout | 3 | M | All 12 enclosures identical terracotta trays with the same moat (cam1 centre); counts 2 visual + 1 layout | Per-species floors and features from species.json (rock, pool, mud, tall giraffe house) |
| 6 | Layout fidelity | 2 | M | Visitor loop still has no spurs to enclosures, aviary or lake shore (cam1 path loop) | Add spur polylines in layout.json, re-run check_layout.py |
| 7 | Visual quality | 1 | S | New stair-stepped aliased grass/sand edge on the bank and a sharp cusp at the tower cove (check_lake bottom-left x~0-130 y~290-360; check_lake x~480 y~130) | Build the bank band as smooth geometry or a higher-res/blurred mask; fillet the cove corner with a larger radius |
| 8 | Visual quality | 2 | M | cam2: plain slab gateway, empty foreground, tiny bust (cam2 centre, unchanged) | Forecourt paving, bollards, signage plinths and gateway cornice/arch detailing (keep scale per user feedback) |
| 9 | Visual quality | 1 | S | Palace flat over-bright white, no arches or stone tone (check_west centre, unchanged) | Warm stone tint, arch insets on the facade |
| 10 | Visual quality | 1 | S | Aviary is a bare wire frame on a bright white pad that pops against the grass (check_lake x~130-180 y~95-112; cam1 x~260-300 y~55-70) | Semi-transparent mesh netting material, darker ground pad or grass inside |
| 11 | Web experience | 25 | M | No browser load time, tour, hotspots, panos or LOD yet | P4–P5 (browser download blocked, see BLOCKERS.md) |
