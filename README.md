# Mysuru Zoo 3D

An independent 3D picture of Sri Chamarajendra Zoological Gardens (Mysuru Zoo), generated entirely by code.
One data-driven Blender generator feeds three things: a three.js zoo you explore in a browser, 360° panoramas,
and a Cycles flythrough with six hero stills. No official logo, branding or ticketing.

**Real or guessed:** the animals, landmarks and Karanji Lake come from public descriptions. Positions, sizes and shapes
are approximate (`data/layout.json` marks each one `verified`, `approximate` or `unverified`). The fields, road, town,
flower beds and most trees are invented. OpenStreetMap could not be reached, so none of its data is used.

## See it

You need this repository and Python 3. Nothing else, and no internet once it is downloaded.

```bash
git clone -b main https://github.com/quantum48055-dotcom/mysuru-zoo-3d
cd mysuru-zoo-3d
python -m http.server 8000 -d web
```

Open http://localhost:8000 in Chrome, Edge, Firefox or Safari. Opening `web/index.html` straight from the folder does
not work, because browsers block 3D files loaded that way.

- **Guided tour** button or Space: a 165-second flight past every enclosure
- **Yellow markers:** animal facts and "Look around in 360°"
- **Light** button or T: afternoon, morning, golden hour
- **Phones** get a lighter scene by themselves; `?quality=phone` or `?quality=full` forces one

## Final renders on Colab L4

`colab/render_l4.ipynb` makes the 6 stills (4K), the 16 panoramas (4096 px) and the flythrough (1080p) with OptiX and saves
them to `MyDrive/blender/mysuru_zoo`.

1. Open the notebook in Colab and choose **Runtime > Change runtime type > L4 GPU**.
2. **Runtime > Run all**. It uses a Blender 5 already on the machine and downloads 5.3.1 only if there is none.
3. A tiny dry run of everything comes first. Then a timing cell prints how long the film will take on your GPU.
4. If Colab disconnects, run all again: finished images are skipped.
5. Copy the 16 files from `panos_4096` over `web/panos/` (same names) to use them in the viewer.

The panoramas in `web/panos/` now are 1600 px CPU previews.

## Rebuild it on Windows (Blender 5.2)

The generator was built and tested with Blender 5.3.1 on Linux. It avoids 5.3-only features, but **5.2 on Windows has not
been tried**. You also need [Node.js](https://nodejs.org) 20 or newer.

```powershell
cd mysuru-zoo-3d
npm install
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
& $blender -b --factory-startup -P build/build_scene.py -- --out out/zoo_raw.glb
& $blender -b --factory-startup -P build/build_scene.py -- --lite --out out/zoo_raw_lite.glb
python scripts/publish_web.py
```

One still, or a quick panorama set, on your own machine:

```powershell
& $blender -b --factory-startup -P render/cinematic.py -- --what stills --only hero_gate --height 1080
& $blender -b --factory-startup -P render/panos.py -- --device OPTIX --width 4096 --samples 256 --force
```

## Change it

Edit `data/*.json`, never `web/data/` (that is a generated copy), then rebuild and publish as above.

| File | Holds |
|---|---|
| `data/layout.json` | zones, landmarks, enclosures, flower beds, card positions, each with its confidence |
| `data/species.json` | animals, their enclosure ground, card texts |
| `data/tour.json` | tour path, film cuts, hero stills, fixed cameras |
| `data/lighting.json` | light presets shared by Blender and the viewer |

| Folder | Holds |
|---|---|
| `build/` | the generator: `build_scene.py` runs one module per step (terrain, surroundings, landmarks, paths, enclosures, plants, gardens, props, animals, bake); each file explains itself at the top |
| `render/` | `cinematic.py` (film and stills), `panos.py`, `preview.py`, `sky.py` (bakes the Blender sky for the viewer) |
| `colab/` | the L4 notebook and `dry_run.py`, which runs all its cells on a CPU at tiny sizes |
| `web/` | the viewer; settings in `config.json` |
| `scripts/` | `publish_web.py` (compress and copy to `web/`), layout and tour checks, `score_curve.py` |
| `eval/` | gates and scores: `run_eval.py`, and `smoke.mjs`, which drives the real viewer code without a browser |
| `state/` | the spec, one log per loop, `loops.csv`, penalties, blockers, previews |

`python3 eval/run_eval.py --loop 50` builds everything twice, checks that both builds are identical, tests the viewer and
renders the preview cameras (Linux, after `./scripts/bootstrap.sh`).

Rules: functions only, no classes; fixed seeds, so the same data always gives the same file; 1 unit = 1 metre, +Z up in
Blender.

## Where it stands

![Score per loop](docs/score_curve.svg)

**Final score: 84 out of 100** for release 1.0 (layout 30/30, pictures 19/30, web 20/25, code 15/15). A strict reviewer who
was told no earlier score gave the picture part. Another blind reading of almost the same scene gave 21, a total of 86, so
read it as "mid-eighties". The 5 missing web points are load time, which was never measured.

| Budget | Limit | Now |
|---|---|---|
| First load | 10 MB | 7.6 MB |
| Everything, with panoramas | 25 MB | 13.3 MB |
| Draw calls | 150 | 131 |
| Triangles, computer / phone | 1.5 M / 400 k | 1.497 M / 392 k |

The triangle budget is full: anything new has to replace something. The scene of loop 49 (commit `b3d888b`) is the release scene.

What is weak or untested:

- **The viewer has never been seen on a real screen.** No browser could be installed on the build machine. Its real code
  runs in an automated test (page, controls, tour, cards, panoramas, shaders compiled), but not its look, speed or load time.
- **The GPU path** of the notebook has only been run on a CPU.
- Animals are stylised and stand still. The town and palace are backdrops meant to be seen from the zoo.

## Credits

No OpenStreetMap data is in this version; any version that uses it must carry: map data © OpenStreetMap contributors
(ODbL). three.js is MIT licensed (`web/vendor/three/LICENSE`). Outside assets are listed in `ASSETS.md`; photos and maps
were used for reference only and are not in this repository.
