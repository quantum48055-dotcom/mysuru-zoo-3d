# Loop 09 · P1 Layout

## Carried in
Last kept: loop 8, score 55 (0d9875a). Gates passed last loop, no reverts, so this loop takes the
phase item named in the loop 8 hint and penalty ranks 3 and 9: the islands read as flat tan stains
(1 visual + 1 layout) and the bank edge is a 5 m stair-step of grass and mud faces with a sharp cusp at
the tower cove (1 visual). Top penalty (no vegetation, −6) is P2 work and starts next loop; this loop
lays its first brick (a deterministic low-poly tree kit in flora.py) only on the islands. User
feedback from loop 3 still holds: keep scale and gateway.

## Objective
Make the two Karanji islands read as wooded mounds and the lake bank as a smooth band:
taller grass-topped island mounds (crest ≈ 0.12 × radius, sand beach ring at the waterline, lush
meadow material), seeded clumps of low-poly trees on each island (new `flora.tree` kit, one merged
object per island), a single vertex-coloured terrain material on lake zones that blends grass to mud
by depth instead of per-face material steps, and a soft-min shoreline notch that rounds the tower
cove corner.

## Acceptance checks
1. Islands: crest ≥ 2.5 m above the water on both; faces above +0.15 m use the meadow material, the
   rest a beach/mud material; the footbridge still lands on the butterfly island mound with its deck
   bottom never below the mound surface beyond its last 1 m (build check, exact surface incl. harmonics).
2. Island trees: ≥ 12 on the butterfly island and ≥ 8 on the bird island, each trunk base within
   0.05 m of the mound surface at its point, all at ≤ 0.75 of the island radius, ≥ 6 m apart, none
   within 3 m of the footbridge deck edge; two builds byte-identical.
3. Bank: every zone ground that touches the lake exports one material with a COLOR_0 attribute
   (no per-face bank material left on zone grounds); colour is a continuous function of height
   (grass at z ≥ 0, mud at z ≤ −0.3); a preview shows no stair-step at the shore.
4. Shoreline: soft-min notch; every footprint dry point still dry (existing check), lake area within
   3 % of the layout ellipse, and the largest turn between adjacent shore samples is lower than loop 8's.
5. G1–G3 pass, score ≥ 50 (last kept 55 − 5); ≤ 100 draw calls.

Student scope: ≤ 25 min. build/landmarks.py (island profile + surface fn), build/flora.py (tree kit,
island clumps), build/terrain.py (vertex colour, soft-min), build/materials.py (terrain, meadow, sand,
bark, foliage), build/paths.py (bridge uses exact island surface).
