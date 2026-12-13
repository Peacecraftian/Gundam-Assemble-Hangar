"""Published weapon data and attack-roll adjudication."""

import json
from dataclasses import dataclass

from .catalog import ASSETS, load_unit_forms, unique_keys


MAX_DICE = 60


@dataclass(frozen=True)
class AttackModifiers:
    strength: int = 0
    energy: int = 0
    summary: str = ""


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

    def modifiers(self, targets, *, entrenched=False, spend=False):
        """Preview the shared pool without changing the match or spending Energy."""
        if entrenched and not self.objective_check:
            raise ValueError("Entrenched does not apply to this weapon.")
        if spend and not self.energy_option:
            raise ValueError("This weapon has no optional Energy cost.")
        cards = [target.card for target in targets if target.id != 0]
        strength = 0
        notes = []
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
        elif entrenched:
            strength = 2
            notes.append("Entrenched +2 Strength")
        if spend and self.energy_option == "arm_boost":
            strength += 2
            notes.append("Arm cannon +2 Strength")
        if spend and self.energy_option == "long_range":
            notes.append(f"Range {self.range + 3} · Ignore line of sight")
        cost = int(spend) + int(len(targets) > 1 and self.target_mode == "saturated")
        if cost:
            notes.append(f"Spend {cost} Energy")
        return AttackModifiers(strength, cost, "  ·  ".join(notes))

    @property
    def target_limit(self):
        return {"single": 1, "area": 7, "saturated": 2}[self.target_mode]

    @property
    def targeting_hint(self):
        if self.target_mode == "saturated":
            return "Saturated Fire · Choose a second enemy in Range 3 to spend 1 Energy."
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
                accuracy = item.get("accuracy", 0)
                critical_damage = item.get("critical_damage", 0)
                cap = item.get("critical_cap", 1)
                rule = item.get("strength_rule", "")
                option = item.get("energy_option", "")
                if (not isinstance(name, str) or not name.strip()
                        or type(timeline) is not int or timeline < 0
                        or (attack_range != "SP" and (type(attack_range) is not int or attack_range < 1))
                        or type(strength) is not int or not 1 <= strength <= MAX_DICE
                        or mode not in ("single", "area", "saturated")
                        or rule not in ("", "high_vp", "carrier", "entrenched")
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
                                   critical_damage, mode, rule, option, cap))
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

    def notice(self, target):
        notes = []
        if self.gain_energy:
            notes.append("Attacker +1 Energy")
        if target.id:
            if self.status:
                notes.append("Fracture after damage" if self.status == "Fracture" else self.status)
            if self.push and not target.card.is_carrier:
                notes.append(f"Push {self.push} at the table")
        return " · ".join(notes)


# Key by both printing and weapon so saved declarations also use the current rules.
CRITICAL_EFFECTS = {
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
    ("DX01-U02", "Beam Rifle"): RollEffect(push=2),
    ("DX01-U08", "Giant Bazooka"): RollEffect(destroy=True),
}


def roll_effect(card_number, attack):
    if not attack or attack["values"] is None:
        return RollEffect()
    key = card_number, attack["weapon"]
    if not attack["disarmed"] and any(v >= critical_threshold(card_number) for v in attack["values"]):
        if key in CRITICAL_EFFECTS:
            return CRITICAL_EFFECTS[key]
    return AFTER_ROLL_EFFECTS.get(key, RollEffect())


def critical_bonus(card_number, weapon, values, disarmed):
    """Printed damage bonuses trigger once unless the weapon counts individual criticals."""
    if disarmed:
        return 0
    criticals = sum(face >= critical_threshold(card_number) for face in values)
    if card_number == "ST01-U02" and weapon.name == "Twin Buster Rifle":
        return min(4, criticals)
    return weapon.critical_damage * min(criticals, weapon.critical_cap)


def die_result(face, accuracy, card_number=None):
    if not 1 <= face <= 10:
        raise ValueError("Attack dice have faces 1 through 10.")
    if face >= critical_threshold(card_number):
        return "critical"
    if face != 1 and face + accuracy >= 4:
        return "hit"
    return "miss"
