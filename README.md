# Gundam Assemble Hangar

An unofficial, offline companion for playing **Gundam Assemble with physical miniatures**. Share one Windows PC or Android tablet at the table to build squads, track activations and Victory Points (VP), and roll attacks. Use the miniatures and map to check movement, range, and line of sight.

**[Download v1.4.0](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/tag/v1.4.0)** · [Install and update](#install-and-play) · [Play a match](#playing-a-match) · [Resolve an attack](#attacks-and-actions) · [Build from source](docs/DEVELOPMENT.md)

![Windows Match Console in round 4. Blue leads 7–5, Gundam and Zeong share the active round, and Gundam’s card is selected.](docs/screenshots/match-console.png)

**New in v1.4.0** — The Graphite Bridge redesign of the Match Console pairs amber VP displays with raised action keys and a graduated Timeline. DX01 adds **12 starting units**, **Zeong Head** as an alternate form, and **36 Tactics Cards**. Hangar now handles multi-target attacks, repairs, and more printed abilities. See the [DX01 unit guide](docs/DX01_RULES_REVIEW.md) and [Tactics notes](docs/DX01_TACTICS_REVIEW.md).

## Install and play

| Download | Best for | How to start |
| --- | --- | --- |
| [Windows x64 standalone](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/download/v1.4.0/Gundam-Assemble-Hangar-v1.4.0-Windows-x64-Standalone.zip) | Playing directly on a PC or laptop | Extract the ZIP and open `Gundam Assemble Hangar/Gundam Assemble Hangar.exe`. |
| [Windows x64 full station](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/download/v1.4.0/Gundam-Assemble-Hangar-v1.4.0-Windows-x64.zip) | A dedicated table with a fullscreen launcher, December rulebook, play guide, and demo scenario | Extract the ZIP, open `Gundam-Station/Launcher/Hangar.Launcher.exe`, and choose **Enter Hangar**. |
| [Android APK](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/download/v1.4.0/Gundam-Assemble-Hangar-v1.4.0-Android.apk) | A landscape tablet running Android 7.0 or later on ARM64 or x86-64 | Open the APK on the tablet. If prompted, allow installation from the browser or file manager you used. |

[Release notes](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/tag/v1.4.0) · [SHA-256 checksums](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/download/v1.4.0/SHA256SUMS.txt)

### Windows

Keep the extracted folder together. Click either screw in the top bar to toggle fullscreen. **Esc** restores windowed mode. In the full station, closing Hangar returns you to the launcher. Choose **Maintenance → Return to desktop** to exit.

**Keep your save when updating.** Standalone and station installations use separate saves.

- **Standalone** stores the match in `%LOCALAPPDATA%\Gundam Assemble Companion`. Extract the new version into a fresh folder and run it under the same Windows account.
- **Full station** stores the match in `Gundam-Station/Data`. Close both programs, back up the entire `Data` folder, extract the new station into a fresh folder, and copy `Data` into it. Start the game through the launcher to use that save. See the [station guide](launcher/station/README.txt) for optional startup at sign-in.

### Android

Install v1.4.0 over the official v1.3.1 app to keep your match and custom scenarios. **Uninstalling removes local data.** Earlier development builds may have a different signing key and reject an in-place update. Windows and Android saves are separate.

![Android Match Console in landscape with Zeong selected, two units stacked in round 3, and the Dice tray button along the bottom.](docs/screenshots/android-match-console.png)

## Playing a match

1. **Build your squads in Mission Sortie.** Enter both names, choose an optional scenario and the number of phases, then add units by name or card number. On Windows, drag cards into a squad and reorder them. On Android, use **Add unit to Blue** or **Add unit to Red**. Only cards marked **Mass Produced** can appear more than once in the same squad.
2. **Start the match.** Open [Battlefield](#battlefield-and-custom-scenarios) to read the mission briefing and set up the physical map.
3. **Follow the Timeline.** The amber frame marks the current round across both players’ lanes. Deploy a unit when it activates. Drag its token within its lane to reschedule it, scroll a crowded stack, or open **Other Phases** to find units outside the current phase.
4. **Record actions and scores.** Use the action keys beside the acting player’s score. Tap the VP display for a manual adjustment and **VP History** to review awards. At **Finish Match**, the higher total wins. If tied, select the player who acted last.

Hangar autosaves match edits and keeps up to 20 **Undo** entries across restarts. Starting a replacement match asks for confirmation.

![Mission Sortie with the catalog filtered to DX01, Gundam’s full-art card, and two squads ready for Operation Lockdown.](docs/screenshots/mission-sortie.png)

### Unit controls and Service Bay

Select a unit in a Hangar or on the Timeline to bring its card to the center. Use **−** and **+** above the card to adjust HP and Energy. Tap a Strength, Speed, or Shield icon to add an upgrade. The count cycles from eight back to zero. The opposite rail toggles Disarm, Fracture, and Slow.

Open **Service Bay** to set individual Shields, edit a unit’s state, or choose its phase, round, and position in a stack. On Windows, use **Save Unit** to apply edits.

![Service Bay showing Gundam’s HP, Energy, one active Shield, and Timeline position in phase 1, round 4.](docs/screenshots/service-bay.png)

<details>
<summary>Remote Weapon Systems and alternate cards</summary>

Select a deployed unit with a Remote Weapon System (RWS), then choose **Deploy RWS**. Track the system’s HP and defeat separately from the parent unit. On Android, the shortcut changes to **Manage RWS** after deployment.

![Gundam Aerial’s enlarged card with BIT Stave in supply and the Deploy RWS button.](docs/screenshots/remote-weapons.png)

On Windows, open Zeong’s **View Card** and choose **Zeong Head** to inspect its alternate form without changing the match.

</details>

## Attacks and actions

1. Tap a weapon’s stat strip or **Attack** on a deployed unit. Choose an enemy unit or Garrison. For an area attack, select every eligible target in the printed pattern.
2. **Check the dice pool before adding modifiers.** Hangar includes upgrades and applicable printed bonuses. In the example below, Gundam’s Hyper Bazooka rolls **11 D10s**. Its 7 Strength gets +1 from an upgrade and +3 because Zeong is worth 9 VP.
3. Choose **Declare & Roll** to pay the weapon’s Timeline (TL) cost once. Select individual dice to reroll, then resolve any prompted effects.
4. Review damage and choose **Apply Damage** for one target or **Apply All** for a group. One **Undo** reverses the entire attack.

| Gundam targeting Zeong | Guntank targeting two units |
| --- | --- |
| ![Hyper Bazooka pool of 11 D10s with the 9+ VP bonus included.](docs/screenshots/attack-bonus.png) | ![Quadruple Bop Missile with Zeong and Rick Dom selected in the attack preview.](docs/screenshots/attack-multi.png) |

**Paused an attack?** Reopen **Attack** to resume a declared roll with its settled dice. Making a different match edit while the tray is closed ends the suspended attack and leaves the TL cost paid. For a free roll, use **Roll D10s** on Windows or **Dice tray** on Android.

<details>
<summary>DX01 modifiers, multi-target attacks, and critical effects</summary>

- **DX01 Guntank** gets +2 Strength when you confirm it is on or adjacent to an Objective. Spend 1 Energy on its Low-Recoil Cannons to reach Range 7 and ignore line of sight. Both Guntank printings support the Quadruple Bop Missile area attack.
- **Zeong** can spend 1 Energy for +2 Strength on the Arm Mega Particle Cannon. The bonus applies once to the roll, even with several targets. For printed area patterns, ignore units and Garrisons when checking line of sight.
- **Oggo’s Saturated Fire** spends 1 Energy when you declare a second target within Range 3. Review terrain Accuracy and damage adjustments for each target.
- **Musai** gets +3 Strength against Carriers. **GM’s Beam Spray Gun** includes +1 Accuracy.
- **Gundam’s Newtype Reflexes** lets you select exactly two dice and spend 1 Energy to turn them into criticals once per attack. Resolve it before Disarm. Disarm rerolls every hit, including changed dice, and blocks critical effects.
- The tray accounts for Shields, Fracture, critical damage, and Energy gains. DX01 critical effects can trigger even if Shields block all hits. Gundam’s Beam Rifle applies Fracture after damage. Resolve Push on the map.
- On a critical with **GM’s Beam Saber**, choose a target upgrade to destroy if available. **Rick Dom’s Giant Bazooka** prompts for that choice even on a miss. Removing an active Shield can change the damage preview.
- **Wing Zero’s Zero System** treats natural rolls of 7–10 as criticals. The Twin Buster Rifle includes the critical damage bonus.

Players check positioning, movement, and remaining card effects at the table. Track extra attacks and altered TL costs manually.

</details>

### Scoring and deployment

| Action | What Hangar records |
| --- | --- |
| Dash | Advance 2 TL. |
| Energize | Gain 1 Energy and advance 2 TL. |
| Garrison Rescue | Gain 2 VP and advance 2 TL. Counts toward Ball’s repairs. |
| Attack a Garrison | Pay the weapon’s TL. Earn 2 VP if damage defeats the 1-HP target. |
| Garrison Defeat | Record a tabletop defeat for 2 VP. Enter only unpaid TL, which defaults to zero. |
| Unit Defeat | Record a defeat resolved on the table and award the opposing player the unit’s VP. |
| Scenario Goal | Record the VP award you enter. |
| Blocked deployment | If deployment and a legal Advance are both impossible, stay in Reserve, gain 1 Energy, and advance 2 TL. |

<details>
<summary>Defeats, Carriers, and Emergency Escape</summary>

Most defeated units award their printed VP to the opponent, advance 2 TL, and return to Reserve at full HP. They lose statuses and keep Energy and upgrades.

- **DX01 GM and Zaku I** advance only 1 TL on defeat through Basic Model.
- **DX01 Guntank** gains 1 Energy through Fueled whenever it deploys from Reserve. A blocked deployment grants only the Energize reward.
- **Zeong** can spend 1 Energy before defeat to become Zeong Head at 3 HP. It keeps its Timeline position and awards no VP. The Head’s cannon includes +1 Accuracy and adds 2 damage once on a critical. Defeating the Head awards 9 VP and returns Zeong to Reserve through Vengeful Echo.
- **White Base and Musai** award 15 and 12 VP respectively. Hangar removes their Timeline tokens. Leave the disabled Carriers on the map as deployment points.

</details>

### Repairing an ally

Select a deployed **Ball** or **White Base**, tap **Ability**, and choose a damaged ally. Check the distance on the table, then review the HP preview. **Apply Repair** spends 1 Energy without moving the Timeline token. Track the once-per-activation limit at the table.

- **Ball · Emergency Repairs** restores 1 HP per Garrison your side has rescued this match, within Range 3. Use **Garrison Rescue** to record each rescue. Manual VP adjustments do not count.
- **White Base · Battlefield Assistance** restores up to 2 HP within 4 hexes.

Repairs stop at printed HP. **Undo** restores both units’ previous values.

<details>
<summary>See a White Base repair preview</summary>

![White Base spending 1 Energy to restore Gundam Aerial from 13 to 15 HP.](docs/screenshots/ability-repair.png)

</details>

### Damage from abilities

Select the acting unit, tap **Ability**, and choose the printed effect or **Other ability** for manual base damage. Check the trigger and distance on the table. For **Artillery Support**, select every eligible enemy from the same attack. For **Call to Arms**, choose the ally dealing the damage. Musai pays the Energy.

**Judgement of Zeon** adds 1 damage automatically when Zeong or Zeong Head deals it. For another allied Zeon unit, confirm whether it is within four hexes of the deployed Zeong. The preview applies the bonus before active Shields. Ability damage never triggers Fracture or consumes Disarm. One **Undo** reverses the whole action.

## Battlefield and custom scenarios

Choose **Operation Sleeping Leviathan**, **Operation Azure Fang**, **Operation Lockdown**, or **Operation Gravedigger**. Battlefield shows the briefing, terrain legend, and token placements for the selected mission.

![Operation Lockdown with its mission briefing, urban hex map, deployment edges, and terrain legend.](docs/screenshots/battlefield.png)

Choose **New Scenario** to start from scratch or edit a bundled scenario to make a custom copy. Paint elevation and special terrain, place tokens, and write the briefing. Objective flags number themselves in placement order. Choose from Desert, Jungle, Urban, Underwater, and Space palettes.

Save custom scenarios locally or use **Import** and **Export** to share them as JSON files.

## Tactics

Search by card name or number, then select a result to see the full card. Try `DX01-T18` for *Dominion of Zeong*. On Windows, use **Clear** or press **Esc** to return to the card fan. Use your physical deck to track cards in hand and resolve their effects at the table.

![Tactics browser displaying the DX01 card Dominion of Zeong.](docs/screenshots/tactics.png)

## About the project

Hangar is an unofficial fan-made companion and is not affiliated with or endorsed by the owners of Gundam or Gundam Assemble. The [MIT License](LICENSE) applies only to Hangar’s original source code.

Official artwork, card images, rules, scenario text, names, logos, and other game material remain the property of their respective owners and are not covered by Hangar’s MIT license. Including or adapting these materials does not transfer ownership or grant permission to reuse or redistribute them. Third-party software, fonts, and icons retain their own licenses. See the [license and asset notices](NOTICE.md) for details, and the [development guide](docs/DEVELOPMENT.md) for source setup and builds.
