# Penalties (ranked by points lost ÷ fix effort)

Loop 6 eval: score 51 / 100, gates G1 G2 G3 pass (G2 static only). Chamundi Hills and Mysore Palace
backdrops added (26 of 26 layout ids placed); seam colour step softened.

| Rank | Category | Points lost | Effort | Why | Fix |
|---|---|---|---|---|---|
| 1 | Visual quality | 2 | S | Zone/context seam softened but still a straight line (cam1 x≈25 and x≈455 y≈300, cam3 horizon strip) | Soft blend band (vertex colour or noise mask, 60–100 m) at the zone edges, or a perimeter tree belt in P2 |
| 2 | Visual quality | 1 | S | Thin blue line where the context ground ends (check_west horizon, row ≈183) | Grow `CONTEXT_RECT` well past the backdrops (or a sunk far ring) so the edge is below the horizon |
| 3 | Visual quality | 1 | S | Palace flat over-bright white, no arches (check_west) | Warm stone tint, arch insets on the facade |
| 4 | Visual quality | 2 | S | Flat hazy light, low contrast, weak shadows (all cams) | Stronger sun, slightly lower exposure; full look-dev in P3 |
| 5 | Visual + layout | 4 | M | Lake a perfect ellipse with disc islands, matte water, no banks (cam1 top right, cam3) | Irregular shoreline polygon, sloped banks, mounded islands; glossier water |
| 6 | Visual + layout | 4 | M | All 12 enclosures identical terracotta trays (cam1) | Per-species floors and features from species.json (rock, pool, mud, tall giraffe house) |
| 7 | Layout | 2 | M | Visitor loop has no spurs to enclosures, aviary or lake shore (cam1) | Spurs in `layout.json`, re-run check_layout.py |
| 8 | Visual quality | 2 | M | cam2: plain slab gateway, empty foreground, tiny bust | Forecourt props and gateway detailing (keep scale per user feedback) |
| 9 | Visual quality | 6 | M | No vegetation, flat untextured ground (all cams) | P2: seeded instanced trees and shrubs along paths, moats, boundary, lake shore |
| 10 | Web experience | 25 | M | No browser load time, tour, hotspots, panos or LOD yet | P4–P5 (browser download blocked, see BLOCKERS.md) |
