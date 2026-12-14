"""Printed non-combat damage. Players verify triggers and distances at the table."""
from dataclasses import dataclass

from .match import GARRISON, ZEONG, ZEONG_HEAD, whole_number


@dataclass(frozen=True)
class Ability:
    name: str
    amount: int
    hint: str
    energy: int = 0
    multiple: bool = False
    unit_only: bool = False
    relay: bool = False
    self_damage: bool = False
    command: bool = False


PRINTED = {
    "DX01-U02": Ability("Reactive Fire", 2, "Choose the enemy that ended its movement adjacent to Guncannon."),
    "DX01-U08": Ability("Tri-Star Assault", 3, "After combat damage, choose the enemy within Range 4 and sight that attacked another ally.", energy=1),
    "DX01-U11": Ability("Artillery Support", 1, "After combat damage, select every enemy within Range 3 and sight attacked by another ally in that attack.", multiple=True),
    "DX01-U12": Ability("Call to Arms", 2, "Choose another allied unit within 4 hexes of Musai, then an enemy unit within Range 2 of that ally.", energy=1, relay=True, unit_only=True, command=True),
    "ST01-U04": Ability("Char Kick", 1, "After this unit Dashes, choose an adjacent enemy."),
    "ST01-U06": Ability("Hunter’s Edge", 1, "Push an adjacent enemy 2 at the table, then deal damage to it.", energy=1, command=True),
    "ST01-U03": Ability("Alaya-Vijnana Exertion", 3, "Deal damage to this unit, then Move 2 at the table if still deployed.", self_damage=True, command=True),
    "EX01-U03": Ability("Blitzing Slash", 1, "After moving, select every enemy this unit moved adjacent to.", energy=1, multiple=True),
}
OTHER = Ability("Other ability", 0, "Enter damage before Judgement and Shields. Verify the trigger and any other costs at the table.")


def damage_abilities(unit):
    options = [PRINTED[unit.card.number]] if unit.card.number in PRINTED else []
    if unit.card.number == "EX02-U03" and "EX02-U03A" in unit.remote_weapon_hp:
        options.extend((
            Ability("Beam Saber Drones", 1, "After deploying or repositioning Iśvara B Type, choose an adjacent enemy unit.", unit_only=True),
            Ability("Beam Saber splash", 2, "After a Beam Saber critical, select every enemy adjacent to Iśvara B Type.", multiple=True),
        ))
    return options + [OTHER]


REPAIRS = {
    "DX01-U05": Ability("Emergency Repairs", 0, "Choose another damaged ally within Range 3.", energy=1),
    "DX01-U06": Ability("Battlefield Assistance", 2, "Choose another damaged ally within 4 hexes.", energy=1),
}


def ability_options(unit):
    repair = REPAIRS.get(unit.card.number)
    return ([repair] if repair else []) + damage_abilities(unit)


def ability_plan(match, actor_id, name, weapons):
    repair = REPAIRS.get(match.unit(actor_id).card.number)
    if repair and repair.name == name:
        return RepairPlan(match, actor_id)
    return DirectDamage(match, actor_id, name, weapons)


