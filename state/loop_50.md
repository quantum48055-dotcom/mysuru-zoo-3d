# Loop 50 · P7 Release

## Objective
Final build and checks, README with Windows and Colab steps, changelog, score curve.

## Acceptance checks
1. Two builds of the final scene are identical and equal to the loop 49 scene. **Pass**
2. Gates G1, G2, G3. **Pass:** 131 draw calls, 1.497 M triangles, first load 7.57 MB, total 13.25 MB, phone 392.0 k, no console errors in the code test
3. README opens the viewer in three commands from a plain local server; every file the page asks for was fetched from such a server. **Pass** (44 files, no missing one)
4. README has Colab L4 and Windows steps, and says that Windows Blender 5.2 has not been tried. **Pass**
5. CHANGELOG and `docs/score_curve.svg` from `loops.csv`. **Pass**
6. Notebook comment on the film length corrected to 62 s. **Pass**

## Evaluator
A fresh, blind Evaluator saw only the final pictures: visual **19/30**, total **84**. It took off 3 for clumpy trees, 3 for bare or blurry ground, 2 for simple animals, 2 for repeated pens and 1 for water and empty foregrounds. The scene is the one that got 21 in loop 49, so the two points are spread between readers, not a change in the scene. The lower number is the one logged.

## Decision
KEEP as release 1.0. A release loop adds no picture change, so nothing is reverted; the best-scored commit stays loop 49 (`b3d888b`), which is the same scene.

## Never tested
- The viewer on a real screen, its load time and its frame rate (no browser could be installed)
- The notebook on a GPU, with a real Blender program and a real Drive (a tiny CPU run of all its cells passed)
- Windows with Blender 5.2
