# Scenario design reference

Study date: 2026-11-22. Use alongside [DESIGN.MD](../DESIGN.MD) and the applicable official rules revision. These are design observations and provisional working targets, not additional game rules or a claim that a layout is balanced before playtesting.

## Evidence and source priority

Use the latest user-supplied source PDF when it differs from earlier chat text, screenshots or a stored map transcription. Preserve the source and its printed identifier. A local scenario JSON is a transcription, not automatically an authoritative copy of an official board. The following six one-page spreads were rendered and inspected; official elevations were counted visually with coordinate overlays and compared with available transcriptions. Custom elevation counts were sampled from the flat-color hex fills of the supplied PDFs.

Counts below are working estimates for the official maps, especially where tokens obscure the underlying fill. Do not present these numbers as a published terrain specification. All maps use the standard 203-cell board. Height 2 is a separate count, not included again under Height 1. Terrain overlays are recorded separately and must not be added to the raised-cell count.

| Source, printed identifier | Height 1 | Height 2 | Raised total | Raised share | Important components/overlays |
| --- | ---: | ---: | ---: | ---: | --- |
| ST01 Scenario 01, Sleeping Leviathan | ~36 | ~7 | ~43 | ~21% | 4 Objectives, 9 Upgrades, 2 Energy, 7 Garrisons per player |
| ST01 Scenario 02, Azure Fang | ~36 | ~2 | ~38 | ~19% | 4 Objectives, 9 Upgrades, 2 Energy, **8 Garrisons per player**; Water is an overlay |
| DX01 Scenario 03, Operation Lockdown | ~45 | ~9 | ~54 | ~27% | 4 Objectives, 9 Upgrades, 2 Energy, 7 Garrisons per player, 9 Impassable |
| DX01 Scenario 04, Operation Gravedigger | ~28 | ~10 | ~38 | ~19% | **3 Objectives, 8 Upgrades**, 2 Energy, 7 Garrisons per player, 6 Impassable, 2 Interaction Points; Minovsky Particles are an overlay |
| Custom Scenario 01, Last Transmission, supplied revised PDF | 46 | 12 | 58 | 28.6% | 4 Objectives, 9 Upgrades, 2 Energy, 7 Garrisons per player, 8 Impassable |
| Custom Scenario 02, Broken Chains, supplied revised PDF | 56 | 4 | 60 | 29.6% | 4 Objectives, **8 Upgrades**, 2 Energy, 7 Garrisons per player, 4 Impassable |

The custom maps are denser than this official sample. Do not mix them into a claimed official average. Do not assume a universal component budget: Gravedigger, Azure Fang and the revised Broken Chains differ from our earlier custom template.

Source filenames and SHA-256 (files supplied in `C:/Users/Zak/Downloads`; publication dates were not established by this study):

| Filename | SHA-256 |
| --- | --- |
| ST01_EN_scenario01_SLEEPING LEVIATHAN.pdf | `8c7358249e1f5fc88263e9c9b714fc9cd13e6a591fdf9a3b32956c25b32ca1d4` |
| ST01_EN_scenario02_AZURE FANG.pdf | `e67c2e303799f829882e18d0c56dc6a42743539f93275b133823f6f5d00d0c17` |
| DX01_EN_scenario03_OPERATION LOCKDOWN.pdf | `6dad521ad0194058bc7b9b36dfda0a68710244f49f1a134695c851f0348b8efe` |
| DX01_EN_scenario04_OPERATION GRAVEDIGGER.pdf | `c89893839e5c8ada825f0094b36e15189e70ca902321cf45bd7f1c1f4f6c364f` |
| Custom_Scenario01_Last_Transmission.pdf | `ab1b7af5ae154cbf552bd848bd386cfc0d566a6752808052e4e8263057b127fa` |
| Custom_Scenario02_Broken_Chains.pdf | `4994432b51f9a56fe841bf751c4e128c2a22ea1b7a41e06c76a8d9e253fc22ca` |

Working renders, coordinate overlays and source metadata are under `.build/scenario-study-20261122/`; they are generated reference material, not runtime assets. Rules cross-check: `Rules/GA_Official Core Rulebook_en_1106.pdf`, v1.2, updated November 06, 2026, especially deployment p12, movement pp17–19, and scenario tokens pp44–47.

## OP01 · Event Scenario 01 · Operation Shattered Vortex

The 2026-12-18 Hangar briefing revision replaces the original “Shattered Vortex” entry with the saved Battlefield edit “Operation Shattered Vortex”. It shortens the overview and objectives while retaining the printed scenario ID, board, scoring, and all four pulses. The official ID remains `official-shattered-vortex` so older matches stay linked.

