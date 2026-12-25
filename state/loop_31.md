# Loop 31 · Look-dev: lawn and ground

## Objective
Retire the top penalty: one flat green lawn. Add surface detail at every scale without external images.

## Acceptance checks
1. Tiling detail textures drawn in code (`build/textures.py`: turf and soil, colour + normal map) on grounds and pen floors, no visible tile grid.
2. Lawn colour varies between lush and straw at 90, 28 and 11 m; worn earth verges along every kerb; grass tufts.
3. Deterministic; first load ≤ 9.9 MB; draw calls ≤ 120; gates pass.

## Results
1. Done; UVs drift slowly so the 4 m tile does not show. Textures ship as WebP. **Pass**
2. Done in `build/terrain.py` and the new `build/verges.py` (about 10,500 tufts). **Pass**
3. Byte-identical builds; 6.77 MB; 95 draw calls; 335 k triangles. Phone scene drops the tufts: 2.26 MB, 144 k. **Pass**

Fixed on the way: black patches where verge strips overlapped on bends. New `close_cameras` in `data/tour.json`: three eye-level views, unscored, ignored by planting.

## Evaluator
Separate Evaluator: visual 15 (+1). The lawn helps cam1 most. New complaint: tufts read as dark specks in cam3.
Layout 30, visual 15, web 15, code 15. Score 75 (+1).

## Decision
KEEP.
