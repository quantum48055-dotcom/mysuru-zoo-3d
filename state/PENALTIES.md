# Penalties (ranked by points lost ÷ fix effort)

Loop 10 eval: score 60 / 100 (layout 29, visual 16, web 0, code 15), gates G1 G2 G3 pass (G2 static only).
The mainland now has 823 seeded shade trees (rows along the main loop, rings around every moated enclosure,
rows along the lakeside walk, a staggered belt over the outer zone edge) that cast shadows: the old
"no vegetation" row (−6) is down to −2 (rank 8) plus −2 for the toy-like faceted canopies (rank 1). The
Evaluator dropped the old bank stair-step row (check_lake now reads smooth). Loop record note: the trees
already have two crown shapes, two foliage tones and 8–14 m heights; the Evaluator still reads them as one
model, so rank 1's fix is stronger variety (smooth shading, hue jitter) rather than a new kit. Trunks keep
≥ 2 m from every kerb (build check); what reads as "on path edges" in check_paths is crown overhang.
GLB grew 2.5 → 5.1 MB (initial load 7.5 / 10 MB): P4 instancing + meshopt should bring trees back down.

| Rank | Category | Points lost | Effort | Why | Fix |
|---|---|---|---|---|---|
| 1 | Visual quality | 2 | S | All trees are one faceted icosphere-canopy model, same hue and size, hard flat facets read low-poly toy rather than stylized-realistic (cam3 x~0-260 y~185-310; cam2 x~245-370 y~150-200) | Smooth-shade or subdivide canopies, 2-3 canopy variants, random scale/rotation/hue jitter per seed |
| 2 | Visual quality | 2 | S | Flat hazy light, washed sky and low contrast in all cams; tree shadows help but overall image still grey (cam1 x~0-640 y~0-360; cam2 sky x~0-640 y~0-180); overhead water matte (check_lake x~0-640 y~100-360) | Lower, stronger sun, slightly lower exposure; glossier water with shore-depth darkening |
| 3 | Visual + layout | 3 | M | All 12 enclosures identical terracotta trays with one hut and moat (check_paths x~0-640 y~60-360; cam1 x~110-525 y~115-290); 2 visual + 1 layout | Per-species floors and features from species.json (rock, pool, mud, grass, tall giraffe house) |
| 4 | Visual quality | 1 | S | Aviary bare wire frame on a bright white pad (check_lake x~135-180 y~100-112; cam1 x~265-300 y~62-72) | Semi-transparent netting, grass or darker pad inside |
| 5 | Visual quality | 1 | S | Butterfly bridge still a thin flat plank, no visible piers or rails (check_lake x~385-500 y~160-195) | Wider darker deck, rails and piers |
| 6 | Visual quality | 1 | S | Palace flat over-bright white, no arches or stone tone (check_west x~285-360 y~165-198) | Warm stone tint, arch insets |
| 7 | Visual quality | 1 | S | Zone/context seam: beige context ground meets green zoo ground in a visible colour step (cam1 x~0-300 y~0-130) | Noise-masked blend band at the boundary or a perimeter tree belt |
| 8 | Visual quality | 2 | M | Ground still flat untextured with no shrubs or ground cover; trees in evenly spaced regimented rows, some trunks on path edges (cam1 x~0-640 y~120-360; check_paths x~395-420 y~240-350) | Ground colour/roughness noise, shrub scatter, Poisson-jittered spacing with a path/moat clearance mask |
| 9 | Visual quality | 2 | M | cam2: plain slab gateway and empty foreground; trees behind now add depth but forecourt and bust still bare (cam2 x~160-440 y~105-215, x~0-640 y~215-360) | Forecourt paving, bollards, signage plinths, cornice detail (keep scale per user feedback) |
| 10 | Web experience | 25 | M | No browser load time, tour, hotspots, panos or LOD yet (metrics.json: load_ms/frame_ms null, viewer mode static); ranked last only because a headless browser is blocked | P4-P5 once a browser is available (see BLOCKERS.md) |
