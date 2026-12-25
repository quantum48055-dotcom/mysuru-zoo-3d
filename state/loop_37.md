# Loop 37 · P4 Web polish: loading screen and About panel

## Objective
A loading screen with real progress, a clear message when loading fails, and an About panel with credits.

## Acceptance checks
1. The bar follows downloaded bytes, also when the server sends no size. **Pass** (size written to config.json at publish)
2. A failed load says what to do and offers "Try again"; missing WebGL has its own message. **Pass**
3. About panel: what is approximate or invented, controls, OpenStreetMap wording, three.js licence. **Pass**
4. First load ≤ 9.9 MB, no console errors. **Pass**

No OpenStreetMap data is in this build (Overpass was never reachable), so the panel says so instead of claiming it; the required credit text stands beside it for any later version.

## Evaluator
Scene unchanged. Layout 30, visual 19, web 20, code 15. Score 84 (same: the web rows were already full apart from load time, which needs a browser).

## Decision
KEEP on equal score: needed for release, scene untouched, all checks pass.