class RepairPlan:
    """One Command. The player verifies range and activation timing at the table."""
    repair = True

    def __init__(self, match, actor_id):
        self.match = match
        self.actor = match.unit(actor_id)
        self.ability = REPAIRS.get(self.actor.card.number)
        if not self.ability:
            raise ValueError("This unit has no repair ability.")
        self._check_actor()

    def _check_actor(self):
        if self.match.pending_attack:
            raise ValueError("Finish or undo the declared attack before repairing.")
        self.match._require_deployed_action(self.actor)

    @property
    def amount(self):
        if self.actor.card.number == "DX01-U05":
            return self.match.rescue_count(self.actor.player)
        return self.ability.amount

    @property
    def description(self):
        effect = f"Repair up to {self.amount} HP"
        if self.actor.card.number == "DX01-U05":
            effect += f" · Garrisons rescued by P{self.actor.player + 1}: {self.amount}"
        return f"{effect} · 1 Energy · No TL cost · Once per activation"

    @property
    def targets(self):
        return {str(u.id): (u, None) for u in self.match.units
                if u.player == self.actor.player and u.id != self.actor.id
                and u.operational and 0 < u.hp < u.card.hp}

    def _resolve(self, key):
        self._check_actor()
        self.match.check_command(self.actor.id, self.ability.name)
        if not self.amount:
            raise ValueError("Rescue a Garrison first. Each rescue adds 1 HP to Emergency Repairs.")
        if self.actor.energy < self.ability.energy:
            raise ValueError(f"{self.ability.name} requires 1 Energy.")
        targets = self.targets
        if not targets:
            raise ValueError("No other deployed ally needs repairs.")
        if key not in targets:
            raise ValueError("Choose one damaged, deployed ally.")
        target, _ = targets[key]
        return target, min(target.card.hp, target.hp + self.amount)

    def preview(self, key):
        target, hp = self._resolve(key)
        return (f"{target.label} · HP {target.hp} → {hp} / {target.card.hp} (+{hp - target.hp})"
                f" · {self.actor.label} · Energy {self.actor.energy} → {self.actor.energy - self.ability.energy}")

    def apply(self, key):
        target, hp = self._resolve(key)
        self.match.record_command(self.actor.id, self.ability.name)
        self.actor.energy -= self.ability.energy
        target.hp = hp


# Printed Zeon trait, not pilot, faction appearance or player side.
ZEON = {ZEONG, ZEONG_HEAD, "ST01-U04", "DX01-U07", "DX01-U08", "DX01-U10", "DX01-U11", "DX01-U12"}


@dataclass(frozen=True)
class DirectResult:
    key: str
    unit_id: int
    remote: bool
    blocked: int
    damage: int
    lethal: bool
    can_escape: bool
    summary: str
    fracture_bonus: int = 0


