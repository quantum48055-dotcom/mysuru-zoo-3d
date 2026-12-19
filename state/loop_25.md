# Loop 25 · P3 Look-dev (midpoint check-in)

## Carried in
Last kept: loop 24, score 73 (01e7bc8), the best so far. Gates passed, no reverts in the last 3 loops.
Top penalty (rank 1, 1 point, S): the cam2 forecourt reads as a flat concrete lot: cool neutral grey paving with no
joints, a "dark red" inlay that renders pale tan-pink, an empty left foreground (x~0-150 y~300-360).
Budget: initial load 9.823 of 9.9 MB (about 0.08 MB headroom), 120 of 120 draw calls. User feedback from loop 3 still
holds: keep the scale and the gateway look, so the gate object is not touched.

## Objective
Turn the forecourt into warm jointed stone paving with no new draw calls and under 0.05 MB: warmer sandstone paving
preset, the earth preset darkened to a Mysuru red laterite (inlay bands, planter soil, amphitheatre stage), and light
stone slab joints on a 1.5 m grid as flat quads (no sides) inside `plaza_entrance` over the approach and the forecourt's
west part, running under the raised bands so nothing is cut.

## Acceptance checks
1. cam2 paving reads warm (R−B of the paving between bands up vs loop 24) and shows a slab grid in perspective,
   including the left foreground (x~0-150 y~300-360 luminance std up vs loop 24).
2. Inlay bands read darker and redder than the paving (R−G and darkness up vs loop 24 at x~300 y~312).
3. Gate object unchanged; draw calls ≤ 120; initial load ≤ 9.9 MB.
4. Two builds byte-identical; G1–G3 pass; score ≥ 68.

Student scope: ≤ 25 min, build/paths.py and build/materials.py.

## Results
1. cam2 paving is warm stone with a slab grid in perspective: 163/162/162 to 166/160/150 at x300 y340 (R−B 1 to 16);
   left foreground x~0-150 y~300-360 luminance std 15.2 to 22.0. **Pass**
2. Inlay now terracotta: 155/140/129 to 145/116/108 at x300 y312 (darker, R−G 15 to 29). **Pass**
3. Gate untouched; 120 draw calls; initial load 9.832 MB (+0.009, about 0.07 MB left), GLB 7.47 MB. **Pass**
4. Two builds byte-identical; G1, G2 (static), G3 pass; score 74. **Pass**
Other views: the shared paving preset also warmed every path (cam1 network, cam3 main path, check_paths: blue −13 levels,
luminance unchanged). cam3 and all check views otherwise 0 px changed.

## Evaluator
Separate Evaluator agent: layout 30 (±0), visual 29 (+1). Old rank 1 (flat concrete forecourt) retired; leftovers (flat
slab interiors, long joints lighter than cross joints, no edge strip in the left foreground) kept as a 0-point watch.
No z-fighting on the joint quads. New rank 1: flat untextured lawn and context ground.
Score 74 / 100 (Δ +1): gates pass · layout 30 · visual 29 · web 0 · code health 15.

## Decision
KEEP: gates pass, 74 > last kept 73, acceptance passes. New best (74).

## Midpoint re-plan (loops 26-50, total stays 50)
Web experience is 0 of 25 and is the largest gap. eval/run_eval.py gives 5 points each for a tour spline, enclosure
hotspots, panos and an LOD in config, which a static check can see, so 20 points are reachable without a headless
browser (load time, 5 points, still needs one). Each feature must really work in the viewer, not only exist as data.
Look-dev keeps its leftover ranks but moves behind the web features.
- 26 guided tour: spline in data/tour.json, viewer follows it (play/pause)
- 27 hotspot card per enclosure (data in layout.json, cards in the viewer)
- 28 byte savings: re-check gltf-transform (quantise, dedup, prune), merge small prop objects; target ≥ 0.5 MB and ≥ 10 draw calls back
- 29 mobile LOD (≤ 400 k tris) chosen by the viewer
- 30 time-of-day toggle (morning + golden hour) and AgX tone match between Blender and three.js
- 31-33 look-dev: lawn/context ground variation (rank 1), lake-shore tree rows, edge shrubs, golden-hour light in Blender
- 34-36 CPU equirect pano per hotspot (small), click-to-swap in the viewer, config.json pano URLs
- 37-38 loader, OSM credit, instancing for repeated props
- 39-43 flythrough along the tour spline, 6 hero stills, colab/render_l4.ipynb finished + tiny-res dry run
- 44 NEEDS-YOU: L4 render; 45-49 penalty hill-climb; 50 release
