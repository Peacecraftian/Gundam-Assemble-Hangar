# Gundam Assemble Hangar · Graphite Bridge

**Production UI reference for Windows and Android · [Hangar v1.4.2](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/tag/v1.4.2)**

Graphite Bridge treats the shared screen as a mobile suit maintenance console. Players should be able to find the score, the current round and the selected unit from across the table. Give each a different visual cue. The score glows behind glass, the round has a frame, and the card sits in a dark recess. Keep the surrounding hardware quiet enough for all three to stand out.

![Windows Match Console with mirrored player controls, a shared Timeline and the selected Gundam between the Hangars.](docs/screenshots/match-console.webp)

[Windows at 1600 × 900](docs/screenshots/match-console.webp) · [Android in landscape](docs/screenshots/android-match-console.webp) · [Mission Sortie](docs/screenshots/mission-sortie.webp) · [Service Bay](docs/screenshots/service-bay.webp)

Use these shipping screens for visual comparisons. Pilot Focus is an earlier exploration. When adding a control, follow the nearest equivalent on the same screen and check its counterpart on the other platform.

## Choosing a surface

| What the player needs | Treatment | Example |
| --- | --- | --- |
| Find a workspace | Ivory enamel fascia, dark inset navigation, amber underline on the active tab | Match Console |
| Identify a player | Tinted housing, enamel nameplate, player number and name | Score panel and matching Timeline lane |
| Read a score | Recessed glass with orange phosphor digits | Both VP totals |
| Take a frequent match action | Raised ivory key with a dark legend | Dash, HP −/+, Attack |
| Open a special unit control | Raised amber key | Service Bay, Remote Weapon System (RWS) shortcut |
| Change a setting or navigate | Graphite key or recessed field, with a visible selected state | Round arrows, Service Bay options |
| Confirm a primary choice | Amber action in the relevant footer | Start Match, Save Unit |

For example, a new player action belongs with the ivory keys on **both** sides. For a new editable stat, start with the graphite controls in Service Bay. Reserve the Match Console’s raised ivory keys for direct actions and the phosphor treatment for scores.

## Color and materials

These are the base colors used by the renderers. Sample the source values when creating a variant. The rendered pixels include gradients, highlights and shadows.

| Role | Reference colors |
| --- | --- |
| Workspace, panel, raised rail, recessed field | `#151A1C` · `#242B2D` · `#2D3537` · `#191F21` |
| Primary text, secondary text, keyboard focus | `#F2EDE0` · `#B4BCB5` · `#D1EDFF` |
| Header enamel and dark ink | `#E2DACA` · `#242A29` |
| Action amber, service orange, dark amber text | `#FFB762` · `#F3A14D` · `#261A10` |
| Player 1 / Blue · accent, housing, plate face | `#82D6C3` · `#293D3A` · `#1D393A` |
| Player 2 / Red · accent, housing, plate face | `#FFA18D` · `#41332F` · `#4B2823` |
| Unit Card surround, well, control rail | `#2E2B28` · `#1B1A19` · `#272523` |
| Ivory key, amber key, legend | `#E3D1B3` · `#FFBA50` · `#20150C` |
| Ready, danger text, danger background | `#B2D98A` · `#FFD6D1` · `#462F2D` |

The plate and key faces above are Windows base fills. Android uses vertical gradients for the same materials. Compare their apparent brightness and contrast at device size. Keep teal and salmon on the housings, Hangars and unit identifiers so either player can recognize the same action by its shape and color.

### Depth, edges and finish

- **Raised surfaces** catch light along the upper lip and carry a deeper shadow below. Reverse the lighting for a recess. Give each major panel one housing. Use spacing and rails to group its contents.
- **Corners** stay transparent through the final draw. Show the continuous workspace grid and gradient outside a panel, and the actual parent surface outside nested controls. Inset or clip texture, highlights, shadows and child artwork to their contours. Check for square tips at every corner after resizing and pressing.
- **Texture** stays faint and stationary on the warm charcoal card surround. Keep the Timeline surround, wells, measuring strip and nameplates smooth. Avoid repeated noise bands, scan lines, pixel fonts and hard stair-stepped edges.
- **Hardware** has a specific location. The large slotted screws in the Windows header toggle fullscreen. The small domed rivets on player plates are decorative. Keep the lamp, speaker grille, chevrons and hazard markings in their established roles.

