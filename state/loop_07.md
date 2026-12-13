# Loop 07 · P1 Layout

## Carried in
Last kept: loop 6, score 51 (c2afaf9). Gates passed last loop, no reverts, so this loop takes the
phase item named in the loop 6 hint plus two cheap penalties: the lake is a perfect ellipse with disc
islands and no banks (rank 5), and a thin blue line shows where the context ground ends (rank 2).
While checking, the watch tower (`lm_watch_tower`, "east shore" per ref/brief.md) turned out to stand
inside the ellipse, in the water. User feedback from loop 3 still holds: keep scale and gateway.

## Objective
Replace the elliptical Karanji Lake with a seeded irregular shoreline (low harmonics of the layout
seed around the layout ellipse, pulled back locally so the aviary and the watch tower stand on dry
shore), sloped banks with an earth beach band, a water surface that follows the shoreline with its
rim hidden under the bank, and mounded islands (irregular domes with a beach band) instead of
frustums. Grow the context ground far past the horizon and raise the preview camera clip distance so
its edge never shows.

## Acceptance checks
1. Shoreline is not an ellipse: its radius (relative to the layout ellipse) varies by ≥ 8 % around the
   lake, and the lake area stays within 10 % of the layout ellipse (≈ 31 ha, S2/S3).
2. Aviary footprint and watch tower footprint lie ≥ 5 m outside the shoreline (dry ground at z 0).
3. Islands are domes: ≥ 4 height rings, top 1.0–1.6 m above the water, irregular outline, earth band at
   the waterline; water rim and island bases are never coplanar with another face.
4. Context ground reaches ≥ 20 km from the zoo centre and preview clip_end exceeds it; check_west shows
   no background line below the horizon.
5. G1–G3 pass, two builds byte-identical, score ≥ 46 (last kept 51 − 5); ≤ 100 draw calls.

Student scope: ≤ 25 min. All changes in build/terrain.py, build/landmarks.py (island), materials and
render/preview.py clip; no layout.json position changes.
