# Penalties (ranked by points lost ÷ fix effort)

Loop 33 eval: layout 30, visual 18 (+1), web 15, code 15. Budget: 4.3 of 10 MB first load, 109 of 150 draw calls, 1.38 M of 1.5 M triangles (phone 395 k of 400 k).

| Rank | Category | Points lost | Effort | Why | Fix |
|---|---|---|---|---|---|
| 1 | Visual quality | 3 | M | Gate is plain untextured slabs with blank sign plinths (cam2 centre). Keep scale and look (user, loop 3) | Plinth and cornice mouldings, recessed panels, stone coursing, sign relief |
| 2 | Visual quality | 2.5 | M | Lawn near the camera smooth and pale, paths featureless (cam3 foreground, close_lake, close_walk) | Small-scale colour noise, denser tufts, aggregate or joints on paths |
| 3 | Visual quality | 2 | S | Crowns look like crumpled faceted lumps, cypresses have jagged spikes (cam3 left, close_lake right) | Smoother normals, more and smaller leaf cards, tapered tips |
| 4 | Visual quality | 2 | M | Pens are identical rectangles with navy moats, perfect ellipse pools, airbrushed wallows (all pen views, cam1) | Murkier water, bank stones and reeds, wall coping, hut detail |
| 5 | Visual quality | 1.5 | M | Orangutan and water-bird enclosures have no animals (found in loop 34) | Orangutans, pelicans and spoonbills in build/fauna.py |
| 6 | Visual quality | 1.5 | S | Fields read as soft colour smears; town is plain boxes (cam1 top, check_lake top, check_west) | Hedge lines, crisper parcels, windows or tint bands on houses |
| 7 | Web experience | 10 | M | No panos yet (5); load time unmeasured, no browser here (5) | Loops 34-36. Load time needs a browser |
