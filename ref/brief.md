# Reference brief · Mysuru Zoo 3D (Loop 2)

Independent visualization of Sri Chamarajendra Zoological Gardens, Mysuru. No official logo,
branding or ticketing UI. Photos and maps were read for reference only; none are in this repo.
Coordinates in `data/layout.json` are metres from the zoo centre, +X east, +Y north.

## Sources

| Id | Source | What it confirmed | Reached how |
|---|---|---|---|
| S1 | Wikipedia, "Mysore Zoo" | 1892 opening, 157 acres, centre 12°18′03″N 76°40′04″E, Karanji Lake on the east side, Chamundi Hills as catchment/backdrop, bandstand, renovated entrance gate, species list | web fetch |
| S2 | mysuruzoo.info, "About zoo" | 157.02 acres incl. 77.02 acres of Karanji Lake; moated enclosures replaced barred ones (master plan); founder's bust near the entrance (centenary) | web fetch |
| S3 | Wikipedia, "Karanji Lake" | lake centre 12°18′10″N 76°40′25″E; walk-through aviary 60 m long × 40 m wide × 20 m high; butterfly-park island with bridge; nesting islands; watch tower; boating jetty | web fetch |
| S4 | CZA annual report 2024-25 (Mysuru zoo) | basic-info table gives 80 acres for the zoo proper (157 incl. lake); 2024-25 works: giraffe holding room, chimpanzee holding + day kraal, tiger viewpoint, elephant shade | web fetch of cza.nic.in PDF (direct download host blocked) |
| S5 | all-maps.com page about the 2022–2024 zoo map | features exist: Karanji Lake viewpoint, reptile house, giraffe feeding zone, amphitheatre, white tiger enclosure, central refreshment centre. No positions | web fetch (map is an image only) |
| S6 | Wikipedia, "Chamundi Hills" | average elevation ~1,060 m | web fetch |
| S7 | Wikipedia, "Mysore Palace" | palace 12°18′14″N 76°39′17″E | web fetch |
| S8 | S4 report, narrative sections | white tigress Manya died Aug 2024; two female gorillas acquired | web fetch |

Not reachable from the loop machine: OpenStreetMap Overpass (overpass-api.de and a mirror) and
direct downloads from cza.nic.in; the official master-plan and zoo-map PDFs on mysuruzoo.info
failed to load. Logged in `state/BLOCKERS.md`. So no OSM data is used yet and every position inside
the zoo is approximate.

## Spec anchors, checked

| Spec anchor | Result |
|---|---|
| Opened 1892 | **Verified** (S1, S2). Named Sri Chamarajendra Zoological Gardens in 1909 (S2) |
| ~157 acres | **Verified, with a nuance**: 157.02 acres includes 77.02 acres of Karanji Lake (S2); the zoo proper is ~80 acres (S4). Layout uses a ~630 × 500 m zoo plus the lake to the east |
| Centre ≈ 12.3008 N 76.6677 E | **Verified** (S1) |
| ~2 km SE of Mysuru Palace | **Corrected**: centre to centre ~1.45 km, zoo is east-south-east of the palace (S1 + S7); S1 quotes ~700 m, likely edge to edge |
| Moated open enclosures | **Verified** (S2) |
| Founder's bust near the entrance | **Verified** (S2); exact spot unknown |
| Karanji Lake behind the zoo at the foot of Chamundi Hills | **Verified, refined**: lake lies east of the zoo, centre ~640 m E / 215 m N of the zoo centre (S3); the hills are its catchment, ~3 km to the south (summit position from memory, **unverified**) |
| Aviary ≈ 60 × 40 × 20 m on the shore | **Verified** (S3); which shore is not stated, placed north-west |
| Asiatic elephant, giraffe, lowland gorilla, Indian + white rhino, hippo, gaur, chimpanzee, pelicans, spoonbills | **Verified** (S1) |
| African elephant | **Unverified**: not in the sources read this loop |
| White tiger | **Partly**: white tiger enclosure on the map (S5); a white tigress died in Aug 2024 (S8). Kept as a white-morph tiger enclosure per the spec |
| (added) Bornean orangutan | Present; only Indian zoo with orangutans (S1). Added to `species.json` |

## Layout decisions (all approximate until a map or OSM is reachable)

- Entrance gateway on the city-facing west edge (palace is to the west-north-west), bust just inside.
- North-central zone (z02): primates (gorilla, chimpanzee, orangutan) and the white tiger; bandstand and
  refreshment centre in the middle of the zoo.
- South-central zone (z03): elephants, rhinos, gaur, in large moated paddocks.
- East zone (z04): giraffe, hippo pond, water-bird pond, reptile house, amphitheatre, toward the lake.
- Karanji Lake (z05/z06): ~31 ha ellipse; aviary on the north-west shore, butterfly island with bridge,
  a nesting island, a watch tower on the east shore.
- Backdrops: Chamundi Hills to the south (~300 m above the zoo), optional palace silhouette to the WNW.
- One main visitor loop path; `scripts/check_layout.py` proves it crosses no enclosure.

## Notes for later loops

- Eval camera cam3 is named "toward Chamundi Hills" but looks north-east toward the lake; the hills are
  south. Cameras stay fixed for scoring, so this is noted, not changed.
- The ground is about 760 m above sea level; the hills rise ~300 m above it. Terrain in P1 can use a gentle
  slope down to the lake shore.
- If OSM becomes reachable, replace `zoo_boundary`, the lake outline and the path with OSM geometry and
  credit "© OpenStreetMap contributors" in the viewer and README.
