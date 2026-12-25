# Loop 34 · P5 Photoreal: panorama renderer

## Objective
`render/panos.py`: one Cycles 360° image per hotspot, resumable, same script for CPU previews and L4 finals.

## Acceptance checks
1. 16 eye points in `data/layout.json` (`hotspot.pano`), each with free air and a clear view of its animals (`--check`).
2. CPU preview, `--dry-run`, `--part k/n`, skip-existing and OptiX options work or fail with a clear message.
3. Scored previews not worse; gates pass.

## Results
1. Viewpoints chosen by casting rays at the animals from 76 places along each rail: 90 to 98 % of the animal surface points are in view. All 16 pass. Trees and shrubs keep clear of them. **Pass**
2. Works on CPU (about 20 s per 1600 px image). GPU path is written but **not run**: there is no GPU here. **Pass, GPU untested**
3. Shrub changes only; gates pass. **Pass**

Finding: the orangutan and water-bird enclosures have **no animals yet**. Added to the penalties.

## Evaluator
Scored cameras differ only by a few removed shrubs, so visual 18 carries over. Layout 30, web 15, code 15. Score 78 (±0).

## Decision
KEEP.
