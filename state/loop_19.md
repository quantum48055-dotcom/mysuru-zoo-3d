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
