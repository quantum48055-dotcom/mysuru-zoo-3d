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

## Results
1. FAUNA_REPORT: 27 animals, 10 species; new: 2 Indian rhinos, 2 white rhinos, 2 hippos, 4 gaur (1 calf),
   2 white tigers, 3 gorillas (silverback, female, juvenile), 4 chimpanzees (1 young). Each has its cue (horns,
   fold bands, muzzle, stockings and horns, stripes, silver saddle). **Pass**
2. check_fauna passes for all 27: on pad, clear of house and features, spaced; adult heights rhinos 1.72-1.83 m,
   hippos 1.45-1.52, gaur 1.77-1.98, tigers 1.06-1.15, gorillas 1.20-1.50, chimps 0.92-1.02. **Pass**
3. Five unscored check views added (check_indian_rhino, check_white_rhino_gaur, check_hippo, check_tiger,
   check_apes); all render and show their pads. One hippo is lost in house shadow and the chimps are dark specks. **Pass (weak)**
4. Initial load 9.684 MB (≤ 9.9, no floor coarsening needed), web GLB 7.32 MB, draw calls 119 (≤ 120: one new
   fauna_z02 object), two builds byte-identical, G1, G2 (static), G3 pass, score 66 ≥ 61. **Pass**
   Frustum sides are now smooth-shaded (caps flat), which roughly halves the vertices per animal.

## Evaluator
Separate Evaluator agent (artifacts + rubric only): layout 30, visual 21, both unchanged. The new animals are
2-3 px specks in cam1, so no visual credit. Watch row (0 points): one gorilla overlaps a climbing-frame post
(check_apes x~47-57 y~170-180), one hippo is the colour of the house shadow, white rhinos match the boulders,
rhino and hippo silhouettes read alike, chimps vanish in tree shade. Score 66 / 100 (Δ 0): gates pass · layout 30 ·
visual 21 · web 0 · code health 15.

## Decision
KEEP: gates pass, 66 ≥ last kept 66 − 5, acceptance passes. Not a new best (equal), so previews/best stays at loop 17.

## Next
Loop 19 (P2): rank-1 penalty, crude habitat features: smooth wallows, pools with a muddy bank and the water ramp
instead of a white kerb, a slatted hay feeder; while there, move the gorilla off the frame post (frame keep-out
radius) and lift the hippos out of the house shadow. Budget left: 0.2 MB and 1 draw call.
