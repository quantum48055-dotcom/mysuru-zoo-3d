# Loop 15 · P2 Content

## Carried in
Last kept: loop 14, score 62 (3bac337). Gates passed, no reverts, so this loop takes the loop 14 hint:
penalty rank 3 (cam3's palms stand among the cypresses in the midground, −1), then the phase item, the
first stylized low-poly signature animals. The top penalty (flat hazy light, matte water) is P3 work and
stays queued. Score has been flat at 62 for three loops; this loop names whether a light/water pass would
move it more. User feedback from loop 3 still holds: keep scale and gateway.

## Objective
Palms out of cam3's midground and the first animals. Palms stay out of every low camera's view cone
(z < SIGHT_CAM_Z, which includes cam3 at 12 m) within PALM_EYE_R, not only eye-level ones, so no palm
crown overlaps a column (cypress-like) crown in a low camera's view. A new build/fauna.py builds stylized
low-poly animals from frustums and boxes in one vertex-coloured object per zone (fauna_zNN, material
foliage_vc, no new materials): Asiatic elephants (2 adults + 1 calf), African elephants (2, bigger ears
and tusks) and giraffes (3), static standing poses, seeded positions and headings on each enclosure's
earth pad, clear of the moat, night house and pond.

## Acceptance checks
1. Palms: none inside any low camera's (z < 60 m) view cone (half FOV + 5°) within 400 m; check_palms
   fails the build otherwise; crown-room rule from loop 14 still holds.
2. Animals: 3 Asiatic elephants, 2 African elephants, 3 giraffes, each fully on its own enclosure's pad
   (≥ 2 m inside the pad edge), outside the night house and pond, ≥ 1.5 body lengths apart; check_fauna
   fails the build otherwise. Heights to scale: adult Asiatic elephant shoulder 2.6–3.0 m, African
   3.0–3.6 m, giraffe head 4.6–5.5 m.
3. Budgets: draw calls ≤ 115, GLB ≤ 6.8 MB, two builds byte-identical.
4. G1–G3 pass, score ≥ 57 (last kept 62 − 5).

Student scope: ≤ 25 min, build/flora.py (palm cone rule), build/fauna.py, an unscored check camera on
the elephants in data/tour.json.
