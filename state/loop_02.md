# Loop 02 · P0 Foundation

## Objective
Research the zoo and write `ref/brief.md` plus a real `data/layout.json`: zones, landmarks and
enclosures with ids and approximate positions in metres from the zoo centre (+X east, +Y north),
each marked as verified or approximate, with sources.

## Acceptance checks
1. `ref/brief.md` exists, lists every source used with what it confirmed, and marks each anchor
   fact from the spec as verified, corrected or unverified.
2. `data/layout.json` has ≥ 6 zones, ≥ 6 landmarks (entrance gateway, founder's bust, Karanji
   Lake, aviary, Chamundi backdrop, main path loop) and ≥ 10 enclosures covering the spec's
   signature species, each with `id`, `zone`, `pos`, `size` or `radius`, `confidence`.
3. Every enclosure and landmark lies inside `extent_m`, enclosures do not overlap each other, and
   every `species` id in layout.json exists in `data/species.json` (checked by a script).
4. Clean build still passes G1–G3 and two builds stay byte-identical.

Student scope: ≤ 25 min. No geometry for landmarks yet (that is Loop 3+).

## Results
1. `ref/brief.md` with 8 sources and every spec anchor marked verified, corrected or unverified. **Pass**
   (corrections: zoo proper ~80 acres, 157 incl. lake; palace ~1.45 km WNW, not ~2 km NW; lake is east
   of the zoo, hills ~3 km south; African elephant unverified; white tigress died Aug 2024.)
2. `data/layout.json`: 6 zones, 14 landmarks (incl. gate, bust, lake, aviary, Chamundi backdrop, main
   path loop), 12 moated enclosures covering all 12 signature species plus orangutan. **Pass**
3. `scripts/check_layout.py`: 0 problems (extent, zone containment, no overlaps, path crosses no
   enclosure, species ids exist). **Pass**
4. Clean build G1–G3 pass, two builds byte-identical. **Pass**

## Evaluator
Score 15 / 100 (Δ 0): G1, G2 (static), G3 pass · layout 0 · visual 0 · web 0 · code health 15.
No separate Evaluator agent: the GLB still holds only six flat zone tiles, so both judged categories
are 0 by the automatic check (no layout id is built) and "unsure → score lower". Judging starts at Loop 3.

## Blockers
OSM Overpass and direct cza.nic.in downloads refused; zoo map/master-plan PDFs failed. Positions inside
the zoo are approximate and marked so (`state/BLOCKERS.md`).

## Decision
KEEP: gates pass, 15 ≥ last kept 15 − 5, acceptance passes.

## Next
Loop 3 walking skeleton: build ground + Karanji Lake + entrance gate block + bust plinth from
layout.json (objects named by layout id) → GLB → viewer → scored.
