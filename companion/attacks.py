"""Published weapon data and attack-roll adjudication."""

import json
from dataclasses import dataclass

from .activation import LONG_RANGE, SATURATED
from .catalog import ASSETS, load_unit_forms, unique_keys


MAX_DICE = 60


@dataclass(frozen=True)
class AttackModifiers:
    strength: int = 0
    energy: int = 0
    summary: str = ""
    accuracy: int = 0


@dataclass(frozen=True)
class Attack:
    name: str
    timeline: int
    range: int | str
    strength: int
    bounds: tuple[float, float, float, float]
    accuracy: int = 0
    critical_damage: int = 0
    target_mode: str = "single"
    strength_rule: str = ""
    energy_option: str = ""
    critical_cap: int = 1
    pattern_size: int = 7
    ignore_los: bool = False

    @property
    def objective_check(self):
        return self.strength_rule == "entrenched"

    @property
    def energy_prompt(self):
        if self.energy_option == "long_range":
            return "Long Range Assault · Range +3 and ignore line of sight this activation"
        if self.energy_option == "arm_boost":
            return "Arm cannon · +2 Strength for this attack"
        return ""

    @property
    def details(self):
        text = f"TL {self.timeline}  ·  Range {self.range}  ·  Strength {self.strength}"
        if self.accuracy:
            text += f"  ·  Accuracy {self.accuracy:+d} included"
        if self.critical_damage:
            text += f"  ·  Critical damage +{self.critical_damage}"
            if self.critical_cap > 1:
                text += f" each (max +{self.critical_cap * self.critical_damage})"
        return text

    def modifiers(self, targets, *, attacker=None, entrenched=False, spend=False, commands=()):
        """Preview the shared pool without changing the match or spending Energy."""
        if entrenched and not self.objective_check:
            raise ValueError("Entrenched does not apply to this weapon.")
        if spend and not self.energy_option:
            raise ValueError("This weapon has no optional Energy cost.")
        cards = [target.card for target in targets if target.id != 0]
        strength = 0
        notes = []
        if self.strength_rule in ("speed", "fight_to_end") and attacker is None:
            raise ValueError("Select an attacker to calculate its printed Strength bonus.")
        if self.strength_rule == "high_vp":
            strength = 3 if any(c.vp >= 9 for c in cards) else 0
            if targets:
                notes.append("+3 Strength vs 9+ VP" if strength else "No bonus · Target below 9 VP")
            else:
                notes.append("+3 Strength against targets worth 9+ VP")
        elif self.strength_rule == "carrier":
            strength = 3 if any(c.is_carrier for c in cards) else 0
            if targets:
                notes.append("+3 Strength vs Carrier" if strength else "No bonus · Non-Carrier target")
            else:
                notes.append("+3 Strength against Carriers")
        elif self.strength_rule == "fight_to_end":
            damage = attacker.card.hp - attacker.hp
            strength = int(damage >= 6) + int(damage >= 12)
            notes.append(f"Fight to the End +{strength} Strength")
        elif self.strength_rule == "exploit_weakness":
            strength = 2 if any(t.statuses for t in targets) else 0
            notes.append(f"Exploit Weakness +{strength} Strength" if targets else "+2 Strength vs status")
        elif self.strength_rule == "speed":
            strength = attacker.speed
            notes.append(f"Speed +{strength} Strength")
        elif entrenched:
            strength = 2
            notes.append("Entrenched +2 Strength")
        if spend and self.energy_option == "arm_boost":
            strength += 2
            notes.append("Arm cannon +2 Strength")
        long_range = self.energy_option == "long_range" and LONG_RANGE in commands
        if long_range or (spend and self.energy_option == "long_range"):
            notes.append(f"Range {self.range + 3} · Ignore line of sight")
        saturated = self.target_mode == "saturated" and len(targets) > 1
        cost = int(spend and not long_range) + int(saturated and SATURATED not in commands)
        if cost:
            notes.append(f"Spend {cost} Energy")
        return AttackModifiers(strength, cost, "  ·  ".join(notes))

    @property
    def target_limit(self):
        return {"single": 1, "area": self.pattern_size, "adjacent": 7, "saturated": 2}[self.target_mode]

    @property
    def targeting_hint(self):
        if self.target_mode == "saturated":
            return "Saturated Fire · Choose a second enemy in Range 3 to spend 1 Energy."
        if self.target_mode == "adjacent":
            return "Include the target and every enemy adjacent to it. Check range and sight to the primary target."
        if self.ignore_los:
            return "Choose one enemy in range. Ignore line of sight."
        if self.target_mode == "area":
            return "Area attack · Include every eligible enemy in the printed pattern. Ignore units and Garrisons for line of sight."
        return "Choose one enemy in range and line of sight."


