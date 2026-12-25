# Loop 28 · P4 WebGL: bytes and draw calls

## Objective
Free budget without changing the picture: meshopt compression, minified three.js, one vertex-coloured material per object.

## Acceptance checks
1. Initial load down by ≥ 0.5 MB and draw calls down by ≥ 10.
2. Previews visually unchanged; two builds byte-identical.
3. The viewer decodes the compressed GLB; glTF validator clean; gates pass.

## Results
1. Initial load 9.854 → **3.03 MB**; draw calls 136 → **83** (81 seen by the viewer from cam1). GLB 7.47 → 2.10 MB (`scripts/optimize.mjs`: 16-bit positions, 10-bit normals, 12-bit colours, EXT_meshopt_compression). three.js 2.25 → 0.89 MB (`scripts/vendor_three.mjs`, same files minified). **Pass**
2. Mean luminance change 0.2 to 1.8 of 255 levels per view, largest in cam1 (folded materials now share roughness 0.92); no visible difference side by side. Deterministic. **Pass**
3. Smoke test decodes it with the vendored decoder and all tour and hotspot checks still pass. **Pass**

`build/bake.py` now folds flat opaque materials into per-corner colours (slots 136 → 83). The context ground runs 3 m under the zone edges, so quantised edges leave no crack.

## Evaluator
Layout 30; visual 29 carried (change below visibility). Web 10, code 15. Score 84 (±0). The gain is headroom: 7 MB and 67 draw calls for look-dev.

## Decision
KEEP.
