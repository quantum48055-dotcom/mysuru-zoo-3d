# Penalties (ranked by points lost ÷ fix effort)

Loop 2 eval: score 15 / 100, gates G1 G2 G3 pass (G2 static only). Layout data now exists
(6 zones, 14 landmarks, 12 enclosures) but none of it is built, so layout fidelity stays 0.

| Rank | Category | Points lost | Effort | Why | Fix |
|---|---|---|---|---|---|
| 1 | Layout fidelity | 30 | M | 26 layout ids, 0 in the GLB (metrics notes list them) | Loop 3 skeleton: ground, lake, gate, bust; P1 blocks out every enclosure as a moated pad named by id |
| 2 | Visual quality | 30 | L | Only six flat zone tiles (cam1: plain green planes, lake zone not yet water) | P1–P3 |
| 3 | Web experience | 5 | S | Load time not measured: no headless Chromium (BLOCKERS.md) | Browser on the machine, or keep static fallback |
| 4 | Web experience | 20 | M | No tour, hotspots, panos or LOD yet | P4–P5 |
| 5 | Layout fidelity (risk) | 0 | M | All in-zoo positions approximate: OSM and the zoo map PDFs unreachable | Swap in OSM geometry if overpass-api.de is ever allowed |
| 6 | Web budget headroom | 0 | S | Vendored three.js is unminified (2.3 MB of the 10 MB initial budget) | Minify in P4 |
