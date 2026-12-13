# Penalties (ranked by points lost ÷ fix effort)

Loop 4 eval: score 46 / 100, gates G1 G2 G3 pass (G2 static only). 12 moated enclosures and 8
landmark blockouts added; 23 of 26 layout ids placed.

| Rank | Category | Points lost | Effort | Why | Fix |
|---|---|---|---|---|---|
| 1 | Layout + visual | ~4 | S | No `lm_main_path`: no visitor loop (cam1), nothing leads from the gate to the bust (cam2) | Loop 5: 5 m paved ribbon along its points, a few cm above ground, plus an approach plaza gate → bust |
| 2 | Visual quality | ~3 | S | Hard straight green/beige seam at the zone edge; flat single-colour grounds (cam1) | Boundary wall or hedge on `zoo_boundary.rect`; noise/colour variation in ground shaders |
| 3 | Layout | ~2 | S | `lm_chamundi_hills` missing; cam3 horizon empty | Low-poly ridge at its pos; distant tree line to the NE |
| 4 | Visual quality | ~2 | S | Lake a flat disc with no bank, white grazing strip (cam3) | Sloped shore ring, darker and slightly rougher water |
| 5 | Layout | ~2 | S | Butterfly island has no bridge; islands bare; palace backdrop missing | Footbridge to the nearest shore; domed island tops with trees; palace silhouette box-out |
| 6 | Visual quality | ~2 | S | cam2 forecourt empty; gate blockout unchanged | Paved plaza with kerbs, benches, planters (keep the gate itself: user approved it) |
| 7 | Visual quality | ~6 | M | No vegetation anywhere, so no scale cues (all cams) | P2: seeded instanced trees along paths, moats, boundary and lake shore |
| 8 | Layout + visual | ~3 | M | All 12 enclosures identical | Per-species presets from species.json (floor, rocks, pool, tall giraffe house) |
| 9 | Web experience | 25 | M | No browser load time, tour, hotspots, panos or LOD yet | P4–P5 (browser download blocked, see BLOCKERS.md) |
