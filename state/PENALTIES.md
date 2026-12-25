# Penalties (ranked by points lost ÷ fix effort)

Loop 32 eval: layout 30, visual 17 (+2), web 15, code 15. Budget: 3.6 of 10 MB first load, 103 of 150 draw calls, 1.25 M of 1.5 M triangles (phone 365 k of 400 k).

| Rank | Category | Points lost | Effort | Why | Fix |
|---|---|---|---|---|---|
| 1 | Visual quality | 3 | M | Outer ground is flat untextured colour and the palace stands alone on an empty plane (cam1 surround, check_south, check_west) | Field patches, two-scale colour, scrub and trees outside the boundary, haze |
| 2 | Visual quality | 3 | M | Gate is blank beige slabs with empty sign plates (cam2 centre). Keep scale and look (user, loop 3) | Plinth and cornice mouldings, recessed panels, coursing, lintel frieze |
| 3 | Visual quality | 2 | S | Foliage reads as crumpled paper: large hard shards, blunt cypress tops (cam3 left, close views) | Smaller, more leaf cards, smooth crown normals, tapered tips |
| 4 | Visual quality | 2 | M | Pens are identical rectangles with navy moats, plain white huts, airbrushed pool rims (all pen views) | Wall coping and staining, hut openings and eaves, noisy mud edge, reeds |
| 5 | Visual quality | 1.5 | S | Paths are featureless beige strips with clean kerbs (close_lake, close_walk, cam3) | Aggregate texture, edge dirt, grass over the kerb |
| 6 | Visual quality | 0.5 | S | Grass clumps are darker than the lawn; hard-edged grass strip by the bollards (cam3 foreground, cam2 right) | Match lawn colour, thin the strip |
| 7 | Web experience | 10 | M | No panos yet (5); load time unmeasured, no browser here (5) | Loops 34-36. Load time needs a browser |
