# Penalties (ranked by points lost ÷ fix effort)

Loop 5 eval: score 49 / 100, gates G1 G2 G3 pass (G2 static only). Main visitor loop and entrance
plaza added; 24 of 26 layout ids placed.

| Rank | Category | Points lost | Effort | Why | Fix |
|---|---|---|---|---|---|
| 1 | Layout | 3 | S | `lm_chamundi_hills` and `lm_mysore_palace` not built; cam3 horizon empty | Low-poly ridge at (470, −3190) r 1500, palace silhouette at (−1414, 343), named by id |
| 2 | Visual quality | 2 | S | Hard straight green/beige seam where zone ground ends (cam1 top-left and right, cam3 horizon) | Boundary wall/hedge on `zoo_boundary`, or blend the context ground colour |
| 3 | Layout | 1 | S | Butterfly island has no bridge (cam1 lake) | Footbridge deck from the nearest shore |
| 4 | Layout | 1 | S | Visitor loop stops near x 200: aviary and lake shore not on the route | Spur in `layout.json` from the loop's east side to the aviary; re-run check_layout.py |
| 5 | Visual quality | 1 | S | Path pale and low contrast; corners read sharp at distance; apron a pale wedge in cam1 | Darker paving, finer arc step, square the apron to the gate span |
| 6 | Visual quality | 1 | S | Small dark block left of the bust inside the gateway (cam2 centre) | Check bench/planter normals and materials on `plaza_entrance` |
| 7 | Visual quality | 3 | M | All 12 enclosures identical (cam1) | Per-species presets from species.json (rock, mud wallow, tall giraffe house) |
| 8 | Visual quality | 3 | M | Empty cam3 horizon and sparse cam2 forecourt | Far-shore tree line; forecourt props in front of the gate |
| 9 | Visual quality | 2 | M | Lake and islands are flat discs, no bank (cam1 top, cam3) | Bevelled shore ring, islands with a raised rim |
| 10 | Visual quality | 8 | L | No vegetation anywhere, so no scale cues (all cams) | P2: seeded instanced trees along paths, moats, boundary, lake shore |
| 11 | Web experience | 25 | M | No browser load time, tour, hotspots, panos or LOD yet | P4–P5 (browser download blocked, see BLOCKERS.md) |
