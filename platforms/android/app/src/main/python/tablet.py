import json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

from companion.abilities import DirectDamage, RepairPlan, ability_options, ability_plan
from companion.battlefield_stars import SPACE_STARS
from companion.scenarios import (MAX_OBJECTIVES, timeline_pulses, HEX_COLUMN_LENGTHS, HEX_KEYS, MISSION_FIELDS, PALETTES, SPECIAL_TERRAIN,
                                 TERRAIN, TOKENS, SPECIAL_TERRAIN_RULES, locator_entries, parse_scenario_export, with_objective_scores)
from companion.attacks import critical_threshold, die_result, load_attacks, critical_bonus
from companion.catalog import Card, RemoteWeapon, load_unit_forms
from companion.match import GARRISON_DEFEAT, GARRISON_RESCUE, ZEONG_HEAD, Match, UPGRADE_LABELS, cycle_upgrade, toggle_condition
from companion.storage import MatchStore
from companion.decks import REQUIREMENTS, access, change_deck, deck_view


class Session:
    def __init__(self, directory):
        directory = Path(directory)
        self.store = MatchStore(directory / "prototype.sqlite3")
        self.match, self.revision = self.store.load()
        records = json.loads((directory / "catalog.json").read_text(encoding="utf-8"))
        self.catalog = {number: Card(number, **fields) for number, fields in records.items()}
        self.forms = load_unit_forms(self.catalog, directory, check_images=False)
        self.profiles = load_attacks(self.catalog, directory)
        records = json.loads((directory / "remote_weapons.json").read_text(encoding="utf-8"))
        self.weapons = {number: RemoteWeapon(number, **fields) for number, fields in records.items()}
        official = json.loads((directory / "scenarios.json").read_text(encoding="utf-8"))
        self.official = {s["id"]: s for s in official}
        self._refresh_boards()

    def _refresh_boards(self):
        custom = self.store.load_scenarios()
        self.boards = self.official.copy()
        self.boards.update({s["id"]: s for s, _ in custom})
        self.board_revisions = {s["id"]: rev for s, rev in custom}
        self.scenarios = {}
        used = {"New Scenario", "No scenario"}
        for key, s in self.boards.items():
            label, suffix = s["name"], 2
            while label in used:
                label = f"{s['name']} ({suffix})"
                suffix += 1
            self.scenarios[key] = label
            used.add(label)

    def mission_title(self):
        if not self.match:
            return ""
        board = self.official.get(self.match.scenario_id)
        return board["name"] if board else self.match.scenario

    def timeline_pulses(self):
        if not self.match:
            return []
        # The native Timeline reads Python attributes via PyObject.get.
        return [SimpleNamespace(**marker) for marker in timeline_pulses(self.match.scenario_id, self.match.phase)]

    def battlefield(self, identifier=None):
        if identifier is None:
            identifier = self.match.scenario_id if self.match else next(iter(self.official), None)
        scenario = self.boards.get(identifier)
        if identifier == "new":
            scenario = {key: "" for _, key in MISSION_FIELDS}
            scenario.update(palette="desert", cells={k: {"terrain": "ground"} for k in HEX_KEYS})
        if scenario is None:
            return json.dumps({"message": "The selected scenario is unavailable." if identifier else
                               "This match was started without a scenario."})
        scenario = with_objective_scores(scenario)
        return json.dumps(dict(scenario=scenario, players=self.match.players if self.match else ["Blue","Red"],
                               fields=MISSION_FIELDS, columns=HEX_COLUMN_LENGTHS,
                               colors=PALETTES[scenario["palette"]], palettes=PALETTES, terrain=TERRAIN,
                               special=SPECIAL_TERRAIN, tokens=TOKENS, stars=dict(SPACE_STARS),
                               objectives=locator_entries(scenario), maxObjectives=MAX_OBJECTIVES, rules=SPECIAL_TERRAIN_RULES,
                               revision=self.board_revisions.get(identifier, 0)))

    def save_board(self, text, identifier="", revision=0):
        scenario = parse_scenario_export(text.encode("utf-8"))
        if not identifier or identifier in self.official or identifier == "new":
            identifier = "local-" + uuid4().hex
            revision = 0
        scenario["id"] = identifier
        self.store.save_scenario(scenario, revision)
        self._refresh_boards()
        return identifier

    def delete_board(self, identifier, revision):
        self.store.delete_scenario(identifier, revision)
        self._refresh_boards()

    def start(self, blue, red, phases, scenario_id, squads_json):
        name = self.boards[scenario_id]["name"] if scenario_id else ""
        match = Match.new([blue, red], name, phases, json.loads(squads_json),
                          self.catalog, scenario_id=scenario_id or None)
        self.revision = self.store.save(match, self.revision, replace=True)
        self.match = match

    def change(self, unit_id, counter, delta):
        self._save_action(Match.adjust_unit_counter, unit_id, counter, delta)

    def move(self, unit_id, round_number):
        unit = self.match.unit(unit_id)
        self._save_action(Match.move_token, unit_id, unit.phase, round_number)

    def deploy(self, unit_id):
        self._save_action(Match.deploy_unit, unit_id)

    def blocked_deployment(self, unit_id):
        self._save_action(Match.blocked_deployment, unit_id)

    def energize(self, unit_id):
        self._save_action(Match.energize_unit, unit_id)

    def dash(self, unit_id):
        self._save_action(Match.dash_unit, unit_id)

    def garrison_defeat(self, unit_id, unpaid_tl=0):
        self._save_action(Match.record_garrison, unit_id, self.match.phase, GARRISON_DEFEAT, unpaid_tl=unpaid_tl)

    def garrison_rescue(self, unit_id, reward=False, maneuver=False):
        self._save_action(Match.record_garrison, unit_id, self.match.phase, GARRISON_RESCUE, reward=reward, maneuver=maneuver)

    def systems(self, unit_id):
        return [w for w in self.weapons.values() if w.parent == self.unit(unit_id).card.number]

    def deploy_system(self, unit_id, number):
        self._save_action(Match.deploy_remote_weapon, unit_id, self.weapons[number])

    def system_hp(self, unit_id, number, delta):
        self._save_action(Match.adjust_remote_weapon_hp, unit_id, self.weapons[number], delta)

    def defeat_system(self, unit_id, number):
        self._save_action(Match.defeat_remote_weapon, unit_id, self.weapons[number], self.match.phase)

    def unit_defeat(self, unit_id, systems_json="[]", escape=False):
        weapons = [self.weapons[number] for number in json.loads(systems_json)]
        self._save_action(Match.defeat_unit, unit_id, self.match.phase, defeated_weapons=weapons,
                          escape_form=self.forms[ZEONG_HEAD] if escape else None)

    def toggle_activation(self, actor):
        self._save_action(Match.toggle_activation, actor)

    def use_mines(self, actor, name, count):
        self._save_action(Match.use_mines, actor, name, count)

    def guard(self, uid, values):
        attack = self.match.pending_attack
        if not attack or attack["values"] != json.loads(values):
            raise ValueError("Reopen the saved roll to use Guard.")
        self._save_action(Match.guard, uid)

    def challenge_choices(self, attacker, ids):
        return self.match.challenge_choices(attacker, json.loads(ids))

    def use_command(self, actor, name, target=None):
        self._save_action(Match.use_command, actor, name, target)

    def ability_names(self, actor):
        return [a.name for a in ability_options(self.unit(actor))]

    def ability_plan(self, actor, name):
        return ability_plan(self.match, actor, name, self.weapons)

    def ability_repair(self, actor, key):
        self._save_action(lambda match: RepairPlan(match, actor).apply(key))

    def ability_preview(self, actor, name, dealer, keys, near, amount):
        return self.ability_plan(actor, name).preview(dealer, json.loads(keys), near, amount)

    def ability_damage(self, actor, name, dealer, keys, near, amount, escape=False):
        def apply(match):
            plan = DirectDamage(match, actor, name, self.weapons)
            plan.apply(dealer, json.loads(keys), near, amount,
                       escape_form=self.forms[ZEONG_HEAD] if escape else None)
        self._save_action(apply)

    def attacks(self, unit_id):
        unit = self.unit(unit_id)
        return () if unit.disabled else self.profiles.get(unit.card.number, ())

    def disarm(self, unit_id):
        self._save_action(Match.consume_disarm, unit_id)

    @staticmethod
    def attack_hits(values_json, accuracy, card_number=None):
        values = json.loads(values_json)
        if not isinstance(values, list) or len(values) > 60:
            raise ValueError("Invalid dice pool.")
        return sum(die_result(n, accuracy, card_number) != "miss" for n in values)

    def damage_preview(self, target, hits, modifier, bonus=0, destroy=""):
        unit = self.match.attack_target(target)
        damage = self.match.preview_attack_damage(unit, hits, modifier, bonus, destroy)
        lethal = damage.damage > 0 and damage.damage >= unit.hp
        response = self.match.damage_response(lethal=lethal)
        return json.dumps(dict(fracture=damage.fracture_bonus, shields=damage.blocked,
                               hp_loss=damage.damage, remaining=max(0, unit.hp - damage.damage),
                               defeat=lethal, response=response.label, hint=response.hint))

    def pending(self):
        p = self.match.pending_attack
        if not p:
            return ""
        card = self.unit(p["attacker"]).card.number
        effect = self.match.attack_effect()
        choices = self.match.destroy_choices()
        note = self.match.attack_notice()
        if p.get("destroyed_upgrade"):
            note = UPGRADE_LABELS[p["destroyed_upgrade"]] + " destroyed"
        elif effect.destroy and not choices:
            note = "No upgrade to destroy"
        target = self.match.attack_target(p["target"])
        return json.dumps(dict(p, threshold=critical_threshold(card), effect_note=note, guard_choices=self.match.guard_choices(),
                               extra_pending=bool(effect.extra_dice and not p.get("extra_roll")),
                               extra_hits=self.match.extra_hits(), can_escape=self.match.attack_can_escape(target),
                               defeat_summary=self.match.attack_defeat_summary(target) if target.id else "",
                               destroy_choices=choices, offer_reflexes=self.match.offers_newtype_reflexes()))

    def declare(self, attacker, target, name, count, accuracy):
        self._save_action(Match.declare_attack, attacker, target, self.weapon(attacker, name), count, accuracy)

    def attack_modifiers(self, attacker, ids, name, entrenched, spend, firing_line=False, use_status=False, challenges="[]"):
        targets = [self.match.attack_target(uid) for uid in json.loads(ids)]
        return self.match.attack_modifiers(self.unit(attacker), self.weapon(attacker, name), targets,
                                           entrenched=entrenched, spend=spend, firing_line=firing_line,
                                           use_status=use_status, challenges=json.loads(challenges))

    def declare_targets(self, attacker, ids, name, count, accuracy, terrain, entrenched=False, spend=False,
                        firing_line=False, use_status=False, extra=False, challenges="[]"):
        self._save_action(Match.declare_attack, attacker, json.loads(ids), self.weapon(attacker, name),
                          count, accuracy, terrain=json.loads(terrain), entrenched=entrenched, spend=spend,
                          firing_line=firing_line, use_status=use_status, extra=extra, challenges=json.loads(challenges))

    def group_args(self, roll, terrain, damage):
        pending = self.match.pending_attack
        settled = json.loads(roll)
        if not pending or pending["values"] != settled["values"] or not pending.get("targets"):
            raise ValueError("Reopen the declared attack to apply its saved roll.")
        weapon = self.weapon(pending["attacker"], pending["weapon"])
        return weapon, settled["accuracy"], json.loads(terrain), json.loads(damage)

    def preview_group(self, roll, terrain, damage):
        return self.match.preview_targets(*self.group_args(roll, terrain, damage))

    def group_review(self, roll, terrain, damage):
        rows = self.preview_group(roll, terrain, damage)
        return rows, self.match.damage_response(rows)

    def finish_group(self, roll, terrain, damage, escape, respond=False):
        self._save_action(Match.resolve_targets, *self.group_args(roll, terrain, damage), respond=respond,
                          escape_form=self.forms[ZEONG_HEAD] if escape else None)

    def settle_roll(self, values_json, accuracy, mandatory, destroy=""):
        self._save_action(Match.save_attack_roll, json.loads(values_json), accuracy,
                          resolve_disarm=mandatory, destroy=destroy)

    def roll_extra_dice(self, values_json, accuracy):
        self._save_action(Match.roll_extra_dice, json.loads(values_json), accuracy)

    def use_reflexes(self, indices_json, accuracy, values_json):
        p = self.match.pending_attack
        if not p or p["values"] != json.loads(values_json):
            raise ValueError("Reopen the attack to use the saved roll.")
        self._save_action(Match.use_newtype_reflexes, json.loads(indices_json), accuracy)

    def roll_bonus(self, attacker, name, values_json):
        p = self.match.pending_attack
        return critical_bonus(self.unit(attacker).card.number, self.weapon(attacker, name), json.loads(values_json),
                           p["disarmed"] if p else "Disarm" in self.unit(attacker).statuses, attacker=self.unit(attacker))

    def weapon(self, attacker, name):
        weapon = next((w for w in self.attacks(attacker) if w.name == name), None)
        if weapon is None:
            raise ValueError("Choose a weapon on the attacking unit's card.")
        return weapon

    def finish_attack(self, attacker, target, values_json, accuracy, modifier, name, escape=False, destroy="", respond=False):
        p = self.match.pending_attack
        if not p or (p["attacker"], p["target"], p["weapon"], p["values"]) != (
                attacker, target, name, json.loads(values_json)):
            raise ValueError("Reopen the declared attack to apply its saved roll.")
        if (p["finalized"] or p.get("extra_roll")) and accuracy != p["accuracy"]:
            raise ValueError("Accuracy is locked after Disarm or extra dice.")
        self.attack(attacker, target, values_json, accuracy, modifier, name, escape, destroy, respond)

    def attack(self, attacker, target, values_json, accuracy, modifier, name, escape=False, destroy="", respond=False):
        weapon = self.weapon(attacker, name)
        hits = self.attack_hits(values_json, accuracy, self.unit(attacker).card.number)
        self._save_action(Match.resolve_attack, attacker, target, hits, timeline_cost=weapon.timeline, respond=respond,
                          modifier=modifier, note=name, weapon_bonus=self.roll_bonus(attacker, name, values_json), destroy=destroy,
                          escape_form=self.forms[ZEONG_HEAD] if escape else None)

    def score(self, player, phase, points, reason):
        self._save_action(Match.record_score, player, phase, points, reason)

    def cursor(self, phase, round_number):
        self._save_action(Match.set_cursor, phase, round_number)

    def finish(self, last_to_act):
        self._save_action(Match.finish, last_to_act)

    def upgrade(self, unit_id, key):
        self._save_action(cycle_upgrade, unit_id, key)

    def condition(self, unit_id, key):
        self._save_action(toggle_condition, unit_id, key)

    def service(self, unit_id, fields_json):
        fields = json.loads(fields_json)
        timeline = fields.pop("timeline", None)
        systems = [self.weapons[number] for number in fields.pop("launch_systems", [])]

        def apply(match):
            match.edit_unit(unit_id, **fields)
            for system in systems:
                match.deploy_remote_weapon(unit_id, system)
            if timeline is not None:
                phase, round_number, position = timeline
                unit = match.unit(unit_id)
                current = match.tokens(unit.player, unit.phase, unit.round).index(unit) + 1
                if (phase, round_number, position) != (unit.phase, unit.round, current):
                    match.move_token(unit_id, phase, round_number, position)

        self._save_action(apply)

    def schedule(self, unit_id, phase, round_number, position):
        self._save_action(Match.move_token, unit_id, phase, round_number, position)

    def _save_action(self, action, *args, **kwargs):
        if self.match.winner is not None:
            raise ValueError("This match is complete.")
        candidate = deepcopy(self.match)
        action(candidate, *args, **kwargs)
        if candidate == self.match:
            return
        self.revision = self.store.save(candidate, self.revision)
        self.match = candidate

    def reload_match(self):
        self.match, self.revision = self.store.load()

    def eligible_cards(self, side):
        return [n for n in REQUIREMENTS if access(self.match, side, n)[0]]

    def deck_state(self, side, number, zone, reveal):
        return json.dumps(deck_view(self.match, side, number, zone, reveal))

    def deck_action(self, side, action, number):
        self._save_action(change_deck, side, action, number)

    def undo(self):
        self.match, self.revision = self.store.undo(self.revision)

    def unit(self, unit_id):
        return self.match.unit(unit_id)

    def close(self):
        self.store.close()
