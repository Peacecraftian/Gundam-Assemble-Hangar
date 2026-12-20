# Original Unit Cards and rules automation

Reviewed December 13, 2026 against the repository’s [English Unit Cards](../authoring/cards/Unit%20Cards/) and [Official Core Rulebook v1.3, December 11](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf). This review covers the 15 starting cards from ST01, PA01, EX01 and EX02, their 29 weapon profiles and three Remote Weapon Systems (RWS). See the [DX01 review](DX01_RULES_REVIEW.md) for later printings. See [assisted actions](#assisted-actions-in-the-current-build) for instructions and [next automation priorities](#next-automation-priorities) for future proposals.

## Assisted activation tracking

In [Hangar v1.4.2](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/tag/v1.4.2) for Windows and Android, the Match Console starts in manual play. You can leave **Activate** untouched for the entire match.

1. Select a deployed unit and tap **Activate** in the Timeline header. Hangar refreshes that unit’s spent Shields and starts a fresh list of used Commands. An amber marker identifies the active unit.
2. Play movement and positioning on the table. Use **Ability** for supported Commands. Hangar spends the listed Energy once and includes temporary bonuses in subsequent attack previews and rolls. Check printed prerequisites such as Objective control before choosing a Command.
3. Inspect any other card freely. Tap the amber **ACTIVE** text to return to the acting unit. Changing rounds or moving a Timeline token leaves the activation in progress.
4. When another unit takes over, select it and tap **Activate**. This single tap ends the previous activation and starts the next one. For manual play, select the active unit and tap **End activation**. Finish or undo any pending attack first.

The active unit, Commands and bonuses survive a save and resume. **Undo** reverses a handoff, including the Shield refresh. Defeat or a return to Reserve ends the active unit’s turn. Emergency Escape keeps the activation in progress.

For example, activate Wing Zero and choose **Ability → Full Power**. Both weapons gain 3 Strength for 1 Energy total. Inspecting the defender or making another attack preserves the bonus. Activating the next unit clears it.

## Assisted actions in the current build

Start with **Activate**. Assistance follows the active slot, even when you inspect another card. Leave tracking off to play manually. No extra prompt appears at the start or end of an activation.

| Action | How to use it | Extra input |
| --- | --- | --- |
| Dash, Energize, Garrison Rescue and Garrison Defeat | The eligible active unit is preselected. Choose a different actor if needed. Unit Defeat still asks for the defeated target. | None |
| Gundam ST01-U01 · Escape from Side 7 | Choose **Rescue + 1 Energy** to save the reward with the 2 VP and 2 TL rescue. Choose **Record Rescue** to decline. | None |
| Torohachi EX01-U02 · Supply | Choose **Rescue + 1 Shield** for a new active Shield. Spent Shields stay face down. The option disappears at the app’s upgrade limit. **Record Rescue** still works. | None |
| Torohachi EX01-U02 · Rescue Maneuver | In **Garrison Rescue**, check **Rescue Maneuver** for a Garrison within Range 3 and line of sight. Confirm with **Record Maneuver** or **Rescue + 1 Shield**. Both choices award 2 VP and spend 1 Energy at TL 0. | One tap |
| Guntank PA01-U03 · Crowd Control | When two or more enemies take damage, choose **Apply + Draw 1** in **Review Targets** to draw privately into your Tactics hand. | None |
| Guncannon PA01-U02 · Stunning Shot | Choose **Apply + Stunning Shot** when resolving damage. Spend 1 Energy total to move all eligible target tokens forward one Timeline space, even on a miss. | None |
| Epyon ST01-U05 · No Escape | Select an enemy unit. Check sight and Range 2 on the table. Choose **No Escape** for 1 Energy to apply Slow before the attack. Exploit Weakness appears in the dice preview. | One tap |
| Darilbalde EX02-U03 · Sundering Strike | Select an adjacent enemy unit in sight. Choose **Sundering Strike** for 1 Energy to apply Fracture before the attack. | One tap |
| Barbatos ST01-U03 · Annihilate | After resolving Tail Blade this activation, including a miss, choose Rex Claws and **Annihilate · 1 Energy · TL 0**. Usable once this activation. | None beyond declaring the attack |
| Vidar ST01-U06 · Handguns | After resolving a critical attack, tap **Repeat** to reopen Handguns, check the target and confirm **Repeat · TL 0**. | One tap to open the attack |
| Aerial EX02-U01 · Beam Sabers | The same **Repeat** control reopens Beam Sabers after a critical. A critical on the additional attack cannot create another repeat. | One tap to open the attack |

**Resolving attacks.** The usual **Apply Damage** or **Apply All** button declines the Response. Hangar checks final damage after Shields and adjustments. A damaged Garrison counts for Crowd Control. A fully blocked target does not. The [extra draw](../companion/decks.py) requires a locked deck with cards remaining and no outstanding scheduled draw. If a scheduled draw is due, take it in Tactics and then use **Effect draw +1**. With a physical deck, follow the reminder and draw at the table.

**Moving tokens.** Stunning Shot applies after defeat or Emergency Escape. A defeated unit in Reserve still has a Timeline token and receives the additional space after its defeat penalty. Disabled Carriers and Garrisons have no token. Both Responses are limited to once per attack and unavailable when an opposing Unicorn blocks Responses.

**Rescuing a Garrison.** Rescue Maneuver is a once-per-activation Command. Leaving it unchecked preserves the adjacent, 2 TL rescue. Both paths count toward Frenzied Charge and Emergency Repairs. Undo restores the rescue, Supply, costs and Command availability together.

**Choosing a target.** Switching enemies clears the status choice. To apply Slow or Fracture independently of an attack, open **Ability**, choose the Command and tap its target. The standalone and attack options share one use per activation.

**Choosing an attack cost.** When the form offers a TL 0 attack, **Roll** shows the printed TL for a regular attack. Use the named TL 0 button for the additional attack. Hangar leaves the token in its current stack position. Take the repeat immediately, before taking another action. You can inspect a unit or resume a saved match without losing the opportunity. Disarm prevents a repeat. Shields that block all damage do not.

**Example.** Epyon has 1 Energy and a player selects a healthy, unmarked enemy for Beam Sword. The player checks Range 2 and sight on the board and taps **No Escape**. The pool preview goes from 7 to 9 dice before upgrades. Confirming spends 1 Energy and applies Slow before the attack starts. Cancelling the preview leaves both units unchanged. A target already affected by Disarm still gives only +2 Strength in total.

## What to do during play

1. **Declare the attack.** Check range, line of sight and the printed pattern on the table. Select every eligible target the picker supports. Check the displayed Strength total before adding a manual modifier. The app already includes the damage thresholds for Barbatos, the status bonus for Epyon and the Speed bonus for Delta Plus.
2. **Finish responses and rerolls.** When Disarm applies, resolve it before critical effects. It blocks critical effects for this attack even if the new roll contains critical faces. Printed after-roll effects such as deactivating Shields still apply.
3. **Resolve the critical.** For Vulcan Guns and Beak Foot, use **Roll 2 extra dice** on Windows or **Resolve damage** on Android after finishing rerolls. This locks the roll and Accuracy. Check the two saved faces and their additional hits before applying damage. They cannot trigger another pair of dice. On Android, tap **Resolve damage** again to review the total.
4. **Apply damage once.** For several targets, use one shared roll and review each terrain and damage adjustment separately. Old Fracture can add 3 before Shields. New Fracture lands after the attack on a surviving unit, including a unit that escaped. Ordinary defeat clears statuses. A critical can still have an effect when Shields prevent all damage.

These timings follow [attack order and shared rolls, pp. 25–29](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=26), [abilities, pp. 30–33](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=30), [statuses, pp. 35–36](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=36) and [upgrades, pp. 38–39](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=38).

## Coverage by printing

The middle column describes automatic effects in a declared attack. **Ability** denotes a separate action the player initiates. The last column includes both table decisions and effects the app still needs help recording. A reminder in the tray never moves a miniature, spends Energy or grants a free attack.

| Printed card | What Hangar handles | What still needs a player |
| --- | --- | --- |
| [ST01-U01](../authoring/cards/Unit%20Cards/img_card_front_st01-u01_en.webp) · Gundam | Vulcan Guns rolls two extra dice once on a critical. Beam Saber deactivates every Shield after rolling, even on a miss, and adds 2 damage on a critical. **Ability** spends 1 Energy for Frenzied Charge and adds one Saber die per friendly rescue this activation. Garrison Rescue offers Escape from Side 7 for 1 additional Energy. | Move 2 for Frenzied Charge. Choose whether to take the rescue reward. |
| [ST01-U02](../authoring/cards/Unit%20Cards/img_card_front_st01-u02_en.webp) · Wing Gundam Zero (EW) | Zero System counts natural 7–10 as criticals. Twin Buster Rifle supports the nine red hexes and adds 1 damage per critical, capped at 4. Beam Saber prompts for movement on a critical. **Ability** spends 1 Energy for Full Power and adds 3 Strength throughout the activation. | Resolve the Saber move of 2 ignoring Engagement, and Hover. |
| [ST01-U03](../authoring/cards/Unit%20Cards/img_card_front_st01-u03_en.webp) · Gundam Barbatos Lupus Rex | Fight to the End adds one die at 6 damage and a second at 12. Rex Claws inflicts Slow on a critical. Tail Blade adds 1 critical damage. **Ability** handles Alaya-Vijnana Exertion’s self-damage. Annihilate offers a TL 0 Rex Claws attack for 1 Energy after Tail Blade. | Pull before the Tail Blade roll. Move after Exertion. Recheck range for Rex Claws. |
| [ST01-U04](../authoring/cards/Unit%20Cards/img_card_front_st01-u04_en.webp) · Char’s Zaku II | Heat Hawk applies Fracture after damage on a critical. Zaku Bazooka adds 2 critical damage and reminds players about the free Dash. **Ability** handles Char Kick damage. **Ability** spends 1 Energy for Checkmate, adding 2 Accuracy and offering one upgrade destruction after each roll this activation, even on a miss. | Resolve the TL 0 Dash, Three-Times Faster and adjacency for the kick. |
| [ST01-U05](../authoring/cards/Unit%20Cards/img_card_front_st01-u05_en.webp) · Gundam Epyon (EW) | Exploit Weakness adds 2 Strength once against a target with any status. Heat Rod inflicts Disarm on a critical. Beam Sword adds 1 critical damage. | No Escape costs 1 Energy to Slow an enemy unit in Range 2. Apply Slow before declaring the attack. Resolve the Heat Rod Pull and Hover on the map. |
| [ST01-U06](../authoring/cards/Unit%20Cards/img_card_front_st01-u06_en.webp) · Gundam Vidar | Handguns offers a single TL 0 repeat on a critical. Burst Saber adds 2 critical damage. **Ability** handles Hunter’s Edge payment and damage. **Ability** applies +1 Strength for Alaya-Vijnana Type E System. | Resolve Hunter’s Edge Push 2. Check the repeat target. Confirm control of at least two Objectives for Type E and Move 2 on the board. |
| [PA01-U01](../authoring/cards/Unit%20Cards/img_card_front_pa01-u01_en.webp) · Gundam | Critical Beam Saber applies Fracture after damage. Critical Beam Rifle inflicts Disarm. | Check Toss Away, Inspiring Presence and Challenge. Pay for the Push, reroll up to three qualifying misses, or swap a legal defender at the indicated timing. |
| [PA01-U02](../authoring/cards/Unit%20Cards/img_card_front_pa01-u02_en.webp) · Guncannon | The four-hex cannon applies critical Fracture after damage to surviving targets. Beam Rifle supports the primary enemy and adjacent enemies with +1 critical damage each. During a tracked activation, checking Firing Line adds 1 Accuracy and 1 Strength. Stunning Shot moves all eligible target tokens for 1 Energy. | Confirm the pattern or adjacency. Check Firing Line on each eligible attack only if this unit has not moved this activation. |
| [PA01-U03](../authoring/cards/Unit%20Cards/img_card_front_pa01-u03_en.webp) · Guntank | Low-Recoil Cannons display the sight exception and inflict Disarm on a critical. The area missile adds 1 critical damage per target. Crowd Control checks final damage and offers one private draw. | Count other allies within Range 3 for Coordinated Payload, paying 1 Energy for +2 Strength per ally. Draw manually when using a physical deck. |
| [EX01-U01](../authoring/cards/Unit%20Cards/img_card_front_ex01-u01_en.webp) · Unicorn Gundam (Destroy Mode) | Critical Beam Saber grants one Strength upgrade after damage. Critical Beam Magnum counts all upgrades up to +4. Newtype Destroyer blocks opposing Newtype Reflexes and Emergency Escape when Unicorn is involved in the declared attack. | Check Psycho-Frame Synchrony for another attacker within Range 3. Spend 1 Energy and add this unit’s Strength upgrade count. Enforce the response prohibition for other table actions and Tactics. |
| [EX01-U02](../authoring/cards/Unit%20Cards/img_card_front_ex01-u02_en.webp) · Torohachi | Armored Frame counts both active and inactive Shield upgrades on a critical, up to +4. Rescue Maneuver spends 1 Energy instead of 2 TL. Both rescue options support Supply. | Check Range 3 and sight for Rescue Maneuver. Resolve Material Transfer manually. Reactivate transferred Shields without refreshing unrelated ones. |
| [EX01-U03](../authoring/cards/Unit%20Cards/img_card_front_ex01-u03_en.webp) · Delta Plus | Critical launcher inflicts Slow. Beam Rifle adds one die per Speed upgrade, then grants one Speed upgrade on a critical. **Ability** handles Blitzing Slash payment and damage. | Choose all enemies passed adjacent to during movement. Jet Through grants Hover while at least one Speed upgrade remains. |
| [EX02-U01](../authoring/cards/Unit%20Cards/img_card_front_ex02-u01_en.webp) · Gundam Aerial | Beam Sabers offers a single TL 0 repeat on a critical. Beam Rifle adds 2 critical damage. BIT Stave deployment and return are tracked. | Check the repeat target. Add one Rifle die per allied RWS adjacent to the target. Check Permet Burst, Challenge and BIT Stave position. |
| [EX02-U02](../authoring/cards/Unit%20Cards/img_card_front_ex02-u02_en.webp) · Gundam Pharact | Beak Foot rolls two extra dice once on a critical. Beam Arquebus deactivates all Shields after rolling and prompts for movement on a critical. Corax deployment and return are tracked. | Resolve the move of 2 ignoring Engagement, Hover and Corax placement. Confirm Corax adjacency before paying 1 Energy for Lockdown and applying Slow. |
| [EX02-U03](../authoring/cards/Unit%20Cards/img_card_front_ex02-u03_en.webp) · Darilbalde | Shackle Claw prompts for movement and inflicts Disarm on a critical. The Saber prompts for splash. **Ability** supports separate splash and drone damage while Iśvara is deployed. Sundering Strike spends 1 Energy to apply Fracture. | Resolve the Claw move and placement. Check adjacency and sight for Sundering Strike. Check all splash targets and timing at the table. The standalone Ability menu cannot interrupt a pending attack. |

## Remote systems

The three [RWS records](../remote_weapons.json) have 1 HP and award 2 VP each when defeated. The app tracks deployment, HP and return to supply. Parent defeat alone returns the surviving system without extra VP. Direct ability damage can target eligible RWS. The standard attack picker still needs individual RWS targets. RWS cannot receive statuses. See [components, pp. 43–44](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=43).

| Component | Table check | Correct adjustment |
| --- | --- | --- |
| [EX02-U01A](../authoring/cards/Unit%20Cards/img_card_ex02-u01a_en.webp) · BIT Stave | Is the defending ally adjacent to the BIT? | Reduce incoming enemy attack damage by 1 before Shields. Keep direct ability damage separate. |
| [EX02-U02A](../authoring/cards/Unit%20Cards/img_card_ex02-u02a_en.webp) · Corax | Is an enemy being attacked adjacent to Corax? | Give the allied attack +1 Accuracy. For shared rolls apply the ability modifier to all targets and keep terrain individual. |
| [EX02-U03A](../authoring/cards/Unit%20Cards/img_card_ex02-u03a_en.webp) · Iśvara B Type | Was it just deployed or repositioned? Which enemy unit is adjacent? | Use Beam Saber Drones for 1 damage to one enemy unit. The parent’s Saber critical deals 2 to each adjacent enemy separately. |

## Next automation priorities

These ideas are still proposals for future updates.

| Card | Proposed interaction | Boundary |
| --- | --- | --- |
| Char’s Zaku II ST01-U04 | After Zaku Bazooka, show **Free Dash · up to 3 hexes**. Link directly to the existing Char Kick picker after a Dash. | Charge no TL for the additional Dash. Speed upgrades apply to Advance only. Let the player decide movement and adjacency. |
| Barbatos ST01-U03, Epyon ST01-U05 and Delta Plus EX01-U03 | Show **Pull 1 before rolling** for Tail Blade and Heat Rod where legal. Show **Hover** while Delta Plus has a Speed upgrade. | No confirmation. Suppress Pull against Carriers. Leave terrain, collisions and movement on the board. |

### What to keep on the board

- **Position.** No movement log. Keep Firing Line as a per-attack choice. Ask for a nearby ally count only when using Coordinated Payload, or an adjacent system count only for Aerial’s Beam Rifle. Never infer range, elevation, Objective control or adjacency from token order.
- **Responses involving other units.** Keep Challenge, Inspiring Presence, Permet Burst and Psycho-Frame Synchrony in their printed timing windows. A defender swap changes modifiers and may change Newtype Destroyer restrictions. Avoid an interrupt on every roll. Add these after the simpler actions above.
- **Physical components.** Material Transfer requires selecting upgrades and both units. BIT Stave, Corax and Iśvara depend on placement. Keep placement manual. Give individual RWS and Garrisons distinct target identifiers before automating effects that count or damage several of them.

### Regression checks

The [Windows action picker](../companion/touch_actions.py), [scoring form](../companion/dialogs.py) and [Android actor picker](../platforms/android/app/src/main/java/app/hangar/prototype/TabletActivity.java) share the active actor preference. [Activation](../companion/activation.py) records a completed Tail Blade and the current repeat weapon. The [match engine](../companion/match.py) marks the pending repeat separately to prevent a second trigger.

- Distinguish exact printings and unit slots. Test duplicate cards, inspection, a handoff in the same round, defeat, Reserve, save and resume, and Undo. A declined or cancelled option spends nothing.
- Keep completed attacks separate from pending rolls. Preserve Annihilate eligibility across intervening actions. Expire the immediate repeat opportunity when its timing passes. A critical effect blocked by Disarm cannot start a repeat. A critical whose damage was fully blocked by Shields can.
- Apply each Command at most once per activation. Recheck Energy and the actor when committing. Resolve a status Command before declaring the attack. Fracture only adds 3 on qualifying combat damage of at least 3 before Shields. Slow affects the next Advance, never Dash.
- Responses are optional. Check Newtype Destroyer while Unicorn is involved. Each timed Response is limited to once per source per attack. Never apply a response merely because the trigger is present. Preserve the existing attack transaction so Undo and resume cannot duplicate a reward.

See [primary and additional actions, pp. 13–14](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=14), [range and sight, p. 24](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=24), [attack and response timing, pp. 26–32](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=26), [deck limits, p. 42](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=42) and [Carriers, p. 46](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=46).

The shared implementation lives in [activation tracking](../companion/activation.py), [attack profiles](../attacks.json), [attack effects](../companion/attacks.py) and [match resolution](../companion/match.py). Regression coverage includes [damage Responses and Rescue Maneuver](../tests/test_assisted_responses.py), [activation handoffs and Commands](../tests/test_activation.py), [original printings](../tests/test_original_units.py), [critical effects](../tests/test_critical_effects.py), [the Windows tray](../tests/test_touch_status_rules.py) and [Android save and resume](../tests/test_android_session.py).
