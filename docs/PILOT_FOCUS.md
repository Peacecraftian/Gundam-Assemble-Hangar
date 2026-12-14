# Pilot Focus

**Gundam Assemble Hangar · Touch design system · v0.1**

Proposed visual language for an experimental fork. [DESIGN.MD](../DESIGN.MD) still governs the shipping application. This guide separates a surface restyle from the optional cockpit layout so that each can be evaluated independently.

The visual reference is the third Match Console study, **Pilot Focus**. A local copy lives at `.build/match-console-concepts/03-pilot-focus.png` when available. The study is untracked and stays out of release packages. The specifications below are sufficient to work without it. Colors are normalized from the study. Type, geometry and timings are proposed implementation values.

[Foundations](#foundations) · [Match Console](#match-console-blueprint) · [Other screens](#carry-the-livery-across-hangar) · [Implementation](#implementation-map-for-a-future-fork) · [Review](#review-checklist)

## What makes it Pilot Focus

The selected suit sits in a dark maintenance bay between two instrument arcs. The players own the outer edges. The timeline runs along the bottom within reach of either player. The eye should find **whose unit, how much HP, which round** before reading any small text.

- **Use light to show state.** The brightest edges belong to the selected unit and the current round. Idle slots recede. Team colors identify ownership even when selection changes.
- **Give the suit room.** A single large portrait carries the atmosphere. Keep navigation, readouts and the timeline calm enough for a long session.
- **Make touch obvious.** Raised surfaces accept input. Recessed surfaces hold data. Pair every gesture with a visible way to complete the same operation.
- **Keep the table legible.** Retain both scores, both Hangars and both Timeline lanes in the resting console. Changing selection never moves another player's controls.

Remove the enamel nameplate, grille, decorative screws, corner ticks, clipped polygons and stencil numerals from the new chrome. Keep useful functions such as fullscreen. Avoid scanlines, simulated reflections over text, permanent pulsing, repeated hazard stripes and luminous outlines on every panel.

## Foundations

### Color roles

Use these semantic names in the fork. Values are opaque sRGB. Team pairs are ordered by player slot, regardless of custom names or selection. Use a separate token for each meaning even if two values happen to match.

| Token | Value | Use |
| --- | --- | --- |
| `shell` | `#030F1B` | Edge-to-edge backdrop and gaps |
| `well` | `#071422` | Empty round slots, form wells, art fallback |
| `panel` | `#0C1C2D` | Shared housings, header, menu and dialog body |
| `rail` | `#14283C` | Section headers and raised strips |
| `key` | `#192B40` | Neutral touch face |
| `key.light` | `#25394F` | Top of the face and hover fill |
| `line` | `#334A61` | Decorative divisions only |
| `edge` | `#839DB6` | Control boundaries and unfilled meter edges |
| `ink` | `#F5F9FF` | Labels, values and primary icons |
| `muted` | `#B8CADC` | Maximum HP, captions and metadata |
| `team.1` / `team.1.well` | `#73D3FF` / `#072B4C` | Player 1, left wing, upper lane |
| `team.2` / `team.2.well` | `#FF9397` / `#401720` | Player 2, right wing, lower lane |
| `hp` / `energy` | `#66D9FF` / `#FF934F` | Center arcs, paired with labels and numeric values |
| `action` / `action.well` | `#FFD16B` / `#40270F` | Service Bay, eligible Deploy, current round |
| `danger` / `danger.well` | `#FFD0C9` / `#4A1D27` | Destructive confirmation and error, with warning glyph |
| `ready` | `#8CE5BC` | Successful save or completed operation, with text |
| `focus` | `#FFFFFF` | Outer keyboard focus ring |
| `disabled` | `#8799AD` | Unavailable labels on a flat well |

**Contrast targets.** Aim for 4.5∶1 or better for all text and 3∶1 for essential shapes against adjacent surfaces. The following ratios use solid fills before lighting. Check actual rendered pixels over art and gradients too.

| Pair | Ratio |
| --- | ---: |
| Ink / panel | 16.30∶1 |
| Muted / panel | 10.27∶1 |
| Player 1 / own well | 8.56∶1 |
| Player 2 / own well | 7.25∶1 |
| Action / action well | 9.63∶1 |
| Edge / key light | 4.20∶1 |

Use white numbers on dark wells. Place a solid dark backing beneath text if the portrait becomes bright. Never use white text on a solid amber face. Keep pointer shapes Hangar orange with the current dark outline, soft glow and hotspots. Keep the insertion caret thin and orange.

### Type and iconography

Use **Inter** with static Regular, SemiBold and Bold faces as the design target. For a first offline build, use **Segoe UI** on Windows and **Roboto** on Android until the font files and notices are packaged. Measure the actual fallback. Use the same family for the score and the interface. Keep the printed typography on cards intact.

| Role | Size / line height at 1600 × 900 | Weight | Application |
| --- | ---: | ---: | --- |
| Score | 64 / 72 | 700 | VP totals |
| Instrument | 52 / 60 | 700 | Current HP and Energy |
| Unit | 40 / 48 | 700 | Selected suit |
| Mission | 28 / 36 | 700 | Scenario or active workspace |
| Section | 22 / 28 | 600 | Player and unit names, dialog headings |
| Control | 18 / 24 | 600 | Key labels, round values, fields |
| Body | 16 / 22 | 400 | Instructions and history |
| Caption | 14 / 18 | 600 | Slot, state and secondary readouts |

Use sentence case for instructions and the existing names for commands. Keep HP, VP, TL, RWS and printed IDs uppercase. Use tabular lining digits where supported, otherwise reserve the measured width of the widest value. Keep two digits for round and ordinary VP totals. Expand for larger or signed scores. Never clip a digit. HP reads **12/16** with the denominator smaller and aligned to the baseline.

Use the existing icon family with rounded joins, approximately 2 units of stroke on a 24-unit grid. Pair a wrench with Service Bay, a card with View Card and an undo arrow with Undo. Keep printed status and upgrade glyphs distinct. Use a stable emblem plus the player name on each wing and lane. Preserve slot numbers for identical units. Reserve icon-only controls for familiar symbols such as −, + and arrows. Supply a spoken label that identifies the action and unit.

### Geometry and light

All layout numbers below are logical pixels at the Windows reference size. Apply display scaling once. Use dp for Android geometry and sp for type, then check the available viewport after system insets.

| Property | Specification |
| --- | --- |
| Spacing | 4-unit base. Use 8 between related targets, 12 between groups, 16 inside a housing, 24 between unrelated sections. |
| Corners | 8 for tokens and fields, 12 for keys, 16 for portrait rows, 24 for primary housings. Use circles for instrument steppers. |
| Touch | 48 × 48 minimum target in the redesigned layout, 56 × 56 steppers, 56–64 high primary keys. Keep adjacent hit areas separate. |
| Housing | One continuous panel per region. Blend the top 15% from rail to panel. Use a 1-unit quiet divider inside. |
| Key | Vertical gradient from key light to key, 1-unit edge, top glint at 12% white and 2-unit dark lower lip. Center icon and text as a group. |
| Accent | Use a dark accent well, a 2-unit colored rim and white label. Add one soft halo, 8-unit blur at 22% opacity. Clip spill before it reaches another control. |
| Art | Fade portrait edges into the shell. Keep the silhouette crisp and the backdrop soft. Preserve a dark patch behind each gauge and the unit name. |

Render curves and diagonal strokes with antialiasing. On Tk, reuse the supersampled, downsampled surface cache in [theme.py](../companion/theme.py). Cache static arcs and faces by size, scale, state and palette. Draw values separately. Never stretch a corner radius or bake labels into a background. Android can use rounded drawables and antialiased paths.

### Interaction states

| State | Visible response |
| --- | --- |
| Rest | Neutral key or dark team well, readable edge and label |
| Hover | Lift the face to key light and brighten the rim. Reveal no essential command exclusively on hover. |
| Press | Invert the face gradient, remove the lip and move the contents down 1 unit inside the same bounds. |
| Selected unit | Team-colored inner rim, check mark and matching name in the center. Use the same mark on its Timeline token. |
| Current round | Amber round number, position marker and continuous vertical guide spanning both lanes. Keep unit selection independent. |
| Keyboard focus | 2-unit white outer ring separated by 2 units of shell. Preserve selection and press feedback inside it. |
| Disabled | Flat well, disabled text, no glow or activation. Explain unavailable operations where the reason is ambiguous. |
| Error | Warning icon and specific text beside the affected field. Preserve input and offer a recovery action. |

Selection, focus and the current round can coincide. Draw the round guide beneath the token, selection on the token and focus outside it. A disabled command ignores press and hover. Activation occurs once on release inside the target. A drag cancels the tap. Keep keyboard activation, visible focus, Escape or Back and return focus to the opener after a dialog closes.

Use immediate press feedback, a 120 ms color transition and at most a 180 ms portrait crossfade. Switch the name, values, actions and selection together on the first frame. Reduced motion removes crossfades, travel and pulses. A static frame must communicate every state.

## Match Console blueprint

The reference state is **Operation Azure Fang**, phase 1 of 2, round 01. Blue Squadron leads Red Squadron 07 to 05. Gundam Aerial is selected at 12/16 HP and 3 Energy. Gundam Vidar is in Reserve. These are reference values. Render live names, statuses, legal actions and phase counts from the match.

### Layout at 1600 × 900

```text
┌─────────────────────────────────────────────────────────────────────────┐
│ Hangar   Match Console       Operation Azure Fang      Undo  History  ☰ │
│                            ‹ Phase 1 of 2   Round 01 ›      Roll D10s   │
├──────────────────┬───────────────────────────────────┬──────────────────┤
│ Blue Squadron 07 │                                   │ Red Squadron  05 │
│ Actions          │   HP         SUIT ART     Energy  │ Actions          │
│                  │  12/16           ▲          3     │                  │
│ ✓ Aerial         │   −  +      Gundam Aerial  −  +   │ Char’s Zaku II   │
│   Guncannon      │                Deployed           │ Darilbalde       │
│   Wing Zero      │    Upgrades · Conditions · RWS    │ Vidar     Deploy │
│                  │ Service Bay  View Card  Attack …  │                  │
├──────────────────┴───────────────────────────────────┴──────────────────┤
│ Timeline        01  02  03  04  05  06  07  08  09  10    Other Phases  │
│ Blue Squadron    Aerial · Guncannon · Wing Zero                         │
│ Red Squadron     Vidar  · Zaku II   · Darilbalde                        │
└─────────────────────────────────────────────────────────────────────────┘
```

Use a 12-unit outer margin and 12-unit gutters. The diagram shows reading order. These dimensions govern the layout.

| Region | Origin x, y | Width × height |
| --- | --- | --- |
| Header | 12, 12 | 1576 × 76 |
| Player 1 wing | 12, 100 | 384 × 512 |
| Selected unit | 408, 100 | 784 × 512 |
| Player 2 wing | 1204, 100 | 384 × 512 |
| Timeline | 12, 624 | 1576 × 264 |

**Header.** Keep Hangar and the current workspace at left, mission and phase/round stepper centered, Undo, VP History, Roll D10s and Menu at right. Tapping the round opens Jump. Keep autosave feedback visible. Menu exposes all four workspaces, Fullscreen on Windows, New Match and Finish Match. Separate the last two from ordinary navigation and keep existing confirmations. Show a neutral match title when no scenario is set.

**Player wings.** Keep the player identity, VP total and team-tinted Actions key pinned. The VP total still opens manual adjustment. Replace the study's ambiguous “+ Score” label with **Actions** in the cockpit layout. Tapping it opens a player-named sheet containing Dash, Energize, Garrison Defeat, Garrison Rescue, Unit Defeat and Scenario Goal. Preserve the current eligibility checks and target pickers. Opening a sheet changes nothing. Keep the current six direct keys in the surface-only pass.

**Hangar rows.** Use three visible rows around 104 high beneath each wing header. Additional units scroll independently. The whole row selects the unit. Its embedded Deploy key is a separate target and consumes the tap. Use a portrait at the outer edge, then slot, name, deployment state, HP, Energy and compact status indicators. Show Reserve in text with subdued artwork. Never dim the Deploy label. A disabled carrier remains identifiable. Preserve the scroll position of the opposite wing.

**Selected unit.** Reserve the top 360 units for the suit, flanking instruments, name and state. Allocate the remaining 152 to a stable status strip and action row with room for focus rings. Frame the head and shoulders centrally, keep the face clear of the gauges and bias the background toward deep navy. Prefer an approved transparent portrait when available. Otherwise use a clean crop of existing unit art, then a neutral silhouette with the unit name and ID. Never enlarge a tiny Timeline thumbnail or stretch the full printed card into a portrait.

- **HP on the left.** Use a cyan 110° arc centered on the left side of the portrait, about 180 units in radius with a 14-unit band. Fill from the bottom by current HP divided by current maximum HP. Use 12 equal visual divisions with partial fill. At 12/16 exactly three quarters of the sweep is lit.
- **Energy on the right.** Mirror the geometry in orange. Use five major divisions in line with the touch meter. At 3, illuminate three. At 7, illuminate all five and show the actual total **7**, with an overflow marker. Five is a display span. The model accepts higher values.
- **Steppers.** Put a − and + immediately below each number. Label their accessible actions with the unit, resource and direction. Derive availability from existing validation. Do not let taps on artwork or the arc change a value.
- **Status strip.** Keep Strength, Speed, Shields, Disarm, Slow and Fracture available with counts or explicit on/off states. Preserve current tap behavior. Reserve the same space for remote system information when swapping units. Expose individual Shield and scheduling edits in Service Bay.
- **Action row.** Use four stable positions for Service Bay, View Card, Attack and the context-dependent remote system action. Keep the last position quiet when absent. Preserve remote deployment, readouts and inspection. View Card must open the complete published card with its original rim and proportions. Preserve the existing interactive stat regions in the card experience and a direct Attack entry point. A suspended roll must be resumable.
- **Empty selection.** Show “Select a unit” in the center, suppress gauges and disable unit-specific commands. Keep both Hangars usable.

**Timeline.** Pin team labels on the left. Fit ten equal round columns at reference width with a single numbered ruler, separate player lanes and an Other Phases key in the header. Give tokens a portrait, slot number and short name. Use a count and a stack picker for crowded cells. Empty slots are recessed and quiet. Moving a unit never changes the current-round cursor. Preserve same-lane drag, scrolling, later phases and exact round and stack placement in Service Bay.

### Smaller and larger screens

| Available layout | Adaptation |
| --- | --- |
| 1920 × 1080 and larger | Give space to portraits, names and visible roster rows. Keep the instrument labels close to their controls. |
| 1600 × 900 | Use the reference grid and all ten rounds. |
| 1366 × 768 and 1366 × 688 | Reduce margins to 8 and wing widths toward 25% each. Shrink artwork first. Move utilities into Menu as needed. Use paired linear meters when the arcs would cross the face or labels. |
| 1020 × 595 or high-density fallback | Keep both scores, roster columns and two lanes. Use compact readouts, a two-row command grid, independent roster scrolling and a shared horizontal round scroller with pinned team labels. Keep the current round in view on entry. |
| Landscape Android | Measure the usable area in dp. Choose by available space, retain 48 dp targets, respect safe insets, system text scaling, Back and the system keyboard. |

Use the most spacious arrangement that fits measured content. Shorten a name only after protecting the slot and distinguishing suffix. Make the full name available on selection or inspection. Scroll the contents of a short dialog between a fixed title and reachable actions. No screen should require hovering, a precision drag or shrinking the whole interface to fit.

## Carry the livery across Hangar

Reuse the same material, typography, spacing, state and interaction rules. The twin arcs belong to the selected suit. Give every other screen one focal element suited to its task.

| Surface | Focal element and controls | Preserve |
| --- | --- | --- |
| Mission Sortie | Large selected card between squad lists. Use team wells for roster slots, a visible insertion marker and one amber launch action. | Player names, optional scenario, drag and reorder, printed variants and duplicate rules |
| Battlefield and editor | Put the map on a quiet navy surround. Use the rail for briefing and legend. Keep the inspector outside the board. | [Terrain palette rules](../DESIGN.MD), exact swatches, elevations, stars, tokens, hex boundaries and selection cues |
| Service Bay | Name the unit and player in the header. Group vitals, upgrades, Shields, conditions and scheduling. Pin Cancel and Save. | Staged edits, one transaction on Save, no changes on Cancel, precise stack placement |
| Tactics | Keep search and filters above a recessed fan area. Focus light belongs on the inspected card's surround. | Search by printed name or number, touch scrolling, draw, inspection and original off-white rims |
| Dice and result dialogs | Put the acting unit and target above the tray. Use selected rims plus check marks on chosen dice. Pin the current primary action. | Existing declaration, reroll, preview, resume and Undo semantics |
| VP History and match end | Align numbers in a fixed column. Pair team emblems with names. Show the outcome and tiebreaker clearly. | Manual corrections, last-to-act decision, finish flow and replacement confirmation |
| Fields, keyboard and feedback | Recess fields, keep the active label visible and place validation beside it. Reserve a steady save-status area in the shell. | Windows touch keyboard, native Android input, local save state and conflict recovery |

## Implementation map for a future fork

Start with an opt-in theme at startup. Keep the current theme as a baseline. Resolve colors and font roles before constructing widgets or cached artwork. Store the visual preference separately from match data. No migration of player saves, match snapshots, card identifiers or asset filenames is needed for this design.

| Layer | Windows | Android equivalents |
| --- | --- | --- |
| Palette, fonts, keys and shell | [theme.py](../companion/theme.py), [workspace.py](../companion/workspace.py) | `ConsoleSkin`, `TabletDisplay`, `ConsoleMenus` |
| Layout, navigation and scoring | [ui.py](../companion/ui.py), [touch_scores_panel.py](../companion/touch_scores_panel.py), [touch_scores.py](../companion/touch_scores.py) | `TabletActivity`, `ConsoleForm`, `HangarReadouts` |
| Portraits, meters, card and Timeline | [touch_cards.py](../companion/touch_cards.py), [board.py](../companion/board.py), [artwork.py](../companion/artwork.py) | `UnitVitals`, `WeaponCardView`, `Timeline`, `TokenSchedule` |
| Editors and interaction | [touch_service.py](../companion/touch_service.py), [touch_actions.py](../companion/touch_actions.py), [touch_keyboard.py](../companion/touch_keyboard.py) | `ServiceBay`, `BayCounter`, `CombatTray`, `UnitChoices` |
| Other workspaces | [touch_sortie.py](../companion/touch_sortie.py), [battlefield.py](../companion/battlefield.py), [tactics.py](../companion/tactics.py) | `Sortie`, `ScenarioDesk`, `TacticsActivity` |

Android classes live in the [tablet source directory](../platforms/android/app/src/main/java/app/hangar/prototype/).

1. **Restyle in place.** Map `BACKGROUND`, `PANEL`, `RAIL`, `CELL` to shell, panel, rail and well. Map `SIDES` and `HANGARS` to team accents and wells. Replace local color literals in player actions and meters too. Re-measure score padding and text widths after removing the stencil face. Keep the current layout, button dimensions, printed preview and direct commands for this comparison.
2. **Try the cockpit layout separately.** Change the composition in the view layer. Keep the existing command handlers, validation and refresh paths. Preserve the bounds used by deployment and card overlays. Compare common actions with the baseline, especially the extra tap to open Actions. If it slows play, expose the direct keys in the wing.
3. **Extend and verify.** Apply shared components to the other workspaces, then Android. Reuse local assets and retain icon and font notices. Keep private studies out of packages. Leave game rules, storage, conflict handling and the 20-edit Undo limit intact.

### Review checklist

Use the same temporary match on each visual pass. Compare screenshots at the sizes above, then try the touch tasks on the 15-inch display at normal viewing distance.

- [ ] At a glance, identify the selected unit, both VP totals, phase, round and next activations. Repeat in grayscale.
- [ ] Switch between players, duplicate units and units with or without remote systems. The four action positions, scores and Timeline stay fixed.
- [ ] Test a long player name, a three-digit score, Energy 7, a five-unit Hangar, a full stack, a disabled carrier, missing art and a completed match.
- [ ] Exercise all six player actions, manual VP adjustment, deployment, changes to HP and Energy, status edits, card inspection and a suspended roll. Check Undo after reopening.
- [ ] Move a token by drag and through Service Bay. Cancel a staged edit. Check the last-to-act tiebreaker, replacement prompt and a save conflict.
- [ ] Verify focus order, Escape or Back, fullscreen, text entry, reduced motion, 125% and 150% scaling, and touch-only operation. Check that no label, focus ring or hit region clips.
- [ ] Use the existing [touch resolution](../tests/test_touch_resolutions.py), [console refresh](../tests/test_console_refresh.py) and [Android session](../tests/test_android_session.py) checks as starting points. Add coverage for the new composition while retaining baseline checks. Follow [development instructions](DEVELOPMENT.md) for the full suite.

**Acceptance test.** A player can select a suit, change HP, inspect its original card and schedule its next activation while the other player can still locate their own score and roster when the console returns. The design should remain understandable with all decorative lighting disabled.
