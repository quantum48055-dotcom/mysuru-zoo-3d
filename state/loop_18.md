# Loop 18 · P2 Content

## Carried in
Last kept: loop 17, score 66 (001afb3). Gates passed, no reverts in the last 3 loops. Top penalty (1 point,
effort S): crude habitat features (blurry wallows, flat pool discs, feeder reads as a lamp post). Phase item
for P2 still open: 8–10 stylized signature animals; 3 species are in (Asiatic and African elephants, giraffe).
Loop 17 planned this loop for the remaining signature animals. Budget is tight: initial load 9.49 of 10 MB,
fauna costs about 24 KB per animal. User feedback from loop 3 still holds: keep scale and gateway.

## Objective
The remaining signature animals in fauna_zNN, stylized low-poly, one vertex-coloured object per zone:
Indian rhino (one horn, skin folds), white rhino (paler, two horns, square muzzle), hippo (barrel body, short
legs, wide muzzle), gaur (dark coat, white stockings, shoulder ridge, curved horns), white tiger (white with
dark stripes, tail), western lowland gorilla (knuckle-walking, silver back, long arms) and chimpanzee.
Cheap meshes (fewer segments for small animals) so the load stays under budget; coarsen the floor grid only if
it does not fit. Two unscored check views so the evaluator can see them.

## Acceptance checks
1. FAUNA_REPORT lists all 10 species (7 new: indian_rhino, white_rhino, hippo, gaur, white_tiger,
   lowland_gorilla, chimpanzee), at least 2 animals each, each with its own silhouette cue as above.
2. check_fauna passes for every animal: on its pad, clear of house and habitat features, spaced, and each
   adult within a real-world height range for its kind.
3. Two new unscored check cameras (check_rhinos over the rhino and gaur pads, check_primates over the tiger,
   gorilla and chimp pads) render, and each shows its animals.
4. Budgets: initial load ≤ 9.9 MB, draw calls ≤ 120, two builds byte-identical; G1–G3 pass; score ≥ 61.

Student scope: ≤ 25 min, build/fauna.py, data/tour.json (check cameras), build/enclosures.py only if the floor
grid must be coarsened.