### Type and interaction states

Use **Chakra Petch Bold** for headings, navigation and display labels. Use **Saira Stencil One** for the unit slot numbers on Timeline tokens. Keep explanatory copy in a readable UI face and use monospace for short codes and values. Windows uses Segoe UI Bold for compact player actions. Keep those legends uppercase, centered and clear of the lower bevel, with up to two lines.

| Key state | What changes |
| --- | --- |
| Rest | A narrow highlight, broad face and deep lower bevel establish height. |
| Hover, where supported | Lighten the face without moving the label or adjacent controls. |
| Pressed | Lower the face and collapse the lower bevel. Keep the full hit area fixed. |
| Keyboard focus | Show a pale blue outline distinct from amber selection. |
| Disabled | Lower and mute the key. Raised keycaps use brown with a readable `#C7B9A7` legend. Suppress activation. |

Keep keyboard access, accessible names, visible focus and a clear way to cancel. Pair color with text, shape or an icon. Touch actions must be discoverable without hover. Windows pointers use Hangar orange, a dark outline and a soft glow. Keep the text caret a thin orange line.

## Match Console

Design for a shared **15-inch Windows display at 1600 × 900** and a landscape Android tablet. Preserve the panel proportions and button footprints when changing a finish. Keep the phase and round between the two players, the Timeline across the full width, the selected card between the Hangars and match-wide actions in the footer.

### Scores and player controls

From each outer edge toward the center, place the VP window, player plate and three-column, two-row action grid. Mirror the columns for Red. On Android below 1000 dp of screen width, stack each score and name above its keys. Keep the player order and mirrored actions intact.

- **VP glass.** Use the same near-black cavity (`#100B08`) on both sides. Draw the custom 6 × 10 stroke paths with an orange halo, amber stroke and pale `#FFE384` core. Keep the glow inside the rim. Show at least two characters (`00`, `07`, `-5`) and fit the entire signed value in the window. Preserve the score’s tap action, focus and accessible value.
- **Nameplates.** Repeat the smooth teal and rust-red enamel in the Timeline gutter. Keep the player identifier smaller than the name. Leave room for long names and wrapping. Set one brass rivet inside each corner, with a dark seat, a `#6F451F` rim and a `#FFF3C6` glint just above center. Windows uses 5 or 7 px heads with a 5 px inset. Android uses 4 dp heads with a 4 dp inset.

### Timeline

Use two independent graphite lanes under a single ivory measuring strip. On Windows the lanes shade from `#191919` to `#232324` and the strip from `#BEA98D` to `#EFDFC4`. Center the two-digit round labels above the ticks.

| Ruler measurement | Windows | Android |
| --- | --- | --- |
| Strip height | 29 px | 22 dp |
| Boundary / midpoint / minor tick | 16 / 8 / 5 px | 13 / 7 / 5 dp |

Divide each of the ten rounds into ten equal intervals. Derive ticks, dividers, the amber current-round frame and drop targets from the same column boundaries, including rounding at odd widths. Extend the frame across both lanes without covering tokens. Keep **Activate** and **End activation** the same size so the Timeline stays fixed when players switch modes. Preserve the existing portraits, slot badges, names, selection borders, stack scrolling, drag insertion and **Other Phases** access.

### Selected Unit Card and Hangars

Keep the brown tint close to charcoal. Use muted bronze bevels around the dark well so the printed card stays brightest. Keep HP and Energy controls above the card, upgrades on the left, statuses on the right, and meters and unit actions below. Allow room for the [RWS shortcut](docs/screenshots/remote-weapons.png) without obscuring the card or shifting the Timeline when selection changes.

Pair pink HP segments with a heart and warm yellow or amber Energy segments with a bolt. Preserve values and overflow indicators. Keep Reserve units recognizable under their dimming, with deployment state and action visible. Use the same slot number and portrait to connect a Hangar unit with its Timeline token.

## Other workspaces and artwork

