# Loop 33 · Look-dev: surroundings

## Objective
Replace the empty tan plane around the zoo.

## Acceptance checks
1. Fields, scrub, a road, the edge of the city and far trees out to about 2 km; low ridges and haze to the horizon.
2. The palace no longer stands alone; Chamundi Hills meet the plain without a hard line.
3. ≤ 1.5 M triangles, phone ≤ 400 k; gates pass; deterministic.

## Results
1. New `build/surroundings.py`: field plots on a 26 m grid, 330 houses, 1,150 far trees, a road with avenue trees, ridges 5 to 14 km out. All invented, only the palace and hills keep mapped positions. **Pass**
2. Hill gets scrub, rock and a foot that fades into the plain, and its rim now sits below the ground. **Pass**
3. 1.377 M triangles, phone 395 k (first try 458 k; coarser grid and fewer far trees on phones). 109 draw calls, 4.31 MB. **Pass**

## Evaluator
Separate Evaluator: visual 18 (+1). Its three "new artifact" notes (hill line, blue horizon band, abrupt edge) were fixed after its review: rim lowered, haze warmed, border tone matched. The score was not raised for that.
Layout 30, web 15, code 15. Score 78 (+1).

## Decision
KEEP.
