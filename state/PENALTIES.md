# Penalties (ranked by points lost ÷ fix effort)

Loop 3 eval: score 24 / 100, gates G1 G2 G3 pass (G2 static only). Walking skeleton built: zone
grounds with the Karanji Lake basin and water, context ground, entrance gateway, founder's bust.

| Rank | Category | Points lost | Effort | Why | Fix |
|---|---|---|---|---|---|
| 1 | Layout fidelity | 26 | S–M | 3 of 26 layout ids placed; all 12 enclosures and 9 point landmarks missing (metrics notes) | Loop 4: moated enclosure pads + landmark blocks at their pos, named by id; then main path ribbon |
| 2 | Visual quality | ~8 | S | cam2 foreground: no path to the gate; cam1/cam3: no scale cues | Main path ribbon from `lm_main_path` points (P1) |
| 3 | Visual quality | ~5 | M | cam1 lake is a flat disc with no bank; cam3 lake reads as a white strip at grazing angle | Shore band material + darker, slightly rougher water; tune with look-dev (P3) |
| 4 | Visual quality | ~5 | M | cam3 empty horizon: no Chamundi Hills | Chamundi backdrop landmark (P1) |
| 5 | Web experience | 5 | S | Load time not measured: no headless Chromium (BLOCKERS.md) | Browser on the machine, or keep static fallback |
| 6 | Web experience | 20 | M | No tour, hotspots, panos or LOD yet | P4–P5 |
| 7 | Visual quality | ~10 | L | Untextured blockout materials, hard zone/context edges | P2–P3 material factory, flora |
| 8 | Layout fidelity (risk) | 0 | M | In-zoo positions approximate (OSM unreachable) | Swap in OSM geometry if overpass-api.de is allowed |
| 9 | Code health (risk) | 0 | S | UV spheres export non-deterministically with pip bpy 5.3.1 | Build curved parts from frustums/cones until the cause is found |
