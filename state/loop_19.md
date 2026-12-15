# Loop 19 · P2 Content

## Carried in
Last kept: loop 18, score 66 (3c0df62); best 66 (loop 17). Gates passed, no reverts in the last 3 loops.
Top penalty (rank 1, 1 point, effort S): crude habitat features (blurry square-cored wallows, flat pool discs
with a white kerb and no bank, giraffe feeder reads as a lamp post, orange log). Watch row (rank 9): a gorilla
overlaps a climbing-frame post, a hippo is lost in the house shadow beside an empty pool. Budget: initial load
9.684 of 10 MB (target 9.9), 119 draw calls (target 120). User feedback from loop 3 still holds: keep scale and gateway.

## Objective
Rework the habitat features without new draw calls: smooth radial wallows (own fan mesh in the floor, darker wet
centre with a small water puddle), pools with a sloping muddy bank instead of the stone kerb and water with a
shallow-to-deep ramp (shell water switches to the vertex-coloured water material), a slatted hay feeder on four
posts, bark-brown logs. Fauna: wider keep-out around climbing frames, animals kept out of the night-house shadow
(sun from data/lighting.json), and one hippo half in its pool.

## Acceptance checks
1. Wallows are radial fans (no grid-cell edge in their colour) with a puddle; pools have no stone rim, a mud bank
   ring and water coloured from a light rim to a dark centre; the feeder is a slatted box on 4 posts.
2. check_fauna passes; no animal centre lies in a night-house shadow (except where no room is left, reported);
   one hippo stands in the pool with its back above the water; the gorilla is at least 2 m clear of every frame post.
3. Check views (check_african_elephants, check_hippo, check_giraffe, check_apes) render and show the changes.
4. Budgets: initial load ≤ 9.9 MB, draw calls ≤ 120, two builds byte-identical; G1–G3 pass; score ≥ 61.

Student scope: ≤ 25 min, build/enclosures.py, build/fauna.py.

## Results
Session restarted mid-loop (lock refreshed at 01:57Z; no other loop had started).
1. Wallows are 24-segment radial fans (smooth-shaded, wet dark heart, splashed rim, flat skirt in the floor's own
   tone) with a muddy puddle; pools lost the stone kerb and sit in a sloping mud bank, water with the lake's
   shallow-to-deep ramp (shell water now uses the vertex-coloured water material, stone/plaster/roof painted white);
   the giraffe feeder is a slatted, capped hay rack on 4 posts. Logs got a bark tone but still read cold. **Pass (logs weak)**
2. check_fauna passes; FAUNA_REPORT in_pool: 1 hippo, in_house_shade: none; frame keep-out 1.15 r + 1 m, gorillas clear
   of the frame. **Pass**
3. check_african_elephants, check_hippo, check_giraffe, check_apes render and show the changes. **Pass**
4. Initial load 9.827 MB, 119 draw calls (white rhino wallow moved to the Indian rhino's spot so their identical
   shells still share one mesh), two builds byte-identical, G1, G2 (static), G3 pass, score 67. **Pass**

## Evaluator
Separate Evaluator agent: layout 30 (±0), visual 22 (+1): white pool kerbs gone in cam1 and cam3, rank-1 point
credited. Held: logs read navy-grey; new watch item, wallow puddle is a hard-edged flat disc that reads as a hole.
Score 67 / 100 (Δ +1): gates pass · layout 30 · visual 22 · web 0 · code health 15.

## Decision
KEEP: gates pass, 67 > last kept 66. New best, previews/best refreshed.

## Next
Loop 20 (P2): rank-1 penalty, near lake water flat navy: reuse the pool water ramp and mud bank on the Karanji shore;
while there, soften the wallow puddle edge and warm the log tone. Budget: 0.07 MB and 1 draw call.
