# Penalties (ranked by points lost ÷ fix effort)

Loop 30 re-baseline: the Evaluator set the visual scale fresh (30 = portfolio-ready unchanged, 20 = clean low-poly scene with missing material detail, 10 = blockout) and scored loop 29 at 13 and loop 30 at 14. Earlier 29s had drifted. Budget is no longer the limit: 3.0 of 10 MB, 83 of 150 draw calls, 243 k of 1.5 M triangles.

| Rank | Category | Points lost | Effort | Why | Fix |
|---|---|---|---|---|---|
| 1 | Visual quality | 4 | M | Bare lawn: one flat green fill (cam3 lower right, cam1 centre and foreground) | Grass tufts near paths and cameras, 2-3 scales of vertex-colour noise, worn edges along kerbs |
| 2 | Visual quality | 3 | M | Blank gateway: plain boxes, no joints, empty sign panels (cam2 centre). Keep scale and look (user, loop 3) | Plinth, cornice steps, recessed panels, stone courses, lamps, gate leaves; same outline |
| 3 | Visual quality | 3 | M | Lollipop trees: faceted single blobs with polygon silhouettes (cam3 left and right, cam2 skyline) | 4-8 displaced leaf clumps per crown, branch forks, dark undersides, colour jitter |
| 4 | Visual quality | 2.5 | M | Empty surroundings and hard horizon (cam1 top and left, check_south, check_west, check_lake) | Scrub and trees to about 1 km, field patches, low ridges, distance haze |
| 5 | Visual quality | 2 | M | Enclosures read as trays: rectangular slabs, navy moats, elliptical pools, few props (all pens) | Irregular banks, reeds, rock clusters, grass, wall coping, railings |
| 6 | Visual quality | 1.5 | S | Uniform paving and paths, plastic-looking red bands (cam2 foreground, cam3 path) | Per-slab tint, edge grass, planters, people for scale |
| 7 | Web experience | 10 | M | No panos yet (5); load time unmeasured, no browser here (5) | Loops 34-36 panos. Load time needs a browser |
| 8 | Visual quality (watch) | 0 | S | Tree shadows cross pens and hide an Indian rhino (check_indian_rhino right) | Move animals out of the tree shadows or thin trees on the sunny side |
