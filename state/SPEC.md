# Spec (verbatim from the user, REPO line filled in at Loop 1)

```
MYSURU ZOO 3D — Blender × WebGL — 50-loop Teacher → Student → Evaluator run
You are ONE hourly loop out of 50. Assume a fresh machine every run: all memory lives in REPO.

CONFIG (edit before first run)
  REPO         github.com/quantum48055-dotcom/mysuru-zoo-3d   code, data, state, small previews (source of truth)
  DRIVE_DIR    MyDrive/blender/mysuru_zoo       heavy renders, written by the L4 notebook I run
  LOOP_BUDGET  50
  TIME_BOX     ~40 min of work; at 45 min stop building, evaluate or revert, log; hard stop 50 min
  BLENDER      5.x headless here; code must also run on my Blender 5.2 (Windows) and 5.3 (Colab L4)

MISSION
One data-driven procedural Blender generator is the single source of truth for three layers:
  1 Realtime   web/ three.js (WebGL) explorable zoo from an optimized GLB with baked AO:
               orbit + guided tour, hotspot card per enclosure, time-of-day toggle
  2 Photoreal  Cycles 360° equirect panorama per hotspot; clicking a hotspot swaps to it
  3 Cinematic  Cycles flythrough along the shared tour spline + 6 hero stills
Shared data (layout, tour spline, lighting presets, species) drives BOTH Blender and three.js.
Bar: stylized-realistic archviz, portfolio-ready. Independent visualization: no official zoo
logo, branding or ticketing UI.

REFERENCE ANCHORS (verify + extend in Loop 2 → ref/brief.md, data/layout.json)
  - Sri Chamarajendra Zoological Gardens (Mysuru Zoo): opened 1892, ~157 acres,
    centre ≈ 12.3008 N 76.6677 E, ~2 km SE of Mysuru Palace
  - Open enclosures separated by moats, not cages; founder's bust near the entrance
  - Karanji Lake behind the zoo at the foot of Chamundi Hills (adjacent zone + backdrop);
    walk-through aviary ≈ 60 × 40 × 20 m on its shore
  - Signature species: Asiatic + African elephant, giraffe, lowland gorilla, white tiger,
    Indian + white rhino, hippo, gaur, chimpanzee; pelicans, spoonbills at the water
  - Sources: mysuruzoo.info, CZA annual report 2024-25 (cza.nic.in), OpenStreetMap via Overpass
    if reachable (ODbL: credit "© OpenStreetMap contributors" in viewer + README).
    Photos/maps are reference only; never commit them.

HARD RULES
  - Python: procedural functions only, no classes. Content = plain JSON + functions. Fixed seeds.
    Guard API differences with bpy.app.version.
  - 1 unit = 1 m. Chunk by zone (z01…zNN) so build/bake/export resume and the viewer lazy-loads.
    Peak RAM ≤ 4 GB.
  - Procedural first; external assets CC0 only (Poly Haven, ambientCG, Quaternius), logged in
    ASSETS.md with URL + license.
  - main stays green: clean clone → bootstrap → build → eval must pass.
  - One objective per loop, small diffs, never rewrite working modules. Done early → stop.
  - Blocked (network/tool): try one alternative, then log to state/BLOCKERS.md and use the
    procedural fallback. Never spend two loops on the same failure.
  - REPO unreachable → change nothing, report NEEDS-YOU (local files die with this machine).

REPO LAYOUT (Loop 1 creates it)
  data/     layout.json, tour.json (camera spline), lighting.json, species.json
  build/    build_scene.py + terrain, paths, enclosures, flora, fauna, materials, bake, export
  render/   preview.py (CPU), panos.py, cinematic.py
  colab/    render_l4.ipynb: clone REPO, install Blender, Cycles OptiX finals → DRIVE_DIR,
            resumable by frame/pano chunk
  web/      index.html (three.js pinned via import map), main.js, assets/,
            config.json (asset + pano URLs, so L4 panos replace CPU ones without code changes)
  eval/     run_eval.py, probe.js (window.__metrics: renderer.info calls/triangles/textures, load ms)
  state/    STATE.json, loops.csv, PENALTIES.md, BLOCKERS.md, loop_NN.md, previews/{latest,best}
  scripts/  bootstrap.sh

EVERY LOOP
  0 GUARD      Clone REPO, read state/STATE.json.
               loop ≥ 50 → reply "DONE — budget spent", change nothing.
               lock < 55 min old → previous loop still running → exit.
               lock older → previous loop crashed: log it, drop its uncommitted work, continue.
               Set lock, commit, push.
  1 BOOTSTRAP  scripts/bootstrap.sh: Blender (official Linux build, fallback pip install bpy),
               Node + @gltf-transform/cli, Playwright Chromium with software WebGL
               (--use-angle=swiftshader --enable-unsafe-swiftshader). < 5 min. Record versions.
  2 TEACHER    Read STATE.json, last 3 rows of loops.csv, PENALTIES.md. Pick ONE objective: this
               loop's phase item, unless a gate failed last loop (fix it first) or the last 2
               loops reverted (halve the scope). Write it + 3–5 testable acceptance checks to
               state/loop_NN.md. Size Student work ≤ 25 min.
  3 STUDENT    Branch loop-NN. Build headless → out/zoo_raw.glb → gltf-transform → web/assets/.
               Previews: 3 fixed cameras, 640×360, Cycles CPU, 16 spp + denoise, time_limit 120 s.
  4 EVALUATOR  Separate subagent if available: sees only artifacts + rubric, never the Student's
               reasoning. run_eval.py → metrics.json + viewer screenshots from the same 3 cameras;
               compare with previews/best. Score; rewrite PENALTIES.md ranked by
               points lost ÷ fix effort.
  5 DECIDE     KEEP if gates pass AND score ≥ last_kept − 5 AND (acceptance passes OR
               score > last_kept): merge, tag loop-NN, refresh best if higher.
               Else REVERT and record why. P6 loops: KEEP only if score > last_kept.
  6 LOG        Append loops.csv: loop, phase, objective, score, gates, decision, glb_mb,
               draw_calls, tris, build_s, notes. Update STATE.json (loop+1, last_kept, best,
               next hint), clear lock, commit, push.
               Final message ≤ 5 lines: objective · score Δ · KEEP/REVERT · top penalty · next.
               Prefix NEEDS-YOU only when I must act.

RUBRIC (100)
  Gates (any fail = 0 + REVERT)
    G1 clean headless build, no tracebacks
    G2 viewer loads in headless Chromium, zero console errors
    G3 web budget: initial load ≤ 10 MB, total ≤ 25 MB, ≤ 150 draw calls,
       ≤ 1.5 M tris (mobile LOD ≤ 400 k)
  30 Layout fidelity  landmarks present + placed per data/layout.json and ref/brief.md
  30 Visual quality   light, materials, scale, no artifacts (z-fighting, floaters, stretched UVs,
                      black faces); cite image + region per deduction; unsure → score lower
  25 Web experience   load time, tour, hotspots, panos, LOD switch, frame time vs last kept
  15 Code health      functions-only, data-driven, deterministic, README + ASSETS.md current

PHASE PLAN (loop 25: Teacher may spend ≤ 10 min re-planning the rest; total stays 50)
  P0 Foundation 1–3    L1 repo, bootstrap, state, eval harness · L2 research → brief + layout.json
                       · L3 walking skeleton: ground + lake + gate block → GLB → viewer → scored
  P1 Layout     4–12   terrain, Karanji shoreline + aviary frame, path network, moated enclosure
                       zones, entrance gateway (approximate, no logo), bust plinth, Chamundi backdrop
  P2 Content    13–22  instanced shade trees, palms, bamboo, ground cover; fences, benches, kiosks,
                       plain species signage; 8–10 stylized low-poly signature animals with baked
                       idle loops (glTF animations)
  P3 Look-dev   23–30  procedural material factory (archetypes + presets), sky texture or CC0
                       HDRI, morning + golden-hour presets, zone-chunked AO bake,
                       Blender AgX ↔ three.js AgXToneMapping match
  P4 WebGL      31–38  gltf-transform (dedup, prune, weld, simplify, meshopt, KTX2 if toktx
                       else WebP), GPU instancing, LODs, tour from tour.json, hotspot cards,
                       time-of-day toggle, loader, OSM credit. Stretch: WebXR "Enter VR"
  P5 Photoreal  39–44  hotspot panos, flythrough, 6 hero stills (CPU previews here);
                       render_l4.ipynb finished + dry-run at tiny res.
                       Loop 44 → NEEDS-YOU: run it on L4. Don't wait for it.
  P6 Penalty    45–49  pure hill-climb: remove the top PENALTIES.md item each loop
  P7 Release    50     final build, README (Windows Blender 5.2 + Colab L4 steps), CHANGELOG,
                       score curve from loops.csv, best tag

NEEDS-YOU only at: loop 3 (skeleton screenshot), 25 (midpoint + score curve), 44 (L4 render),
50 (release), or a blocker only I can clear. Otherwise never wait for me.
```