The English sheet `OP01_EN_scenario01_SHATTERED VORTEX.pdf` was supplied on 2026-12-18. Its SHA-256 is `bd09de4cee863772b2545332341e8f0ec5fa613e7f524d614af44fd4c0a7712c`. The [board export](../authoring/scenarios/export-official-shattered-vortex.json) uses the Space palette. “Orbital Junction” is a location label derived from the mission text.

- The source map has no elevation key. The two raised cyan bands were interpreted as Height 1 (darker, 18 hexes) and Height 2 (brighter, 16 hexes). The remaining 169 hexes are ground. Where tokens cover a tile, use the surrounding fill to check elevation.
- The Singularity is Objective 1 at H07. Stabilization Nodes 2–5 occupy C05, M05, C10 and M10 respectively. Each is worth 5 VP per phase. Each side has two Bases and seven Garrisons. The map also holds ten Upgrades and two Energy. Preserve the Garrison colors shown on the sheet even where they break rotational symmetry.
- The red and blue Timeline icons come from the printed token legend. Only the official scenario ID enables the Round 5 and 10 reminders in phases 1 and 2. Confirm control, immunity, Data Cores and pulse effects at the table. Record VP and defeats manually.

## What the boards actually show

- Sleeping Leviathan, Azure Fang and Gravedigger retain strong 180-degree token pairing. Their scattered appearance is not proof of asymmetric resource access. Lockdown provides the clearer example of deliberately unpaired positions. Symmetry is a valid tool; our preference for less visibly symmetric new custom maps is a design choice.
- Garrisons are interleaved across the battlefield, including the opponent's half. Keeping each color entirely near its own Base removes much of their rescue/attack tension.
- Raised terrain forms several uneven compounds, shelves and smaller outlying pads. Open ground separates groups and offers bypasses. A terrain count alone does not describe movement, sight lines or the value of a firing position.
- Water, Minovsky Particles and Impassable Terrain have distinct functions. Their visual coverage is not an elevation count. A Ground Level hex with Minovsky Particles remains Ground Level.
- Resource locations offer choices between immediate pickups, progress toward Objectives, and garrison opportunities. Equal quantities on each side do not establish equal opportunity costs.

## Working lexicon and defaults for new custom maps

**Resource access:** Compare the movement and actions required to reach a reward, including elevation, blockers, engagement and detours from the mission. Do not compare only straight-line distance to a Base.

**Opening resources:** Pickups and garrison opportunities reachable early from each Base. Aim for comparable opportunities and costs, without requiring matching coordinates or identical terrain under each token.

**Contested resources:** Rewards for which both players have plausible access. Place them on different approaches, rather than collecting every neutral resource on a central axis.

**Forward Garrisons:** Allied Garrisons in exposed or opposing territory. These create a race between rescue and enemy attacks; they are not spawn locations.

**Terrain footprint:** Count unique hexes at each elevation; record overlays independently. For an ordinary 203-hex map, start around **40–55 raised hexes**, with Height 2 a small subset, then revise for mission needs. The official sample has roughly **2–10 Height 2 hexes**. These are starting ranges, not limits or targets that every board must meet.

**Approaches and bypasses:** Give important compounds multiple approaches and retain useful open-ground routes around them. Check crossings and relocation between Phase objectives. Avoid a continuous barrier unless the mission deliberately justifies it.

**Phase pressure:** Assess each scoring Phase separately. An advantageous route to Phase 1 Objectives may also give an advantage in Phase 2; evaluate the transition rather than assuming reversed VP values cancel advantages.

**Asymmetry:** For future custom maps, author positions deliberately rather than reflecting an entire half-board automatically. Equal resource budgets and comparable access can coexist with unpaired placements. Do not randomize positions simply to make them look irregular.

## Rules that affect layout analysis

- Deploy onto the allied **Base hex**, then move off before ending the activation. Carrier deployment has different placement rules when a scenario includes Carriers. Never describe Garrisons as ordinary deployment points.
- Ordinary Advance allows three hexes before modifiers. Ascending costs additional movement per elevation gained. Jumping depends on starting a move on elevated terrain; a ground-starting move does not gain jumping simply by climbing during that move. Apply the current official rules when analyzing routes.
- Objectives are contested from on or adjacent hexes under the normal control procedure. Compare access to those capture positions, not only the cost of standing on an Objective. Control persists; taking an enemy Objective requires its neutralization before capture.
- Allied Garrison rescue is a 2-Timeline primary action from an adjacent hex and scores 2 VP. Enemy Garrisons have 1 HP and score 2 VP when defeated. Enemy Garrisons affect passage, line of sight and engagement; they do not count as units for rules that specifically require a unit.
- Elevation affects movement, jumping and line of sight. Do not invent a general height-based range, defense or VP bonus.

## Review before accepting a map

