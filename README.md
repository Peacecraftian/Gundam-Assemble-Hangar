# Gundam Assemble Hangar

An unofficial, offline companion for **Gundam Assemble**. Share one Windows PC or Android tablet to build squads, track turns, roll attacks, and score Victory Points (VP). Use your miniatures and hex map for movement, range, and line of sight.

**[Download the latest release](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/latest)** · [Play a match](#play-a-match) · [New in v1.4.2](#new-in-v142)

![Windows Match Console with Gundam active in round 4 and Blue leading 7–5.](docs/screenshots/match-console.webp)

## Install v1.4.2

| Download | Get started |
| --- | --- |
| [Windows x64 standalone](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/download/v1.4.2/Gundam-Assemble-Hangar-v1.4.2-Windows-x64-Standalone.zip) | Extract the ZIP, keep the folder together, and run `Gundam Assemble Hangar.exe`. |
| [Windows x64 Full Station](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/download/v1.4.2/Gundam-Assemble-Hangar-v1.4.2-Windows-x64.zip) | Includes the launcher, rulebook, play guide, and demo scenario. Extract the ZIP, run `Gundam-Station/Launcher/Hangar.Launcher.exe`, and choose **Enter Hangar**. |
| [Android tablet](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/download/v1.4.2/Gundam-Assemble-Hangar-v1.4.2-Android.apk) | Install the APK on Android 7.0 or later (ARM64 or x86-64). Play in landscape. |

**Updating?** Install the Android APK over the existing app to keep your save. For the full station, close Hangar and the launcher. Extract the new ZIP into a fresh folder, copy your old `Gundam-Station/Data` folder into the new `Gundam-Station` folder, and start the launcher there.

## Play a match

1. **Mission Sortie** — Name both players, choose a scenario and phase count, then search by unit name or card number. Try `DX01` to see the full set. Add units to each squad and tap **Start Match**.
2. **Battlefield** — Follow the briefing to set up the board. Use the map key to place terrain, tokens, and objectives. You can also create and share custom scenarios.
3. **Match Console** — Follow the highlighted round on the Timeline. Select a unit to deploy it or inspect its card. Drag its token to reschedule it.
4. **Attack** — Choose a weapon and target, check the dice pool, then tap **Declare & Roll**. Review the result before applying damage. Open **Service Bay** to adjust HP, Energy, Shields, and status effects.
5. **Scoring** — Record defeats and scenario goals with the buttons beside each player’s score. Tap the score to correct it or open **VP History** to review awards. Choose **Finish Match** to see the result.

Open **Tactics** anytime to look up a card by name or number. Tap the preview to read the full card.

Hangar saves locally. **Undo** can reverse the last 20 edits, even after a restart.

| Mission Sortie | Battlefield |
| --- | --- |
| ![Two squads and Gundam’s full card in Mission Sortie.](docs/screenshots/mission-sortie.webp) | ![Operation Lockdown with objective 1 selected at H07.](docs/screenshots/battlefield.webp) |
| **Service Bay** | **Android Match Console** |
| ![Gundam’s remaining HP, active Shield, and Timeline position.](docs/screenshots/service-bay.webp) | ![Both squads and the Timeline on an Android tablet.](docs/screenshots/android-match-console.webp) |

## New in v1.4.2

**Operation Shattered Vortex** — Choose this scenario in Mission Sortie. Tap the red Round 5 or blue Round 10 marker on the Timeline to check the current phase’s pulse. Resolve effects, immunity and Data Cores at the table, then record points with **Scenario Goal**.

**Custom objectives** — Open **Battlefield → Edit Mode** to place up to five numbered objectives and set their VP values.

**Station maintenance** — If the launcher starts twice at sign-in, open `Setup\CleanStationStartup.cmd` in the extracted Full Station folder and review the matches. [See how to back up and clear duplicate startup entries](launcher/station/README.txt).

## Optional play aids

**Assisted activations are optional.** Tap **Activate** on a deployed unit to track once-per-activation abilities and see relevant reminders. Tap **Activate** on the next unit to switch, or **End activation** to resume manual play. See the [original](docs/ORIGINAL_UNIT_RULES_REVIEW.md) and [DX01](docs/DX01_RULES_REVIEW.md) Unit Card guides for supported abilities.

**[Tactics decks](docs/DX01_TACTICS_REVIEW.md#deck-and-activation-tracking)** — Select a player and choose **Eligible** to see cards their squad can use. For a two-phase match, add nine different cards, tap **Lock deck**, then draw three at setup and three more at the start of phase two. Hide your hand before passing the tablet.

![Zeong qualifies Red Squadron for Dominion of Zeong, with two deck slots still open.](docs/screenshots/tactics.webp)

---

[Release notes](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/tag/v1.4.2) · [Checksums](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/download/v1.4.2/SHA256SUMS.txt) · [Build from source](docs/DEVELOPMENT.md) · [Licenses and notices](NOTICE.md)

Hangar is an independent fan project. The rights holders have no affiliation with Hangar and do not endorse it. The [MIT License](LICENSE) covers Hangar’s original code only. Game artwork, rules, names, and other third-party materials belong to their respective owners.