- **Mission Sortie** keeps catalog search, card inspection and squad assembly visible together. Preserve full-art inspection, player identity and duplicate-unit feedback.
- **Service Bay** groups inspection, unit state, upgrades and scheduling. Keep individual Shield states and stack position legible. Apply edits as one transaction and allow cancellation.
- **Attack and ability dialogs** keep the acting unit, targets, costs and result preview legible before confirmation. Compare the [multi-target tray](docs/screenshots/attack-multi.png) and [repair preview](docs/screenshots/ability-repair.png).
- **[Battlefield](docs/screenshots/battlefield.webp)** uses letters across the top and numbers down the sides. Keep objective locations and VP values visible while editing the map.
- **[Tactics](docs/screenshots/tactics.webp)** keeps the two card fans at the edges. Use the center for squad eligibility, card inspection and deck controls. Show the qualifying Unit Card’s full artwork and preserve the full front of each card in hand.

Preserve published artwork, transparent corners and the off-white rim on full previews and the Tactics fan. Crop Hangar portraits to bleed. Keep editable SVG masters separate from the content-hashed, sized derivatives the application displays. Retain font and icon licenses. See [AGENTS.md](AGENTS.md) for the asset pipeline.

### Battlefield palette rules

Use exact opaque swatches from [Pineapple 32](Images/palette_pineapple-32-32x.png) by default when creating Battlefield environment palettes for future releases. The terrain fills, legend swatches, hex dividers, and selection outline draw from this set. Give Ground Level, Height 1, and Height 2 distinct, readable shades.

Space Ground Level uses a sparse, static board-wide star field in Pineapple 32 shades. Keep its fixed seed and board-relative positions stable across resizing, scenario loading, and terrain edits. Stars appear only on Space ground, below special-terrain decals, grid lines, and gameplay tokens. Do not repeat a texture per hex or animate the points. The three elevation fill colors remain unchanged. See the [Battlefield reference](docs/screenshots/battlefield.png) for the surrounding controls.

For scenario terrain density, token distribution, resource access and Phase scoring checks, use the [scenario design reference](docs/SCENARIO_DESIGN.md). It distinguishes observations from official maps from provisional custom-design targets and records source revisions and map changes.

## Implementation references

| Component | Windows · Tk | Android · native views |
| --- | --- | --- |
| Shell and controls | [theme.py](companion/theme.py), [workspace.py](companion/workspace.py) | [ConsoleSkin.java](platforms/android/app/src/main/java/app/hangar/prototype/ConsoleSkin.java) |
| Keycaps, plates and Unit Card | [card_panel.py](companion/card_panel.py), [touch_cards.py](companion/touch_cards.py) | [CardPanel.java](platforms/android/app/src/main/java/app/hangar/prototype/CardPanel.java), [TabletActivity.java](platforms/android/app/src/main/java/app/hangar/prototype/TabletActivity.java) |
| Scoring | [touch_scores_panel.py](companion/touch_scores_panel.py), [vp_display.py](companion/vp_display.py) | [VictoryPoints.java](platforms/android/app/src/main/java/app/hangar/prototype/VictoryPoints.java) |
| Ruler, lanes and tokens | [timeline_panel.py](companion/timeline_panel.py), [board.py](companion/board.py) | [Timeline.java](platforms/android/app/src/main/java/app/hangar/prototype/Timeline.java) |

## Review before shipping

- [ ] Compare both platforms with the reference screens. Check Windows at 1020 × 595, 1600 × 900 and high DPI. Check Android on both sides of the 1000 dp layout change.
- [ ] Inspect corners over the workspace and inside colored panels at rest, on hover, with keyboard focus, while pressed and when disabled. Check long names and two-line keys.
- [ ] Try VP totals `00`, `07`, `123`, `-45` and `6789`. Check the whole value, halo and tap target at compact size.
- [ ] Drag through a crowded stack, change rounds and select units with and without RWS. Verify token alignment, layer order, readable card art and missing-image fallbacks.
- [ ] Use a separate save database for smoke tests. Check scoring, deployment, defeat, Undo, cancellation and revision conflicts. Preserve saved matches and duplicate-unit rules.

Focused Windows checks cover [surface corners](tests/test_surface_corners.py), [VP rendering](tests/test_vp_display.py) and [touch layouts](tests/test_touch_resolutions.py). For a future browser port, use the shipping Tk application as the behavior reference and verify match, RWS, save and undo parity.