1. Establish the specific component budget and scoring rules from the current scenario revision. Preserve identifiers and ordinary component meanings.
2. Count 203 valid coordinates (A–O; odd columns 14 rows, even columns 13), verify token counts, and reject collisions or tokens on Impassable hexes.
3. Count Ground Level, Height 1, Height 2 and overlays separately. Inspect terrain continuity, bypasses, firing positions and actual sight lines.
4. Check both Base exits, pickup access, friendly rescue access, enemy-garrison opportunities, capture areas and transitions between Phase objectives. Treat heights and colors separately from geography.
5. Validate the scenario schema when producing JSON. Do not treat an internal map-only JSON as a complete scenario import. Preserve full mission text and scoring when exporting a complete scenario.
6. Inspect the rendered board, labels, legend and token visibility. Use the Pineapple 32 terrain palette defined in DESIGN.MD.
7. Play both sides with the same squads, then swap squads/sides. Record first capture timing, Phase VP by source, rescue/defeat opportunities, energy/upgrades obtained, routes actually used, and any dominant firing position. Movement estimates cannot establish match balance.
8. Record terrain/token revisions as gameplay changes. Keep earlier versions and source files; do not replace saved-match snapshots or publish a revised scenario without a request.

## Operation False Colors — map revision 2

2026-11-22: gameplay layout revision, not an artwork-only update. Unofficial playtest draft. North–south deployment and the existing component pool/scoring are retained. Red Base H1; Blue Base H13. Four Objectives, nine Upgrades, two Energy pickups, seven Garrisons per player, four Impassable overlays. Ground Level 157; Height 1 38; Height 2 8: 46 raised hexes, 22.7% of 203.

### Replacement Game Board description

The Red Base is at the northern end of the airbase and the Blue Base is at the southern end. Two raised command compounds hold the records at Objectives 1 and 2. Smaller service buildings and observation platforms break up the northern, southern and outer approaches. Four Impassable hexes mark sealed sections of the compounds. Ground-level routes lead around the buildings to the western and eastern flight-control positions at Objectives 3 and 4. Garrisons and supplies are scattered across both sides of the district. Use the normal rules for elevation and Impassable Terrain.

### Exact placement

| Component | Coordinates |
| --- | --- |
| Objective 1 — Command records | G6, Height 2 |
| Objective 2 — Command records | I9, Height 2 |
| Objective 3 — Flight control | C8, Ground Level |
| Objective 4 — Flight control | M6, Ground Level |
| Blue Base | H13 |
| Red Base | H1 |
| Blue Garrisons | B3, F3, N5, I6, D9, G10, K11 |
| Red Garrisons | E3, J3, M4, F8, B11, I11, M12 |
| Upgrades, face down | D3, H3, K5, D11, H11, L10, E7, I8, L8 |
| Energy | E10, K4 |
| Impassable overlays | F5, F6, J9, K8 (all Height 1) |
| Height 2 | G5, G6, I9, J10, C10, M11, L3, H7 |
| Height 1 only | E5, F5, E6, F6, F7, G7, H8, I8, J8, K8, H9, J9, K9, I10, E2, F2, G2, F3, G3, L10, M10, L11, N11, B9, C9, D9, B10, C11, D11, K3, M3, K4, L4, M4, L5, H6, I6, I7 |

All unlisted cells are Ground Level. Phase 1: Objectives 1–2 score 8 VP each; 3–4 score 2 VP each. Phase 2: Objectives 1–2 score 2 VP each; 3–4 score 8 VP each. Other VP sources and the normal capture procedure are unchanged.

The ordinary-movement screening model starts on each Base, includes ascent, starting-elevation jumping, fixed enemy Garrisons and engagement, and considers Objective-adjacent capture positions. It excludes unit abilities, active enemy units, combat, weapon lines, Timeline/Phase timing and removal of Garrisons. It measures minimum separate Advance actions, not turns or the cost of a route collecting multiple rewards.

| Access check | Blue | Red |
| --- | ---: | ---: |
| Objective 1 capture area | 3 | 2 |
| Objective 2 capture area | 2 | 3 |
| Objective 3 capture area | 3 | 3 |
| Objective 4 capture area | 3 | 3 |
| Three nearby Upgrade access costs, considered separately | 1, 2, 2 | 1, 2, 2 |
| Each of the three central Upgrades | 3 | 3 |
| Nearby Energy pickup | 2 | 2 |
| Allied Garrison rescue access costs, sorted | 1, 1, 2, 3, 4, 5, 5 | 1, 1, 2, 3, 4, 5, 5 |

Only H3 and H11 of the nine Upgrade positions are rotational counterparts. The 199 non-Impassable hexes form one connected region, and every legal non-structure endpoint is reachable for either side in the screening model. These checks establish a useful starting point for playtesting, not proven competitive balance.

Generated working layout, audit, map-only data and interactive map are under `.build/false-colors/revision-2-*` and `.build/false-colors/false-colors-rev2.html`. This document retains the full coordinate specification independently of those generated files.
