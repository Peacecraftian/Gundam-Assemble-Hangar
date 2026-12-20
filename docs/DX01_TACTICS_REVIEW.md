# DX01 Tactics Cards · Windows and Android

This review covers [DX01-T01 through DX01-T36](../authoring/cards/Tactics%20Cards/) against the [December 11 Core Rulebook v1.3](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf). See the [companion Unit Card review](DX01_RULES_REVIEW.md) for Carriers, transformation, persistent components and area attacks.

[Hangar v1.4.2](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/tag/v1.4.2) lets you search all 36 DX01 cards, check squad eligibility and [manage each player’s deck and hand](#deck-and-activation-tracking). Looking up a card never spends it. The Match Console can [track activations](ORIGINAL_UNIT_RULES_REVIEW.md#assisted-activation-tracking) independently. Players still resolve Tactics effects, costs, targets and reinforcements at the table.

## Three things to watch during a match

1. **Extra units leave permanently.** Track a Ball or Oggo reinforcement separately. Adding a second ordinary copy in Mission Sortie would give it the wrong arrival time and let it respawn.
2. **A card can change the price of an attack.** The normal attack dialog advances the attacker by its printed TL before the roll. For a free, discounted or substitute attack, use Dice Tray and adjust the Timeline once by the card’s actual cost. Resolve damage manually, including Shields. A miss still pays. A reroll never pays twice.
3. **Pause before recording a defeat.** A lethal hit on the DX01 Gundam can trigger Last Shooting while it is still on the battlefield. Finish that response before returning Gundam to Reserve. Automatic lethal damage currently leaves no such window.

## Recommended implementation order

### 1. Reinforcements and attacks during defeat

| Cards | What the app needs to represent |
| --- | --- |
| **T05 Ball Reinforcements** and **T20 Oggo Reinforcements** | Create a new unit in Reserve at the back of the next round’s stack. Give it a distinct identity even if the same player already has copies. On defeat, apply normal scoring unless a rule overrides it, remove this unit and its Timeline token, and skip the normal repair and redeploy cycle. Preserve the original unit. Test Round 10 rollover, resume and undo. |
| **T01 Last Shooting** | This is a Response with its own Beam Rifle profile. Use TL 0, Range 4, Strength 5 and a single +5 critical damage effect. It specifically requires defeat by an attacker. Keep the attacker and original defeat pending until the response resolves. Do not substitute the matching Gundam’s ordinary Beam Rifle profile. |

The [reinforcement glossary, p. 54](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=54) explains removal. The two specific cards place the new unit in Reserve first. The [ordinary defeat procedure, pp. 29–30](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=29) alone cannot represent either exception. Keep these branches together with Zeong’s Emergency Escape decision in the defeat workflow.

### 2. Record who attacks, when, and at what cost

The [current declaration](../companion/match.py) advances one actor by the selected weapon’s TL. Save both printed and effective TL, the source card and any pending follow-ups with the action. Apply the effective cost before rolling and restore it correctly on Undo. See [pp. 11–14](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=11) and [pp. 26–32](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=26).

| Cards | Adjudication |
| --- | --- |
| **T03 Dig In** | Guntank captures an Objective first, then makes an additional Quadruple Bop Missile attack for 1 TL. Pay once for its entire area. |
| **T08 Three Man Team** | The listed Gundam, Guncannon and Guntank models may each make a TL 2 attack for 1 TL. Schedule only units whose attacks are taken. The card lists model numbers and an Earth Federation trait, with no particular signature title. |
| **T17 Three-Pronged Assault** | Rick Dom’s signature Attack replaces its normal primary attack. Use Bazooka TL 2, Range 3, Strength 5, critical +2 damage. After combat damage, each other eligible ally within Range 3 moves two toward the target and may attack that same target. Check eligibility again and pay each chosen attack’s cost separately. |
| **T26 Zaku Ambush Tactics** | When an enemy finishes movement within Range 3 of an allied Zeon unit, that ally attacks the moving enemy. The trigger distance and the chosen weapon’s legal range are separate checks. The title does not restrict the ally to a Zaku. |
| **T31 Hyperspeed** | Reduce DX01 Gundam’s Hyper Bazooka cost by three for this activation, minimum one. Its ordinary TL 4 becomes TL 1. Do not change the permanent weapon profile. |

### 3. Resolve effects in their printed windows

Use the current dice and damage modifiers where possible. The [damage rules, p. 29](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=29) and [Shields, pp. 38–39](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=38) put reductions before Shields. A critical effect can still apply even when Shields stop all damage.

| Cards | What to check |
| --- | --- |
| **T04 Bold Stand**, **T11 Federation Shield**, **T12 Formation Defense**, **T15 Defensive Matrix**, **T27 Zeon Fortification** | GM’s Challenge can reach Range 4 and GM takes two less damage. T11 reduces damage by two and grants an allied Earth Federation defender a Shield before damage. T12 reduces damage by three for every defender. T15 reduces it by four only on attacks of TL 3 or less. T27 reduces it by two for one defender, then deals two back only if that defender survives. Recheck the defender after Challenge. |
| **T06 Federation Advance**, **T10 Federation Fire**, **T23 Through the Debris**, **T30 Underdog Strike** | T06 moves allied Earth Federation units and grants the active unit +2 Strength on its next attack this activation. T23 grants an active Zeon unit +2 and ignores sight for its next attack this activation. T10 grants an attacking Earth Federation unit +4. T30 grants +4 if the attacker is worth less VP than at least one defender. Compare unit values, not scoreboard totals. Apply the bonus to the shared roll under p. 27. |
| **T16 Veteran Swing**, **T29 Shoulder Bash** | Setting a Zaku I die to critical differs from rerolling it. Resolve after-roll choices before Disarm. Track the extra collision damage for this activation. T29 pushes an adjacent enemy two hexes. Resolve collisions separately. |
| **T18 Dominion of Zeong**, **T21 Clean Shot**, **T22 Guerrilla Tactics**, **T24 Zeonic Devotion**, **T25 Colony Suppression** | Track the source and recipients of non-combat damage. Zeong’s aura depends on the source unit and distance. A Garrison dealing damage under T22 is not a Zeon unit. T21 draws only on a defeat. T25 can apply Fracture and Slow after actual non-combat damage, including collision damage. That damage does not itself trigger Fracture. |

**Example for testing.** A defender with one active Shield takes four damage and uses Federation Shield. Reduce four to two, add the new Shield and spend both active Shields. HP stays unchanged. Undo should restore the original single active Shield. Direct HP edits bypass automatic prevention, so account for Shields when resolving a card manually.

### 4. Map state and card-specific exceptions

| Cards | Table guidance |
| --- | --- |
| **T02 Cowardly Reflex**, **T07 Pin Down**, **T14 Patch System**, **T28 Focus** | Guncannon’s response moves it three hexes. Pin Down applies Slow and distributes Energy by proximity. Patch System repairs two and clears all statuses. Focus grants one Energy. Use the Energy control for these gains. The Energize action would also move the Timeline. |
| **T09 White Base Support**, **T13 Contest Ground**, **T03 Dig In** | T09 moves a Garrison, can rescue it and checks whether three or more have been rescued for a draw. Its printed phrase “to an allied that unit” is unclear. Preserve the wording and agree on adjacency and any TL payment before using the ordinary rescue shortcut. T13 invokes a normal contest. T03 captures immediately, bypassing the normal contest and neutralization sequence. See [p. 48](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=48). |
| **T19 Minefield Cascade** | Move up to two allied Space Mines one hex ignoring terrain penalties, then detonate any number of allied mines. The second choice can include mines that did not move. The card supplies no blast radius or damage number. Use the separate component rules for those values. |

### 5. Operation Star One

**T31–T36 are marked for Operation Star One.** Include them in the reference browser even when another scenario is selected. Before automating scenario eligibility, check that mission’s setup and deck instructions. These six cards alone do not establish its complete map or scoring rules.

| Card | Additional state |
| --- | --- |
| T31 Hyperspeed | Signature, faction and temporary TL modifier as above. |
| T32 Amuro’s Guidance | Move two allied Evacuation Launches two hexes, then draw one. |
| T33 N Field Assault | Choose one upgrade, or gain one of each type instead if controlling the Vantage Point. |
| T34 Casval’s Vengeance | Move Zeong two. In Phase 2, check adjacency afterward. Remove Kycilia’s Command Post and award 10 VP together when eligible. Prevent repeat scoring once removed. |
| T35 Kycilia’s Final Stand | Deal one damage to up to two enemy units within Range 3 of a controlled Objective. Check whether the Command Post remains for the draw. |
| T36 N Field Defense | Allow redeployment on or adjacent to the Vantage Point. Distinguish redeployment from initial deployment. |

## Interactions with the previous 45 cards

The same changes would support several cards already in the [Tactics library](../tactics.json). These are examples across the catalog. The one-card limit still applies.

| Existing cards | Shared rule or decision |
| --- | --- |
| ST01-T03 Iron-Blooded Tenacity and DX01-T01 Last Shooting | Both interrupt defeat, but Tenacity replaces it with 1 HP, movement and a free attack. Last Shooting lets the unit fire before going to Reserve. Resolve the actual outcome before granting VP or triggering Clean Shot’s draw. |
| PA01-T01 Protective Shot, PA01-T02 All In, PA01-T08 Counter Attack and ST01-T10 Crimson Execution | A fixed TL 1, a fixed TL 0 and a cost reduction of one are distinct. A zero-cost Dash must not invoke the ordinary +2 TL shortcut. Preserve the action’s source and avoid paying again on resume. |
| EX01-T02 Critical Rescue, ST01-T06 Hero’s Might and PA01-T07 Systematic Elimination | Track friendly rescues and enemy defeats separately by player. Critical Rescue can cover multiple Garrisons in one move. These counts also feed White Base Support and DX01 Ball’s Emergency Repairs. A VP adjustment alone cannot reliably reconstruct them. |
| EX02-T01 Bit Assault, EX02-T05 Drone Assault, EX02-T07 BIT Shield and EX02-T08 Linked Strike | BIT Stave, Corax and Iśvara B Type each print RWS Return. Their parent’s defeat returns them to supply. Check that the RWS is still deployed before using it. See the [component review](DX01_RULES_REVIEW.md#separate-supply-deployed-components-and-hosted-tokens). |
| EX01-T03 Swift Appropriation and EX02-T04 Dismantle | Transferring a Shield reactivates it under p. 39. Destroying an upgrade removes it. Both differ from flipping a Shield after spending it. Record both units in a single undo step when transferring. |
| ST01-T12 Claiming Vengeance and DX01-T03 Dig In | Both capture directly. Do not run the ordinary contest procedure used by Contest Ground. |
| EX01-T08 Target Reacquisition and DX01-T16 Veteran Swing | Keep “reroll misses” and “set a die” separate. Count only the misses actually rerolled for Target Reacquisition’s draw. Preserve the Disarm checkpoint after the attacker’s other after-roll choices. |

## Deck and activation tracking

1. In **Tactics**, select a player and choose **Eligible**. Hangar checks squad traits and signature titles. Choose **All cards** to inspect any card and its requirements.
2. Add nine different cards for a two-phase match and three more for each additional phase. **Lock deck** shuffles the cards. You can unlock the deck until the opening draw.
3. Draw three cards at setup and three at the start of each subsequent phase. Use **Effect draw +1** only when an effect grants a draw. An empty deck stays empty.
4. Choose **Reveal hand**, then **Play & discard** or **Attach**. Discard attached cards when their effects end. Choose **Hide hand** before passing the device.

Hangar saves both decks with the match. Check target restrictions and timing at the table. See the [deck rules, pp. 41–43](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=41).

The [activation limit, p. 14](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=14) allows up to one Tactics card per player per activation. Players enforce this limit even when **Activate** is on. A round can contain multiple activations. Multiple targets do not grant duplicate uses of the same timed Response by the same unit or RWS within one attack ([p. 31](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=31)).