class DirectDamage:
    """A fresh plan is built from the current match for preview and again for commit."""

    repair = False

    def __init__(self, match, actor_id, name, weapons):
        self.match = match
        if match.pending_attack:
            raise ValueError("Finish or undo the declared attack before recording ability damage.")
        self.actor = match.unit(actor_id)
        match._require_deployed_action(self.actor)
        self.ability = a = next((item for item in damage_abilities(self.actor) if item.name == name), None)
        if a is None:
            raise ValueError("Choose an ability available to this unit.")
        allies = [u for u in match.units if u.operational and u.player == self.actor.player]
        self.dealers = [u for u in allies if u.id != actor_id] if a.relay else [self.actor]
        self.zeong = next((u for u in allies if u.card.number in (ZEONG, ZEONG_HEAD)), None)
        self.targets = {}
        if a.self_damage:
            self.targets[str(actor_id)] = (self.actor, None)
        else:
            for unit in match.units:
                if not unit.operational or unit.player == self.actor.player:
                    continue
                self.targets[str(unit.id)] = (unit, None)
                if not a.unit_only:
                    for number in unit.remote_weapon_hp:
                        if number in weapons:
                            self.targets[f"{unit.id}:{number}"] = (unit, weapons[number])
            if not a.unit_only:
                self.targets["0"] = (GARRISON, None)

        self.assisted_response = bool(match.activation and a.name in ("Tri-Star Assault", "Artillery Support"))
        if self.assisted_response:
            keys = match.response_targets(actor_id)
            self.targets = {key: self.targets[key] for key in keys if key in self.targets}

    def judgement(self, dealer_id):
        dealer = next((u for u in self.dealers if u.id == dealer_id), None)
        if dealer is None:
            raise ValueError("Choose another deployed allied unit to deal damage.")
        if self.ability.self_damage or not self.zeong or dealer.card.number not in ZEON:
            return ""
        if dealer.id == self.zeong.id:
            return "Judgement of Zeon · +1 damage"
        return f"Judgement of Zeon · Is {dealer.label} within 4 hexes of {self.zeong.label}?"

    def needs_range(self, dealer_id):
        return bool(self.judgement(dealer_id)) and dealer_id != self.zeong.id

    def preview(self, dealer_id, keys, near=-1, amount=0):
        a = self.ability
        if self.assisted_response:
            eligible = self.match.response_targets(self.actor.id)
            if not eligible or any(key not in eligible for key in keys):
                raise ValueError(f"{a.name} requires an unused Response to the last attack.")
        if a.command:
            self.match.check_command(self.actor.id, a.name)
        if self.actor.energy < a.energy:
            raise ValueError(f"{a.name} requires {a.energy} Energy.")
        question = self.judgement(dealer_id)
        if not keys or (not a.multiple and len(keys) != 1):
            raise ValueError("Choose at least one target." if a.multiple else "Choose one target.")
        if len(set(keys)) != len(keys) or any(key not in self.targets for key in keys):
            raise ValueError("Choose each eligible target only once.")
        if question and dealer_id != self.zeong.id and near not in (0, 1):
            raise ValueError("Confirm whether the damage dealer is within 4 hexes of Zeong.")
        bonus = int(bool(question) and (dealer_id == self.zeong.id or near == 1))
        base = a.amount or whole_number(amount, "Ability damage", 1, 99)
        incoming = base + bonus
        rows = []
        for key in keys:
            unit, system = self.targets[key]
            hp = unit.remote_weapon_hp[system.number] if system else unit.hp
            # No combat hit calculation, Fracture, criticals or Disarm for ability damage.
            blocked = min(incoming, unit.shield_active) if not system else 0
            damage = incoming - blocked
            lethal = 0 < damage and damage >= hp
            escape = bool(lethal and not system and unit is not GARRISON and unit.can_escape)
            label = f"{unit.label} · {system.name}" if system else unit.label
            outcome = f"HP {hp} → {max(0, hp - damage)}"
            if lethal:
                if system:
                    outcome = f"RWS defeated · +{system.vp} VP"
                elif unit is GARRISON:
                    outcome = "Garrison defeated · +2 VP"
                else:
                    outcome = unit.defeat_summary
            note = " +1 Judgement" if bonus else ""
            summary = f"{label} · {base}{note} − {blocked} Shields = {damage} damage · {outcome}"
            rows.append(DirectResult(key, unit.id, bool(system), blocked, damage, lethal, escape, summary))
        return rows

    def apply(self, dealer_id, keys, near=-1, amount=0, *, escape_form=None):
        rows = self.preview(dealer_id, keys, near, amount)
        if escape_form is not None:
            escape = next((r for r in rows if r.can_escape), None)
            if not escape:
                raise ValueError("Emergency Escape is unavailable.")
            self.match.unit(escape.unit_id).validate_escape(escape_form)
        dealer = self.match.unit(dealer_id)
        if self.ability.command:
            self.match.record_command(self.actor.id, self.ability.name)
        if self.assisted_response:
            self.match.consume_response(self.actor.id, any(r.key == "0" and r.lethal for r in rows))
        else:
            self.match.responses.clear()
        self.actor.energy -= self.ability.energy
        note = f"{self.actor.label} / {self.ability.name}"
        if self.ability.relay:
            note += f" / {dealer.label}"
        # Resolve explicitly hit RWS before a defeated parent returns them to supply.
        for row in sorted(rows, key=lambda r: not r.remote):
            unit, system = self.targets[row.key]
            if system:
                self.match.adjust_remote_weapon_hp(unit.id, system, -row.damage)
            else:
                self.match._apply_damage(dealer, unit, row, self.match.phase, note,
                                         escape_form if row.can_escape else None, "")
        self.match._prune_responses()
        return rows
