# DX01 Unit Cards and the December rules update

Reviewed against the [Official Core Rulebook v1.3, December 11, 2026](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf) and the [English DX01 Unit Cards](../authoring/cards/Unit%20Cards/). The [change log, pp. 58–59](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=58) identifies revisions since the November edition. The controls below are available in [Hangar v1.4.1](https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/tag/v1.4.1) on Windows and Android.

**Table guidance.** Use Mission Sortie to choose from the twelve starting cards. The Match Console shows printed rules and provides twenty base attacks. Open Zeong in View Card and choose **Zeong Head** to read its alternate form. Zeong can now transform during play. The attack prompt handles the conditional modifiers below. Players still check tabletop positioning and resolve other responses.

## Assisted activation · December 13, 2026

The 12 starting DX01 cards have [20 attack profiles](../attacks.json), plus one for Zeong Head. [Assisted activation](ORIGINAL_UNIT_RULES_REVIEW.md#assisted-activation-tracking) already tracks the acting unit and its used Commands. Long Range Assault and Saturated Fire require no further payment for subsequent attacks in the same activation. The repair Commands and Call to Arms also track use. Leave **Activate** untouched for manual play. Inspecting a card never spends Energy or changes the acting unit.

### Implemented on Windows and Android

Choose **Activate** for the Responses and Commands below. Guntank’s two roll buttons are available in either mode. Reminders require no acknowledgement. A Command takes two taps from the console with the actor selected, one to open **Ability** and one to choose it. Skipping a Command costs nothing.

| No. | Card and ability | How to use it | Input |
| --- | --- | --- | --- |
| 1 | [Guncannon U02](../authoring/cards/Unit%20Cards/SVG/DX01-U02.svg) · Cowardly Shot | Choose **Apply + Slow · 1 Energy** beside **Apply Damage** for either weapon. Ordinary Apply keeps the Energy. | No extra tap |
| 2 | [Guntank U03](../authoring/cards/Unit%20Cards/SVG/DX01-U03.svg) · Entrenched | For either weapon choose **Roll Entrenched +2** when on or adjacent to an Objective, otherwise **Roll**. Each shows the dice count. Push reminders flag Entrenched immunity. | Saves one tap per attack |
| 3 | [Ball U05](../authoring/cards/Unit%20Cards/SVG/DX01-U05.svg) · Attitude Control Vernier | When the active Ball rescues a Garrison, **Ball may Move 2** appears with the result. The rescue still awards 2 VP, costs 2 TL and counts toward Emergency Repairs. | No extra tap |
| 4 | [Zaku I U07](../authoring/cards/Unit%20Cards/SVG/DX01-U07.svg) · Push Through | Choose **Push Through** to spend 1 Energy and mark the Command used. **Move 1, then Push 2**. Check for an adjacent enemy unit after moving and resolve any collision on the table. | One choice in Ability |
| 5 | [Gundam U01](../authoring/cards/Unit%20Cards/SVG/DX01-U01.svg) · Federation Icon | The active label reminds you when another deployed Earth Federation ally can move. Check the four-hex distance at the table. Choose **Federation Icon** to mark the free Move 2 used without selecting a miniature. Carriers are excluded. | Free reminder, optional choice in Ability |

**Cowardly Shot example.** Guncannon starts at 0 Energy and rolls a Beam Rifle critical. The critical grants 1 Energy before the Response. Normal Apply leaves 1 Energy. **Apply + Slow** leaves 0 and applies Slow once. A Disarmed attacker cannot earn the critical Energy but can still spend Energy it already has. Keep the rifle’s after-roll Push and the cannon’s critical Disarm separate. See [attack order, p. 26](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=26) and [Energy and statuses, p. 35](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=35).

- **Eligibility.** The condition is that Guncannon attacked, including misses and fully shielded attacks. The option is hidden for an already Slowed target, Garrison, defeated unit or disabled Carrier, and when Newtype Destroyer blocks Responses. If Zeong faces lethal damage, Slow costs Energy only if it escapes and remains in play.
- **Tracking.** The [match engine](../companion/match.py) saves the attack and Response together for Undo. Both [Commands](../companion/activation.py) are once per activation and survive a save and resume. Neither charges TL or requires a movement log. Check Entrenched separately for each attack.

### After combat damage · Implemented

With the attacker active, **Respond** appears in the Timeline header only if Rick Dom or Oggo has a possible Response. One eligible unit opens directly. For multiple units, choose the responding copy. The active unit stays selected for its activation. The same limits apply through **Ability**. In manual play, use **Ability** and verify the trigger at the table.

| Unit | What Hangar checks | What to do |
| --- | --- | --- |
| [Oggo U11](../authoring/cards/Unit%20Cards/SVG/DX01-U11.svg) · Artillery Support | Another ally attacked. Only surviving enemies from that attack are offered. A sole candidate is preselected. | Select every qualifying target in Range 3 and sight. Apply 1 direct damage to each in a single Response. |
| [Rick Dom U08](../authoring/cards/Unit%20Cards/SVG/DX01-U08.svg) · Tri-Star Assault | An enemy attacked another ally. The attacker is preselected. The responding Rick Dom must have 1 Energy. | Check Range 4 and sight, then apply 3 direct damage for 1 Energy. |

Use attacking-side Responses first. Choosing a defending Response passes any remaining attacking Responses. Each copy can respond once per attack. Two Oggos can each respond to the same area attack. Neither may repeat for a second trigger. Judgement of Zeon, Shields and defeat use the existing [direct damage rules](../companion/abilities.py). See [range and sight, p. 24](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=24) and [multiple triggers, p. 31](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=31).

Inspecting cards, cancelling a preview or reopening a save preserves available Responses. The next unrelated saved edit closes them automatically. Undo reverses each committed Response separately, then the attack. Guncannon’s Reactive Fire remains in **Ability** because only the players see movement end adjacent to it.

### GM and Space Mines · Implemented

- **[GM U04](../authoring/cards/Unit%20Cards/SVG/DX01-U04.svg) · Challenge and Guard.** With the attacker active, choose the original defenders, then check an optional **Challenge** swap before rolling. Confirm Range 2, sight and a legal physical swap at the table. Check terrain for the new defender. Hangar recalculates target bonuses, keeps one TL payment and stores the swap with the attack. Only a challenging GM can choose **Guard** after the roll, before Disarm and damage. Spend 1 Energy for a fresh Shield. Spent Shields remain inactive. Undo reverses the entire attack. See [Challenge, p. 51](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=51).
- **[Zaku Minelayer U10](../authoring/cards/Unit%20Cards/SVG/DX01-U10.svg) · Mine Cluster and Mine Pack Thrusters.** Activate the Minelayer and open **Ability**. **Place 1** or **Place 2** pays 1 Energy total. For Thrusters, Move 1 toward or away from an allied Space Mine within Range 3, then choose **Move only** or the number of mines to return from the current and adjacent hexes. Each Command is available once per activation. **Mine removed** returns one token resolved separately on the table without using a Command. Deployed mines persist through defeat and saved matches. Existing saves start with six mines in supply.

### Remaining work

- **Broader target selection.** The attack picker accepts units and one generic Garrison. Give Garrisons and deployed RWS distinct identities for area attacks. Resolve HP and scoring separately, skip statuses on RWS and pay weapon TL once. Direct ability damage already offers RWS where eligible.

For scenario-specific Carrier setup see [squad building](#squad-building-and-board-guidance). Reinforcements, Last Shooting and Tactics that change attack costs are covered in the [Tactics review](DX01_TACTICS_REVIEW.md).

## Repair Commands · Implemented

Choose **Ability** on Ball (U05) or White Base (U06). Check physical range at the table. With tracking enabled, Hangar enforces one use per activation. In manual play, keep track of that limit at the table. **Emergency Repairs** restores 1 HP per Garrison rescued by the acting player over the match, within Range 3. **Battlefield Assistance** restores 2 HP within 4 hexes. Both require another damaged, deployed ally and 1 Energy. The preview caps healing at printed HP. The repair and Energy payment save and undo together without a Timeline cost.

New score entries identify rescue events explicitly. Older matches use the original two-point rescue entry with the unit’s slot and name. Garrison defeats, scenario goals and manual VP changes do not increase healing. See [Commands, p. 30](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=30) and [Repair, p. 55](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=55).

## Defeat resolution

**Carrier disablement is implemented.** Use **Unit Defeat** for a defeat resolved at the table. **Apply Damage** handles a lethal attack automatically. Both paths award the opponent the printed VP once, leave the Carrier in its Hangar at 0 HP, and remove its Timeline token. A disabled Carrier cannot act, redeploy or be targeted again. Undo restores the entire action, even after reopening the match.

On the tabletop, leave the disabled Carrier in place. It still supports allied deployment and blocks movement and line of sight. It no longer contests Objectives.

**Emergency Escape and Vengeful Echo are implemented.** When Zeong has at least 1 Energy, **Unit Defeat** and lethal **Apply Damage** offer Emergency Escape before awarding VP. Spending 1 Energy changes the existing card to Zeong Head at 3 HP. The Head keeps its place in the Timeline, remaining Energy, upgrades and unresolved statuses. Cancel leaves the decision open. Accepting defeat, or having no Energy, applies normal defeat to Zeong.

The Head’s cannon includes +1 Accuracy in the editable field. One or more criticals add 2 damage once, unless Disarm blocks the effect. When the Head is defeated, score 9 VP once, advance the token 2 spaces and return the original 13 HP Zeong to Reserve. The Head cannot be selected separately in Mission Sortie.

For ordinary units the [shared match model](../companion/match.py) awards VP, advances the token two spaces, restores HP and returns the unit to Reserve. The exceptions below are implemented.

| Case | Required behavior | Test for acceptance |
| --- | --- | --- |
| White Base (U06) and Musai (U12) · Implemented | Award 15 VP for White Base or 12 VP for Musai and disable the Carrier. | Reload after defeat. Check that the disabled Carrier has no turn, cannot score a second defeat and still supports allied deployment. |
| Zeong (U09) · Implemented | Offer Emergency Escape **before** defeat if 1 Energy is available. Spending it clears all damage and transforms the unit into the 3 HP Zeong Head (U09A). Keep the same roster identity, Timeline position, upgrades, statuses and remaining Energy. Award no defeat VP. Declining follows normal defeat. | At 1 Energy accept, undo, then decline. The two outcomes must differ in VP, form, Energy and Timeline position. |
| Zeong Head (U09A) · Implemented | On defeat resolve Vengeful Echo and return the original Zeong to Reserve. The Head has no starting TL. Its own cannon costs 2 TL, has Range 3, Strength 4, Accuracy +1 and critical Damage +2. | Resume in Head form, verify its attack, then defeat it. Score 9 VP once and restore Zeong, not a second squad member. |
| GM (U04) and Zaku I (U07) · Implemented | Basic Model automatically reduces the defeat penalty to one space. | Defeat one copy at Round 10. It moves to Round 1 of the next Phase. Other copies keep their positions. |
| Guntank (U03) · Implemented | Fueled grants 1 Energy on each deployment from Reserve. | Deploy through the Hangar or Service Bay, then save again. Only a fresh deployment grants Energy. PA01-U03 is unaffected. |

Sources include [defeat, pp. 29–30](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=29), [Carriers, pp. 44–46](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=44), [Transform, p. 57](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=57) and the cards above. Transformation by itself preserves damage and is not movement. Emergency Escape explicitly removes damage.

## Separate supply, deployed components and hosted tokens

**Keep the current return rule for the three published RWS.** [BIT Stave](../authoring/cards/Unit%20Cards/SVG/EX02-U01A.svg), [Corax](../authoring/cards/Unit%20Cards/SVG/EX02-U02A.svg) and [Iśvara B Type](../authoring/cards/Unit%20Cards/SVG/EX02-U03A.svg) each explicitly return to supply when their parent is defeated. Do not apply that exception to Space Mines. Under [pp. 43–44](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=43), deployed components generally stay in play when the owner falls. A component on another card survives defeat of the placing unit but returns to its source supply when its host falls, unless an explicit rule overrides this. Track owner, current location and host separately. Test owner defeat, host defeat, component destruction and undo independently.

Zaku Minelayer (U10) starts with **six Space Mines**. Mine Cluster spends 1 Energy to place up to two in empty hexes within Range 3. Mine Pack Thrusters allows movement toward or away from a nearby allied mine and retrieval of allied mines on or adjacent to the unit. Hangar tracks the supply and deployed counts. Players resolve positioning, detonation and any mine damage on the table. Ordinary components do not block movement or sight by default. An RWS specifically prevents ending movement in its hex.

## Extend the attack flow

[Attack timing and multi-target rolls, pp. 26–29](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=26) and [Responses, p. 31](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=31) are the basis for these changes.

1. **Shared rolls are implemented.** Guntank PA01-U03 and DX01-U03 use the Quadruple Bop Missile pattern. Zeong DX01-U09 uses its Arm Mega Particle Cannon pattern. Include all eligible enemies in the pattern. Oggo DX01-U11 spends 1 Energy for Saturated Fire. With tracking, choose it in **Ability** or declare two targets to pay once for the activation. One declaration pays TL once. Ability modifiers affect the shared roll. Review each target’s terrain Accuracy, damage modifier, Shields and Fracture, then apply all results together. These area weapons add 1 damage on a critical. Oggo’s critical inflicts Disarm on targeted units. The tracker provides one generic Garrison target. See [pp. 25–29](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=25).

   **Disarm interpretation.** The rules specify a shared roll and a reroll of hits, without an explicit example for different terrain modifiers during Disarm. Enter terrain before rolling for a Disarmed attacker. A die that hits any selected enemy is rerolled once for everyone. Accuracy locks after that reroll, and critical effects remain suppressed.
2. **Assisted response tracking is implemented for Rick Dom and Oggo.** Multiple targets can create multiple triggers. Each unit or RWS may use each of its Before Attack Roll, After Attack Roll and After Combat Damage responses only once per attack. Let the player choose the trigger. Resolving Oggo’s Artillery Support for every trigger would overcount damage.
3. **Conditional attack modifiers are implemented.** GM’s Beam Spray Gun gains +1 Accuracy. Gundam U01’s Hyper Bazooka gains +3 Strength against targets worth at least 9 VP. Musai gains +3 Strength against Carriers. Guntank’s Entrenched grants +2 Strength on or adjacent to an Objective. Zeong can spend 1 Energy for +2 Strength on its Arm Mega Particle Cannon once per attack. Confirm Entrenched for either Guntank weapon. The Low-Recoil Cannons also offer Long Range Assault for 1 Energy, adding 3 Range and ignoring line of sight for this activation. Check range and placement at the table. Undo restores the full cost of the attack.
4. **Resolve dice changes and criticals in order.** Gundam’s Newtype Reflexes spends 1 Energy to set two dice to critical before Disarm. This differs from rerolling. The existing [die evaluator](../companion/attacks.py) already protects natural criticals from Accuracy changes. Critical effects normally fire once even if Shields absorb every hit. Critical damage is automatic for the Hyper Bazooka and both Carrier guns (+1 per critical up to +4), Zaku I and Rick Dom’s bazookas (+1 once), Wing Zero and Zeong Head. Disarm suppresses those bonuses. Newtype Reflexes is implemented for both DX01-U01 weapons. Select exactly two dice before resolving Disarm. The saved attack tracks the Energy payment and prevents reuse after rerolls or reopening. Other dice-setting abilities remain manual.
5. **Direct damage is implemented.** Select Ability for Guncannon’s Reactive Fire, Rick Dom’s Tri-Star Assault, Oggo’s Artillery Support or Musai’s Call to Arms. Players verify timing and range. For Musai, the selected ally deals the damage and only enemy units qualify. Effects that can damage any enemy also offer deployed RWS and a Garrison. Judgement of Zeon uses the dealer’s printed trait and a four-hex confirmation for allies of either deployed Zeong form. Apply the bonus before Shields. Direct damage bypasses Fracture, attack rolls and weapon TL. In manual play, track once-per-attack limits at the table. See Core Rules v1.3, pp. 31, 36, 38–39, 47, 52 and 54–57.

**DX01 status, Energy and upgrade effects are implemented.** Guncannon’s 240mm cannon, Guntank’s 120mm cannons, Zaku Minelayer’s Heat Hawk and Oggo’s machine gun inflict Disarm on a critical. Rick Dom’s Heat Saber and Zeong’s waist cannon inflict Slow. Gundam’s Beam Rifle applies Fracture after combat damage to a unit still in play. Guncannon’s Beam Rifle and Ball’s cannon grant the attacker 1 Energy once per critical-bearing attack. These effects survive complete Shield prevention, but a Disarmed attacker cannot trigger them.

GM’s Beam Saber destroys one upgrade on a critical. Rick Dom’s Giant Bazooka destroys one after rolling, even on a miss, before Disarm. Select Strength, Speed, an active Shield or an inactive Shield when available. Remove the selected upgrade before Shield prevention. The tray reminds players about Push, including Guncannon’s separate after-roll Push 2.

## Squad building and board guidance

- **Printed numbers matter.** The existing duplicate check supports GM, Ball, Zaku I, Rick Dom and Oggo as Mass Produced. Different Gundam, Guncannon or Guntank printings can share a squad. Keep the signature title visible when distinguishing them. Mixed factions are generally legal. Signature Tactics require an allied matching title, and trait-restricted cards require a matching squad trait. The [deck builder](../companion/decks.py) enforces one copy per Tactics card, nine cards for two Phases and three more for each additional Phase. See [pp. 41–43](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=41).
- **Scenario-specific Carriers.** Add a scenario-controlled Carrier slot and deployment guidance. White Base occupies five hexes and Musai three. Deploy adjacent to the middle hex regardless of elevation. Track the leading and trailing hexes for movement. End on one elevation, clear of units, Garrisons and RWS. Carriers ignore movement penalties, do not engage and cannot be Pushed, Pulled or moved by abilities. Measure outgoing range and sight from the front, incoming to any occupied hex and terrain effects on the relevant hex. See [pp. 44–46](../Rules/GA_Official%20Core%20Rulebook_en_1211.pdf#page=44).
- **December clarifications.** Adjacent targets need no line-of-sight check. A higher adjacent unit cannot be Pulled. The updated names Zaku Minelayer and Quadruple Bop Missile match the catalog and attack data. These are useful reminders for future Battlefield guidance.

## Release references

The Station launcher’s development and packaged configurations and build script reference the December 11 rulebook. Android and Windows share the starting catalog, alternate form metadata and attack profiles. The Windows card viewer also links to the Head before transformation.
