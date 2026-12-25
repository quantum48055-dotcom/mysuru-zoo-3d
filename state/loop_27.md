# Loop 27 · P4 WebGL: hotspot cards

## Objective
One marker per enclosure (plus gate, bird island, aviary, butterfly island). A click flies the camera to the tour stop's view and opens a card.

## Acceptance checks
1. All 12 enclosures and 4 landmarks have a marker and a card with real text (scientific name, IUCN category, two facts).
2. Each click ends within 1 m of the stop view; the card closes with × and Escape.
3. Scene unchanged; initial load ≤ 9.9 MB; gates pass.

## Results
1. 16 of 16. Text lives in `data/species.json` (`card`) and `data/layout.json` (`hotspot`), not in code. **Pass**
2. 16 of 16 flights land; close works (smoke test). **Pass**
3. 0 px changed; 9.854 MB; 136 draw calls. **Pass**

Markers are HTML buttons (keyboard reachable, no draw calls). Data files are now one item per line.
Not seen in a browser yet: exact look of the cards and markers.

## Evaluator
Layout 30 and visual 29 carry (0 px diff). Web 10 (tour, hotspots), code 15. Score 84 (+5).

## Decision
KEEP.
