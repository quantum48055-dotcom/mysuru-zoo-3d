# Penalties (ranked by points lost ÷ fix effort)

Loop 31 eval (scale re-set in loop 30): layout 30, visual 15 (+1), web 15, code 15. Budget: 6.8 of 10 MB first load, 95 of 150 draw calls, 335 k of 1.5 M triangles.

| Rank | Category | Points lost | Effort | Why | Fix |
|---|---|---|---|---|---|
| 1 | Visual quality | 3 | M | Trees are smooth faceted balls and cones with no leaf breakup (cam3 left and right, close_lake, close_walk) | Displaced canopies, 3-5 overlapping lobes, light and dark by height, hue jitter |
| 2 | Visual quality | 3 | M | Gate is blank grey slabs with empty plaques (cam2 centre). Keep scale and look (user, loop 3) | Plinth, cornice steps, recessed panels, coursing, warm sandstone variation |
| 3 | Visual quality | 2.5 | M | Outer ground is a featureless khaki plane to a hard horizon (cam1 top left and bottom right, check_south, check_west) | Field patches, scrub and tree clumps, low undulation, distance haze |
| 4 | Visual quality | 2 | M | Pens are identical boxes with flat navy moats, white huts, straight edges (all pen views) | Jittered banks, waterline stain, shallow gradient, hut doors, eaves, wall tint |
| 5 | Visual quality | 1.5 | S | Paving and paths are uniform beige without wear (cam2 foreground, close_walk) | Per-slab tint, edge dirt, darker joints |
| 6 | Visual quality | 1 | S | Grass tufts read as dark, evenly scattered specks (cam3 foreground, close_walk lower right) | Cluster, enlarge, match the lawn colour |
| 7 | Web experience | 10 | M | No panos yet (5); load time unmeasured, no browser here (5) | Loops 34-36. Load time needs a browser |
