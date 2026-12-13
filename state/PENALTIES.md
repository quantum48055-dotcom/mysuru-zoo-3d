# Penalties (ranked by points lost ÷ fix effort)

Loop 8 eval: score 55 / 100 (layout 28, visual 12, web 0, code 15), gates G1 G2 G3 pass (G2 static only).
Every enclosure now has a viewing apron and spur off the main loop, a walk reaches the aviary and the
lake shore, and the butterfly island has a timber bridge from the tower cove. The Evaluator read the
bank band as smoothed, but the bank code did not change this loop, so that credit (+1 visual) was
withdrawn and the bank-edge row stays (rank 9). Everything else in the frames is unchanged from loop 7.

| Rank | Category | Points lost | Effort | Why | Fix |
|---|---|---|---|---|---|
| 1 | Visual quality | 6 | M | No vegetation, flat untextured ground (all cams; cam1 x~0-640 y~200-360 and cam3 x~0-640 y~210-360 large empty green fields) | P2: seeded instanced trees and shrubs along paths, spurs, moats, boundary, lake shore; ground noise/texture |
| 2 | Visual quality | 2 | S | Flat hazy light, low contrast, weak shadows (all cams) | Stronger, lower sun, slightly lower exposure; full look-dev in P3 |
| 3 | Visual + layout | 2 | S | Islands still flat tan stains, not mounded; overhead water matte (check_lake x~210-260 y~150-170 and x~320-400 y~185-225; cam3 y~205); counts 1 visual + 1 layout | Raise islands as low mounds with grass tops and a few trees, glossier water with shore-depth darkening |
| 4 | Visual + layout | 3 | M | All 12 enclosures identical terracotta trays with one hut and the same moat (check_paths whole frame; cam1 centre); counts 2 visual + 1 layout | Per-species floors and features from species.json (rock, pool, mud, tall giraffe house) |
| 5 | Visual quality | 1 | S | Zone/context seam still faintly visible as a colour step under contrast (cam1 x~0-250 diagonal; cam3 horizon strip) | Soft 60-100 m noise-masked blend band at zone edges, or a perimeter tree belt in P2 |
| 6 | Visual quality | 2 | M | cam2: plain slab gateway, empty foreground, tiny bust (cam2 centre, unchanged) | Forecourt paving, bollards, signage plinths and gateway cornice/arch detailing (keep scale per user feedback) |
| 7 | Visual quality | 1 | S | Palace flat over-bright white, no arches or stone tone (check_west centre, unchanged) | Warm stone tint, arch insets on the facade |
| 8 | Visual quality | 1 | S | Aviary is a bare wire frame on a bright white pad that pops against the grass (check_lake x~130-180 y~95-112; cam1 x~260-300 y~55-70) | Semi-transparent mesh netting material, darker ground pad or grass inside |
| 9 | Visual quality | 1 | S | Stair-stepped aliased grass/mud edge on the bank and a sharp cusp at the tower cove (check_lake bottom-left x~0-130 y~290-360; check_lake x~480 y~130); unchanged code, evaluator may not resolve it at 640x360 | Build the bank band as smooth geometry or a blurred mask; fillet the cove corner with a larger radius |
| 10 | Visual quality | 1 | S | Butterfly bridge reads as a thin flat plank at this scale, no visible piers or rails (check_lake x~385-505 y~150-195) | Slightly wider deck, darker timber, visible rails and piers so it reads from cam1/check_lake distance |
| 11 | Web experience | 25 | M | No browser load time, tour, hotspots, panos or LOD yet | P4–P5 (browser download blocked, see BLOCKERS.md) |
