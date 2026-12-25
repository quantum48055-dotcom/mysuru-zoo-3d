# Mysuru Zoo 3D

An independent, procedural 3D visualization of Sri Chamarajendra Zoological Gardens (Mysuru Zoo).
One data-driven Blender generator feeds three layers: a three.js (WebGL) explorable zoo, Cycles
360° panoramas per hotspot, and a Cycles flythrough. No official logo, branding or ticketing UI.

Built over 50 hourly Teacher → Student → Evaluator loops. The spec is `state/SPEC.md`; progress is
in `state/loops.csv`, `state/STATE.json` and `state/loop_NN.md`.

## Layout

| Path | What it holds |
|---|---|
| `data/` | `layout.json`, `tour.json`, `lighting.json`, `species.json`: the single source of truth for Blender and three.js |
| `build/` | (`surroundings.py`: fields, road, city edge, far trees and ridges outside the zoo, invented rather than mapped; `textures.py` draws the tiling turf and soil detail maps; `verges.py` adds worn path edges and grass tufts; `bake.py` folds flat materials into one vertex-coloured material per object, so most objects are one draw call.) `build_scene.py` plus one module per step (materials, terrain, landmarks, paths, enclosures, flora, props, fauna, bake, export); `meshkit.py` holds shared box/frustum mesh helpers; `paths.py` sweeps the main loop and entrance plaza (from loop 24 a forecourt 24 m west of the gate and a 92 m approach walk as wide as the gateway, with dark inlay bands, stone edge strips, stone bollards and two blank sign plinths, all in the one `plaza_entrance` object), a viewing apron and spur for every enclosure, the Karanji lakeside walk (kept on dry ground) and the timber footbridge to the butterfly island (4.2 m dark timber deck, timber rails and posts, stone pier pairs under cap beams every 12 m over water), and fails the build if any of them crosses a footprint; `backdrops.py` builds the seeded Chamundi Hills massif and the Mysore Palace silhouette (warm sandstone walls, pale plaster cornices and parapet, dark arched arcades; chunk `bg`); `terrain.py` gives Karanji Lake a seeded irregular shoreline, a glossy water surface in concentric rings with a per-vertex colour from a lighter shallow rim to a deep centre (`water_vc`), (kept clear of every footprint, soft-min rounded joins), sloped banks with a per-vertex grass-to-mud colour blend and a wet-mud band set by distance to the shoreline in metres (one vertex-coloured terrain material, COLOR_0); from loop 23 every zone ground uses that material, with a faint seeded lawn mottle and a noise-varied 70 m band that blends to the context colour at the outer zone edge (no seam), flat zones on a 10 m grid, lake zones on 5 m; and a 25 km context ground in warm dry-grass tone; `landmarks.py` raises the lake islands as grass-topped domes with a sand beach ring and wraps the aviary frame in a semi-transparent net shell (`mat_netting`) on a ring footing; `flora.py` decides where plants stand (rows along the loop and lakeside walk, rings around every enclosure, a perimeter belt, groves on the lawns, coconut palms, bamboo, shrubs), with build checks that keep trunks off footprints, paths, water, the gateway and camera sight lines; `treekit.py` builds what they look like: seeded prototypes (round, wide, column, palm, bamboo, shrub, flowering shrub) with a lumpy core and leaf cards from a leaf atlas drawn in `textures.py`; every plant is an instance of one, exported as GPU instances; `build_scene.py --lite` builds the coarse phone version; `props.py` adds street furniture in one vertex-coloured object per zone (`props_zNN`): benches on the verge of the main loop and lakeside walk, small kiosks beside the main loop, one plain sign board per enclosure (no text or logo) and a low timber railing along each enclosure's viewing stretch, with a build check that keeps them clear of paths, footprints, trunks, water, the gateway and camera sight lines; `enclosures.py` builds each moated enclosure (kerb, moat, stone retaining walls, night house, pools) and, from the per-species `habitat` blocks in `data/species.json` (loop 17), a vertex-coloured floor per pad (`floor_<id>`, one draw call): mud, dry, grass or sand tone with seeded mottling, dipped mud wallows, a worn patch at the house door, boulders, fallen logs, timber climbing frames for the primates, a raised hay feeder and a tall house for the giraffes; `enclosures.features()` is the one source for where each feature sits, and fauna keeps clear of it; `fauna.py` builds stylized low-poly signature animals (elephants, giraffes, rhinos, hippos, gaur, white tigers, gorillas, chimpanzees, orangutans, pelicans and spoonbills; static poses), each fused into one smooth skin with painted markings, in one vertex-coloured object per zone (`fauna_zNN`), seeded on each enclosure pad, with a build check for pad edge, night house, pond, spacing and real-world height |
| `render/` | `preview.py` (Cycles CPU previews of the 3 scored cameras plus unscored `check_cameras`; lit from `data/lighting.json`: sun lamp plus a sky texture with its sun disc off and the preset's aerosol/ozone density; the viewer reads the same preset, including hemisphere colours, background and exposure), `panos.py` (one Cycles 360° image per `hotspot.pano` in `data/layout.json`, resumable, CPU preview or OptiX), `cinematic.py` (flythrough frames along the tour spline, 6 hero stills from `tour.json` `hero_stills`, and video encoding with ffmpeg; resumable) |
| `colab/` | `render_l4.ipynb`: Cycles OptiX finals on a Colab L4 into `MyDrive/blender/mysuru_zoo`; `dry_run.py` runs every cell here on the CPU at tiny sizes |
| `web/` | viewer (`index.html`, `main.js`, `config.json`; `tour.js`: guided tour along `data/tour.json` `spline`, same sampler as `render/tour_path.py`, checked by `scripts/check_tour.py`; `hotspots.js` + `style.css`: enclosure markers and info cards from `data/species.json` `card` and `data/layout.json` `hotspot`; `quality.js`: full or phone scene from `config.json` `lod`, `?quality=full|phone`, adaptive resolution; `pano.js`: 360° views from `web/panos/`, listed in `config.json` `panos`; `daylight.js`: time of day with the baked Blender sky from `render/sky.py` and a one-off shadow map; `agx.js`: AgX curve matched to Blender, measured by `eval/agx_match.py`), `assets/` (optimized GLB), `data/` (generated copy of `data/`), vendored three.js r187 |
| `eval/` | `run_eval.py` (gates + scores), `capture.mjs` (headless Chromium), `smoke.mjs` + `stub_gl.mjs` + `smoke_checks.mjs` (viewer behaviour test in Node without a browser: jsdom page, stub WebGL2; draw calls and features, no pixels), `probe.js` (`window.__metrics`) |
| `state/` | loop state, scores, penalties, blockers, previews |
| `scripts/` | `bootstrap.sh`, `publish_web.py` (runs `optimize.mjs`: quantise + meshopt), `vendor_three.mjs` (minified three.js into `web/vendor`), `check_layout.py`, `check_tour.py`, `state.py` |

## Run it

```bash
./scripts/bootstrap.sh                 # Blender (official build, else pip bpy), npm tools, Playwright Chromium
python3 eval/run_eval.py --loop 0      # build -> web/assets/zoo.glb -> previews -> gates -> score
python3 -m http.server -d web 8000     # then open http://localhost:8000
```

Build only: `.venv/bin/python build/build_scene.py --out out/zoo_raw.glb`, or with a Blender
install (5.2 on Windows, 5.3 on Colab): `blender -b --factory-startup -P build/build_scene.py -- --out out/zoo_raw.glb`.

Edit `data/*.json`, never `web/data/` (it is regenerated by `scripts/publish_web.py`).
After editing `data/layout.json`, run `python3 scripts/check_layout.py` (extent, overlaps, path, species ids).
Research notes and sources: `ref/brief.md`.

## Rules the code follows

Python is functions only, no classes. Content is plain JSON. Seeds are fixed (`layout.json` `seed`).
1 unit = 1 metre, Blender +Z up (three.js +Y up). Scenes are chunked by zone (`z01`…`zNN`).
External assets are CC0 only and listed in `ASSETS.md`.

## Credits

No OpenStreetMap data is in this version (the map could not be reached); any version that uses it must carry: map data © OpenStreetMap contributors (ODbL). three.js is MIT licensed
(`web/vendor/three/LICENSE`). Photos and maps were used for reference only and are not in this repo.