def load_attacks(catalog, directory=ASSETS):
    records = json.loads((directory / "attacks.json").read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    forms = load_unit_forms(catalog, directory, check_images=False)
    if not isinstance(records, dict) or records.keys() - catalog.keys() - forms.keys():
        raise ValueError("Attack profiles must be keyed by playable Unit Card number.")
    attacks = {}
    for number, entries in records.items():
        if not isinstance(entries, list) or not entries:
            raise ValueError(f"{number}: expected a list of printed attacks.")
        profiles = []
        for item in entries:
            try:
                name, timeline, attack_range, strength, bounds = (
                    item[key] for key in ("name", "timeline", "range", "strength", "bounds")
                )
                left, top, right, bottom = bounds
                mode = item.get("target_mode", "single")
                pattern = item.get("pattern_size", 7)
                ignore_los = item.get("ignore_los", False)
                accuracy = item.get("accuracy", 0)
                critical_damage = item.get("critical_damage", 0)
                cap = item.get("critical_cap", 1)
                rule = item.get("strength_rule", "")
                option = item.get("energy_option", "")
                if (not isinstance(name, str) or not name.strip()
                        or type(timeline) is not int or timeline < 0
                        or (attack_range != "SP" and (type(attack_range) is not int or attack_range < 1))
                        or type(strength) is not int or not 1 <= strength <= MAX_DICE
                        or mode not in ("single", "area", "adjacent", "saturated")
                        or type(pattern) is not int or not 1 <= pattern <= 9
                        or ("pattern_size" in item and mode != "area")
                        or type(ignore_los) is not bool or (ignore_los and mode != "single")
                        or rule not in ("", "high_vp", "carrier", "entrenched",
                                        "fight_to_end", "exploit_weakness", "speed")
                        or option not in ("", "long_range", "arm_boost")
                        or (option == "long_range" and attack_range == "SP")
                        or type(cap) is not int or cap < 1
                        or type(accuracy) is not int or not -99 <= accuracy <= 99
                        or type(critical_damage) is not int or critical_damage < 0
                        or not (0 <= left < right <= 1 and 0 <= top < bottom <= 1)):
                    raise ValueError
            except (KeyError, TypeError, ValueError):
                raise ValueError(f"{number}: invalid attack profile.") from None
            profiles.append(Attack(name, timeline, attack_range, strength, tuple(bounds), accuracy,
                                   critical_damage, mode, rule, option, cap, pattern, ignore_los))
        attacks[number] = tuple(profiles)
    return attacks


def critical_threshold(card_number):
    return 7 if card_number == "ST01-U02" else 9


@dataclass(frozen=True)
class RollEffect:
    status: str = ""
    gain_energy: bool = False
    destroy: bool = False
    push: int = 0
    deactivate_shields: bool = False
    upgrade: str = ""
    reminder: str = ""
    extra_dice: int = 0
    repeat: bool = False

    def notice(self, target):
        notes = []
        if self.gain_energy:
            notes.append("Attacker +1 Energy")
        if self.upgrade:
            notes.append(f"Attacker +1 {self.upgrade.title()} upgrade")
        if self.extra_dice:
            notes.append(f"After rerolls · Roll {self.extra_dice} extra dice once")
        if self.reminder:
            notes.append(self.reminder)
        if target.id:
            if self.deactivate_shields:
                notes.append("Deactivate all Shields")
            if self.status:
                notes.append("Fracture after damage" if self.status == "Fracture" else self.status)
            if self.push and not target.card.is_carrier:
                if target.card.number == "DX01-U03":
                    notes.append(f"Push {self.push} unless Entrenched (on or adjacent to an Objective)")
                else:
                    notes.append(f"Push {self.push} at the table")
        return " · ".join(notes)


# Key by both printing and weapon so saved declarations also use the current rules.
CRITICAL_EFFECTS = {
    ("ST01-U01", "Vulcan Guns"): RollEffect(extra_dice=2),
    ("ST01-U02", "Beam Saber"): RollEffect(reminder="After damage · Move 2 ignoring Engagement"),
    ("ST01-U03", "Rex Claws"): RollEffect(status="Slow"),
    ("ST01-U04", "Heat Hawk"): RollEffect(status="Fracture"),
    ("ST01-U05", "Heat Rod"): RollEffect(status="Disarm"),
    ("ST01-U06", "Handguns"): RollEffect(reminder="After damage · Repeat at TL 0 once at the table", repeat=True),
    ("PA01-U01", "Beam Saber"): RollEffect(status="Fracture"),
    ("PA01-U01", "Beam Rifle"): RollEffect(status="Disarm"),
    ("PA01-U02", "240mm Low-Recoil Cannon"): RollEffect(status="Fracture"),
    ("PA01-U03", "120mm Low-Recoil Cannons"): RollEffect(status="Disarm"),
    ("EX01-U01", "Beam Saber"): RollEffect(upgrade="strength"),
    ("EX01-U03", "Twin-Barreled Grenade Launcher"): RollEffect(status="Slow"),
    ("EX01-U03", "Beam Rifle"): RollEffect(upgrade="speed"),
    ("EX02-U01", "Beam Sabers"): RollEffect(reminder="After damage · Repeat at TL 0 once at the table", repeat=True),
    ("EX02-U02", "Beak Foot"): RollEffect(extra_dice=2),
    ("EX02-U02", "Beam Arquebus"): RollEffect(deactivate_shields=True, reminder="After damage · Move 2 ignoring Engagement"),
    ("EX02-U03", "Shackle Claw"): RollEffect(status="Disarm", reminder="Move 1 toward target ignoring terrain"),
    ("EX02-U03", "Beam Saber"): RollEffect(reminder="Check Iśvara splash at the table"),
    ("DX01-U01", "Beam Rifle"): RollEffect(status="Fracture"),
    ("DX01-U02", "240mm Low-Recoil Cannon"): RollEffect(status="Disarm"),
    ("DX01-U02", "Beam Rifle"): RollEffect(gain_energy=True, push=2),
    ("DX01-U03", "120mm Low-Recoil Cannons"): RollEffect(status="Disarm"),
    ("DX01-U04", "Beam Spray Gun"): RollEffect(push=1),
    ("DX01-U04", "Beam Saber"): RollEffect(destroy=True),
    ("DX01-U05", "180mm Cannon"): RollEffect(gain_energy=True),
    ("DX01-U07", "Knuckle Shield"): RollEffect(push=2),
    ("DX01-U08", "Heat Saber"): RollEffect(status="Slow"),
    ("DX01-U09", "Waist Mega Particle Cannon"): RollEffect(status="Slow"),
    ("DX01-U10", "Heat Hawk"): RollEffect(status="Disarm"),
    ("DX01-U10", "Machine Gun"): RollEffect(push=2),
    ("DX01-U11", "120mm Machine Gun"): RollEffect(status="Disarm"),
}
AFTER_ROLL_EFFECTS = {
    ("ST01-U01", "Beam Saber"): RollEffect(deactivate_shields=True),
    ("ST01-U04", "Zaku Bazooka"): RollEffect(reminder="After damage · Dash at TL 0 at the table"),
    ("EX02-U02", "Beam Arquebus"): RollEffect(deactivate_shields=True),
    ("EX02-U03", "Shackle Claw"): RollEffect(reminder="Move 1 toward target ignoring terrain"),
    ("DX01-U02", "Beam Rifle"): RollEffect(push=2),
    ("DX01-U08", "Giant Bazooka"): RollEffect(destroy=True),
}


def roll_effect(card_number, attack):
    if not attack or attack["values"] is None:
        return RollEffect()
    key = card_number, attack["weapon"]
    if not attack["disarmed"] and any(v >= critical_threshold(card_number) for v in attack["values"]):
        if key in CRITICAL_EFFECTS:
            effect = CRITICAL_EFFECTS[key]
            if effect.repeat and attack.get("repeat"):
                return RollEffect()
            return effect
    return AFTER_ROLL_EFFECTS.get(key, RollEffect())


def critical_bonus(card_number, weapon, values, disarmed, *, attacker=None):
    """Printed damage bonuses trigger once unless the weapon counts individual criticals."""
    if disarmed:
        return 0
    criticals = sum(face >= critical_threshold(card_number) for face in values)
    if criticals and attacker is not None:
        # Deactivation flips a Shield but does not remove its Upgrade token.
        shields = attacker.shield_active + attacker.shield_spent
        if card_number == "EX01-U01" and weapon.name == "Beam Magnum":
            return min(4, shields + attacker.speed + attacker.strength)
        if card_number == "EX01-U02" and weapon.name == "Armored Frame":
            return min(4, shields)
    return weapon.critical_damage * min(criticals, weapon.critical_cap)


def die_result(face, accuracy, card_number=None):
    if not 1 <= face <= 10:
        raise ValueError("Attack dice have faces 1 through 10.")
    if face >= critical_threshold(card_number):
        return "critical"
    if face != 1 and face + accuracy >= 4:
        return "hit"
    return "miss"
