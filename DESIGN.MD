# Gundam Assemble Hangar design

The application is a maintenance console for mobile suits. Preserve the current Mission Sortie, Match Console, Service Bay and Tactics behavior while moving toward a browser interface. Retired planning studies and alternate logos are no longer runtime or repository assets; their original versions remain in Git history.

Use the live palette in `companion/theme.py` with graphite background `#151A1C`, recessed panels `#242B2D`, cream ink `#F2EDE0`, amber actions `#FFB762`, teal Player 1 and salmon Player 2. Chakra Petch Bold supplies headings and Saira Stencil One supplies Timeline slot numbers. Font and icon license notices accompany their assets.

Both Match Console VP totals use the Graphite Bridge readout. Set bright amber strokes with a warm orange halo inside a near-black recessed window. Keep the surrounding player colors and existing touch targets. Show at least two digits and fit the entire signed total inside the same window. Keep the stroke shapes aligned between `companion/vp_display.py` and Android's `VictoryPoints.java`.

The selected Unit Card sits in a near-black recess (`#1B1A19`) inside a lightly textured warm charcoal surround (`#2E2B28`). Keep the brown tint subtle, with muted bronze on the beveled edges and dark rails (`#272523`). Use ivory keycaps with dark legends for the counters and standard actions. Reserve amber for Service Bay and the RWS shortcut. A lit upper edge and a deep lower bevel give each key its height. Pressed keys sit lower, and disabled keys use muted brown. Keep this finish local to the center panel, preserve the card artwork and keep every control's hit area independent of its bevel. See `companion/card_panel.py` and Android's `CardPanel.java`.

Use exact opaque swatches from [Pineapple 32](Images/palette_pineapple-32-32x.png) by default when creating Battlefield environment palettes for future releases. The terrain fills, legend swatches, hex dividers, and selection outline draw from this set. Give Ground Level, Height 1, and Height 2 distinct, readable shades.

Keep one clear housing per major panel, readable labels, a visible current phase/round, and independent player lanes. Retain keyboard access, visible focus, meaningful disabled states, accessible non-color cues, and cancel paths. Mission Sortie supports catalog inspection and squad assembly; Match Console exposes timeline, scoring, statuses, reserve/deployment, defeat and undo; Service Bay commits edits as one transaction. Tactics preserves search by printed name or number and card inspection.

Card art remains authoritative to its published original. Preserve transparent corners and the off-white preview/fan rim; crop Hangar portraits to bleed. The authoring and publication pipeline is specified in AGENTS.md. Use content-hashed, appropriately sized raster derivatives in the application, with editable SVG masters retained separately.

Validate match and undo parity, duplicate-unit rules, RWS actions and saved-match compatibility before a browser migration. Exercise minimum-size layouts, high DPI, overflow stacks, keyboard navigation, long labels, missing images and revision conflicts. Use a separate save database for smoke testing. The web interface is a later task; the existing Tk application remains the functional reference.

Space Ground Level uses a sparse, static board-wide star field in Pineapple 32 shades. Keep its fixed seed and board-relative positions stable across resizing, scenario loading, and terrain edits. Stars appear only on Space ground, below special-terrain decals, grid lines, and gameplay tokens; do not repeat a texture per hex or animate the points. The three elevation fill colors remain unchanged.

The primary Windows Match Console touch-layout target is 1600×900 on a 15-inch screen. Preserve existing button dimensions and panel ratios during surface styling. Both mirrored player action grids use the Unit Card's raised ivory keycaps with dark uppercase legends. Keep teal and salmon on the surrounding player panels. Allow two centered lines for longer actions and keep the legends clear of the lower bevel.

Keep rounded corners transparent through the final draw. Workspace bezels show the aligned grid and gradient underneath. Nested controls show their parent surface in every state, including hover, press and disabled. Inset or clip child artwork and texture layers to the inside of the bevel.

The Timeline uses a smooth graphite well under an ivory measuring strip. Align ten graduations per round with the lane boundaries and frame the current round in amber across both lanes. Preserve the unit tokens, stack controls and drop targets. Use smooth teal and rust-red enamel on both sets of player nameplates, with a small domed brass rivet inside each corner. Leave room for wrapped names. Keep grain off the nameplates, ruler and Timeline surround.
