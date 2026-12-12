# Penalties (ranked by points lost ÷ fix effort)

Loop 1 eval: score 15 / 100, gates G1 G2 G3 pass (G2 static only).

| Rank | Category | Points lost | Effort | Why | Fix |
|---|---|---|---|---|---|
| 1 | Layout fidelity | 30 | M | `data/layout.json` has no landmarks or enclosures | Loop 2 research → `ref/brief.md` + layout; Loop 3 skeleton |
| 2 | Visual quality | 30 | L | Only flat zone grounds; previews show a bright untextured plane (cam1 centre) | P1–P3 |
| 3 | Web experience | 5 | S | Load time not measured: no headless Chromium (BLOCKERS.md) | Browser on the machine, or keep static fallback |
| 4 | Web experience | 20 | M | No tour, hotspots, panos or LOD yet | P4–P5 |
| 5 | Code health | 0 | S | (none) | Keep README + ASSETS.md current |
| 6 | Web budget headroom | 0 | S | Vendored three.js is unminified (2.3 MB of the 10 MB initial budget) | Minify in P4 |
