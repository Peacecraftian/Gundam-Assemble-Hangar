# Gundam Assemble Hangar

An unofficial companion for playing **Gundam Assemble with physical miniatures**. Assemble squads, set up the battlefield, track both players' units and Victory Points, and roll attacks together on a laptop, touch PC, or landscape Android tablet. Cards, scenarios, dice, and saves work offline.

**[Download v1.3.1](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/tag/v1.3.1)** · [Windows](#windows) · [Android](#android) · [Playing a match](#playing-a-match) · [Build from source](docs/DEVELOPMENT.md)

![Windows Match Console with mirrored touch action buttons, portrait Timeline tokens, HP and Energy bars, and central Unit Card controls](docs/screenshots/match-console.png)

## Install and play

### Windows

For the smallest install, extract **Gundam-Assemble-Hangar-v1.3.1-Windows-x64-Standalone.zip** and open **Gundam Assemble Hangar/Gundam Assemble Hangar.exe**. Keep the folder together. Standalone saves live in `%LOCALAPPDATA%\Gundam Assemble Companion` separately from station saves.

For the full station, download **Gundam-Assemble-Hangar-v1.3.1-Windows-x64.zip**, choose **Extract All**, and open **Gundam-Station/Launcher/Hangar.Launcher.exe**. Tap **Enter Hangar** to launch fullscreen. The ZIP includes the terminal launcher, game, required runtimes, and three local rules PDFs.

Either header screw toggles Hangar fullscreen. **Esc** restores window mode. Close Hangar to return to the terminal, or use **Maintenance → Return to desktop** to leave the launcher. The included README explains optional startup at Windows sign-in.

Station saves live in **Gundam-Station/Data**. When updating, close both programs, extract the new package into a new folder, and copy your existing **Data** folder into it. Keep the whole station folder together.

### Android

Download **Gundam-Assemble-Hangar-v1.3.1-Android.apk** on your tablet and open it. If Android asks, allow installation from the browser or file manager you used. The APK supports Android 7.0 or later on ARM64 and x86-64 devices and opens in landscape.

Android has Mission Sortie, Battlefield, Match Console, Service Bay, and Tactics browsing. Saves belong to that installation. Keep the app installed to retain your match and custom scenarios when updating. Windows and Android maintain separate local matches.

Earlier development APKs use a different signing key, so installing this release over one may require removing the development app and its local data.

![Android Match Console on the landscape tablet](docs/screenshots/android-match-console.png)

## Playing a match

1. In **Mission Sortie**, enter player names, choose an optional scenario, and assemble both squads from published cards. Full-art variants appear during selection. Drag units into the Windows squads and reorder their slots. Duplicate cards are permitted for Mass Produced units.
2. Open **Battlefield** for the selected scenario's map, mission briefing, terrain and token placements.
3. Return to **Match Console** and deploy units as their activations arrive. Both VP totals, Timeline lanes and Hangars stay visible. Drag Timeline tokens between rounds, use **Other Phases** for later activations, and open **Service Bay** for exact scheduling and stack order.
4. Use the action buttons beside the acting player's VP total. Tap the VP number for a manual adjustment. **VP History** shows recorded awards, and **Finish Match** handles final totals and the last-to-act tiebreaker.

The app autosaves edits and keeps the last 20 Undo entries across restarts. Starting a replacement match asks for confirmation.

![Mission Sortie with full-art unit inspection and both squads](docs/screenshots/mission-sortie.png)

## Built for touch at the table

- Larger, player-colored action buttons and portrait target selectors make units easier to identify.
- HP and Energy bars appear in the Hangars and highlighted card. Use the card header's **− / +** controls for adjustments.
- Tap Strength, Speed, and Shield upgrade icons to increase their counts, cycling back to zero after eight. Status icons toggle Disarm, Fracture, and Slow.
- **Service Bay** provides larger upgrade controls, individual Shield states, and tap choices for Phase, round and stack position.
- Windows text fields open an on-screen keyboard for player names, searches and notes. Android uses its system keyboard.
- Tactics supports touch scrolling and card inspection. On Windows, double-tap the enlarged card artwork to close it.

![Service Bay with Shield tokens, large upgrade controls and Timeline selectors](docs/screenshots/service-bay.png)

## Attacks and actions

Tap a weapon's stat strip or **Attack** and choose an enemy unit or Garrison. Check the dice pool before entering any extra modifiers. **Declare & Roll** pays the printed weapon TL before rolling. Select individual dice for **Reroll Selected**, then review and **Apply Damage**.

**DX01 attack bonuses** are included in the displayed pool or Accuracy field. Gundam’s Hyper Bazooka gets +3 Strength against targets worth 9 VP or more, Musai gets +3 against Carriers, and GM’s Beam Spray Gun gets +1 Accuracy. Switching targets or weapons updates the bonus.

- **Guntank** asks whether it’s on or adjacent to an Objective. Choose **Yes** for +2 Strength on either weapon. Its Low-Recoil Cannons can also spend 1 Energy for Range 7 and ignore line of sight this activation.
- **Zeong** can spend 1 Energy for +2 Strength on its Arm Mega Particle Cannon. This applies once to the whole roll, even with multiple targets.

**Newtype Reflexes** is available after either DX01 Gundam attack roll. Select exactly two dice and tap **Newtype Reflexes · 1 Energy** to set them to criticals once per attack. If Disarm is pending, use Reflexes first. Disarm still rerolls every hit, including the changed dice, and blocks critical effects.

**DX01 critical effects** apply once per attack, even when Shields block every hit. The tray shows automatic Disarm, Slow, Fracture and Energy gains. Gundam’s Beam Rifle applies Fracture after damage. Resolve any Push shown in the tray on the tabletop.

When GM’s Beam Saber scores a critical, choose one of the target’s upgrades to destroy. Rick Dom’s Giant Bazooka requires that choice after rolling, even on a miss or before resolving Disarm. Removing an active Shield changes how much damage gets through. The tray skips the choice if the target has no upgrades.

The damage preview includes printed critical damage bonuses, active Shields and Fracture. Resolve Disarm after other After Attack Roll abilities. Wing Zero's Zero System recognizes natural 7–10 as criticals, and its Twin Buster Rifle adds the appropriate critical damage bonus. Most defeated units award VP, return to Reserve, advance 2 TL, recover HP, and clear statuses while keeping Energy and Upgrades.

- **GM and Zaku I** (DX01) advance only 1 TL on defeat through Basic Model.
- **Guntank** (DX01) gains 1 Energy through Fueled each time it deploys from Reserve, including after defeat. The Hangar and Service Bay both apply it automatically. Blocked deployment leaves it in Reserve and grants only the usual Energize reward.
- **Zeong** can spend 1 Energy before defeat to become Zeong Head at 3 HP. It keeps its Timeline position and gives up no VP. The Head’s cannon includes +1 Accuracy and adds 2 damage once on a critical. Defeating the Head awards 9 VP and returns Zeong to Reserve through Vengeful Echo.
- **White Base and Musai** award 15 and 12 VP respectively. Remove their Timeline tokens and leave the disabled Carriers on the board as deployment points.

Closing the tray preserves the declared attack and settled dice. Reopen **Attack** to resume. One **Undo** reverses the declaration and its results. Making a different match edit while the tray is closed ends the suspended attack with its TL paid.

| Action | What Hangar records |
| --- | --- |
| Dash | Advances the acting unit 2 TL. |
| Energize | Grants 1 Energy and advances the unit 2 TL. |
| Garrison Rescue | Awards 2 VP and advances the rescuer 2 TL. |
| Garrison attack | Uses the weapon's TL and defeats the 1-HP target for 2 VP if damage gets through. |
| Garrison Defeat shortcut | Records a tabletop result. Enter only unpaid TL, defaulting to zero. |
| Scenario Goal | Records the VP award you enter. |
| Blocked deployment | Grants 1 Energy and advances 2 TL while staying in Reserve, when both deployment and a legal Advance are impossible. |

![Garrison Defeat animation above the highlighted Unit Card](docs/screenshots/garrison-defeat.png)

### Repairing an ally

Select a deployed **Ball** or **White Base** and tap **Ability**. Check the range on the table, choose a damaged ally and review the HP preview. **Apply Repair** spends 1 Energy without moving the Timeline token. Each Command is usable once per activation. Players track that limit at the table.

- **Ball · Emergency Repairs** restores 1 HP per Garrison your side has rescued this match, within Range 3. Use **Garrison Rescue** to record each rescue. Manual VP edits do not count.
- **White Base · Battlefield Assistance** restores 2 HP within 4 hexes.

Repairs stop at printed HP. **Undo** restores the ally’s HP and the acting unit’s Energy together.

### Damage from abilities

Select the deployed unit using the ability and tap **Ability** beside **Attack**. Choose the printed effect or use **Other ability** to enter base damage. Check the trigger and distance on the tabletop. For **Artillery Support**, select every eligible enemy from the same attack before applying damage once. For **Call to Arms**, pick the ally dealing the damage first. Musai pays the Energy.

**Judgement of Zeon** adds 1 damage automatically when Zeong or Zeong Head deals it. For another allied Zeon unit, confirm whether it’s within four hexes of the deployed Zeong. The preview applies the bonus before active Shields. Ability damage never triggers Fracture or consumes Disarm. **Undo** reverses the whole action, including any defeat and printed Energy cost.

### Attacking several enemies

Both Guntank printings support the **Quadruple Bop Missile** area attack. Zeong uses the **Arm Mega Particle Cannon**. Place the printed pattern on the table and tap every eligible enemy portrait in it. Ignore units and Garrisons when checking line of sight for the pattern. Oggo’s **Saturated Fire** spends 1 Energy when you declare a second target within Range 3.

**Declare & Roll** pays the weapon TL once. Enter shared ability modifiers on the attack screen. After rerolls, review each target’s terrain Accuracy and damage adjustment. **Apply All** resolves the group together, including Shields, Fracture, defeat and Emergency Escape. One **Undo** reverses the whole attack.

Players judge range, line of sight, terrain, movement and other card effects at the table. Extra attacks and altered TL costs require manual bookkeeping. **Roll D10s** provides a free dice tray. Remote Weapon Systems have their own deployment, HP and defeat controls.

![Detailed Unit Card with Deploy RWS, Attack and Close controls](docs/screenshots/remote-weapons.png)

## Battlefield and custom scenarios

The bundled scenarios are **Operation Sleeping Leviathan**, **Operation Azure Fang**, **Operation Lockdown**, and **Operation Gravedigger**. The selected scenario reopens with your match.

![Battlefield with the mission briefing, terrain legends and token placements](docs/screenshots/battlefield.png)

Choose **New Scenario** or **Edit Mode** to paint elevation and Special Terrain, place tokens, and write the briefing. Terrain brushes support strokes with Undo and Redo. Water, Impassable Terrain, Debris Fields and Minovsky Particles sit above elevation, with their rules available when inspecting a hex. Objective flags number themselves in placement order.

Five palettes include Desert, Jungle, Urban, Underwater and Space, with sparse stars on Space ground tiles. Save custom scenarios locally or use **Import / Export** to share their JSON files. Editing an official scenario creates a custom copy.

## Tactics

Search published Tactics Cards by name or card number and open a readable full-card view. Use physical decks and resolve card effects at the table.

![Tactics browser and enlarged published card](docs/screenshots/tactics.png)

## About the project

Hangar is an unofficial fan-made companion and is not affiliated with or endorsed by the owners of Gundam or Gundam Assemble. The [MIT License](LICENSE) applies only to Hangar’s original source code.

Official artwork, card images, rules, scenario text, names, logos, and other game material remain the property of their respective owners and are not covered by Hangar’s MIT license. Including or adapting these materials does not transfer ownership or grant permission to reuse or redistribute them. Third-party software, fonts, and icons retain their own licenses. See the [license and asset notices](NOTICE.md) for details, and the [development guide](docs/DEVELOPMENT.md) for source setup and builds.
