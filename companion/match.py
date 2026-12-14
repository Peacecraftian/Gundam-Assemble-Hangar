import json
from secrets import randbelow
from dataclasses import asdict, dataclass, field, replace

from .activation import Activation, ANNIHILATE, COMMANDS, CHECKMATE, LONG_RANGE, SATURATED
from .catalog import ROUNDS, Card, UnitForm
from .decks import FACTIONS, PlayerDeck
from .attacks import MAX_DICE, critical_bonus, critical_threshold, die_result, roll_effect


ZEONG = "DX01-U09"
ZEONG_HEAD = "DX01-U09A"


STATUS_EFFECTS = ("Disarm", "Fracture", "Slow")
COUNTED_UPGRADES = ("speed", "strength")
UPGRADES = ("shield_active", "shield_spent", *COUNTED_UPGRADES)
SHIELD_SLOTS = 5
UPGRADE_LABELS = {"strength": "Strength", "speed": "Speed",
                  "shield_active": "Active Shield", "shield_spent": "Inactive Shield"}
SHIELD_STATES = ("empty", "active", "spent")
UNIT_DEFEAT = "Unit defeat"
GARRISON_DEFEAT = "Garrison defeat"
GARRISON_RESCUE = "Garrison rescue"
GARRISON_POINTS = 2
RESCUE_MANEUVER = "Rescue Maneuver"
MINE_CLUSTER = "Mine Cluster"
THRUSTERS = "Mine Pack Thrusters"
MINE_REMOVED = "Mine removed"


@dataclass(frozen=True)
class GarrisonTarget:
    id: int = 0  # Roster IDs start at 1.
    label: str = "Enemy Garrison"
    hp: int = 1
    shield_active: int = 0
    statuses: tuple = ()


GARRISON = GarrisonTarget()


def whole_number(value, label, minimum=None, maximum=None):
    try:
        if type(value) not in (int, str):
            raise ValueError
        number = int(value)
    except ValueError:
        raise ValueError(f"{label} must be a whole number.") from None
    if minimum is not None and number < minimum:
        raise ValueError(f"{label} must be at least {minimum}.")
    if maximum is not None and number > maximum:
        raise ValueError(f"{label} must be at most {maximum}.")
    return number


def attack_damage(hits, modifier, active_shields):
    """Resolve table-adjusted damage before consuming only the Shields it reaches."""
    hits = whole_number(hits, "Hits", 0, 60)
    modifier = whole_number(modifier, "Damage modifier", -99, 99)
    active_shields = whole_number(active_shields, "Active Shields", 0)
    incoming = max(0, hits + modifier)
    blocked = min(incoming, active_shields)
    return blocked, incoming - blocked


def cycle_upgrade(match, unit_id, key):
    """Acquire one upgrade, wrapping 8 to 0, without reactivating spent Shields."""
    if key not in (*COUNTED_UPGRADES, 'shields'):
        raise ValueError('Select an upgrade.')
    if match.winner is not None:
        return
    unit = match.unit(unit_id)
    unit.require_enabled()
    if key != 'shields':
        setattr(unit, key, 0 if getattr(unit, key) >= 8 else getattr(unit, key) + 1)
        return
    total = unit.shield_active + unit.shield_spent
    if total >= 8:
        unit.shield_active = unit.shield_spent = 0
        unit.shield_slots = ['empty'] * SHIELD_SLOTS
    else:
        slots = list(unit.shields)
        if 'empty' in slots:
            slots[slots.index('empty')] = 'active'
        unit.shield_active += 1
        unit.shield_slots = slots


def toggle_condition(match, unit_id, status):
    match.adjust_unit_counter(unit_id, status, -1 if status in match.unit(unit_id).statuses else 1)


@dataclass(frozen=True)
class CombatDamage:
    incoming: int
    fracture_bonus: int
    blocked: int
    damage: int


@dataclass(frozen=True)
class TargetResult:
    target_id: int
    hits: int
    accuracy: int
    damage: CombatDamage
    lethal: bool
    can_escape: bool
    status: str
    summary: str


@dataclass(frozen=True)
class DamageResponse:
    hint: str = ""
    tokens: tuple[int, ...] = ()
    draw: bool = False
    slow_target: int = 0

    @property
    def label(self):
        if self.slow_target:
            return "Apply + Slow · 1 Energy"
        if self.tokens:
            return "Apply + Stunning Shot"
        return "Apply + Draw 1" if self.draw else ""

    def validate(self):
        if not self.label:
            raise ValueError("This after-damage Response is unavailable.")
        return self


def combat_damage(hits, modifier, shields, fractured=False, weapon_bonus=0):
    # Reuse the original public input validation; the Fracture bonus is an effect,
    # not extra hits or part of the manually entered modifier's -99..99 limit.
    attack_damage(hits, modifier, shields)
    incoming = max(0, int(hits) + int(modifier) + whole_number(weapon_bonus, 'Weapon damage bonus', 0))
    bonus = 3 if fractured and incoming >= 3 else 0
    blocked = min(incoming + bonus, int(shields))
    return CombatDamage(incoming, bonus, blocked, incoming + bonus - blocked)



def preview_damage(target, hits, modifier, weapon_bonus=0, destroy="", *, deactivate_shields=False):
    shields = 0 if deactivate_shields else target.shield_active - int(destroy == "shield_active")
    return combat_damage(hits, modifier, shields, "Fracture" in target.statuses, weapon_bonus)


@dataclass
class Unit:
    id: int
    player: int
    slot: int
    card: Card
    hp: int
    phase: int = 1
    round: int = 1
    stack: int = 0
    energy: int = 0
    deployed: bool = False
    statuses: list[str] = field(default_factory=list)
    shield_active: int = 0
    shield_spent: int = 0
    speed: int = 0
    strength: int = 0
    note: str = ""
    shield_slots: list[str] | None = None
    remote_weapon_hp: dict[str, int] = field(default_factory=dict)
    # Disabled Carriers remain deployed on the board (Core Rules v1.3, p. 46).
    disabled: bool = False
    # Snapshot the actual starting card, including its printed stats, across a transformation.
    original_card: Card | None = None
    mines_deployed: int = 0

    @property
    def mine_supply(self):
        return 6 - self.mines_deployed

    @property
    def can_escape(self):
        return self.operational and self.card.number == ZEONG and self.energy >= 1

    @property
    def is_zeong_head(self):
        return self.card.number == ZEONG_HEAD

    def validate_escape(self, form):
        if not (self.can_escape and isinstance(form, UnitForm)
                and form.number == ZEONG_HEAD and form.parent == self.card.number):
            raise ValueError("Emergency Escape requires a deployed Zeong with 1 Energy.")

    @property
    def operational(self):
        return self.deployed and not self.disabled

    @property
    def deployment_label(self):
        return "Disabled" if self.disabled else "Deployed" if self.deployed else "Reserve"

    @property
    def fueled(self):
        return self.card.number == "DX01-U03"

    def deploy(self):
        self.require_enabled()
        if not self.deployed and self.fueled:
            self.energy += 1
        self.deployed = True

    @property
    def defeat_penalty(self):
        if self.card.is_carrier:
            return 0
        return 1 if self.card.number in ("DX01-U04", "DX01-U07") else 2

    @property
    def defeat_summary(self):
        if self.can_escape:
            return "Emergency Escape available · 1 Energy or normal defeat"
        if self.is_zeong_head:
            return f"Vengeful Echo · +{self.card.vp} VP · Zeong to Reserve / TL +{self.defeat_penalty}"
        if self.card.is_carrier:
            return f"DISABLED · +{self.card.vp} VP · Remove Timeline token"
        rule = "Basic Model · " if self.defeat_penalty == 1 else ""
        return f"DEFEAT · +{self.card.vp} VP · Reserve / {rule}TL +{self.defeat_penalty} / HP restored"

    def require_enabled(self):
        if self.disabled:
            raise ValueError("This Carrier is disabled for the rest of the match.")

    @property
    def label(self):
        return f"#{self.slot} {self.card.name}"

    @property
    def shields(self):
        if self.shield_slots is not None:
            return tuple(self.shield_slots)
        active = min(self.shield_active, SHIELD_SLOTS)
        spent = min(self.shield_spent, SHIELD_SLOTS - active)
        return ("active",) * active + ("spent",) * spent + ("empty",) * (SHIELD_SLOTS - active - spent)

    @property
    def extra_shields(self):
        return self.shield_active - self.shields.count("active"), self.shield_spent - self.shields.count("spent")


@dataclass
class ScoreEntry:
    player: int
    phase: int
    points: int
    reason: str
    rescue: bool = False


@dataclass
class Match:
    players: list[str]
    scenario: str
    phases: int
    units: list[Unit]
    phase: int = 1
    round: int = 1
    scores: list[ScoreEntry] = field(default_factory=list)
    winner: int | None = None
    scenario_id: str | None = None

    pending_attack: dict | None = None
    # Remaining after-damage Responses by roster ID, with the eligible target keys.
    responses: dict[str, list[str]] = field(default_factory=dict)
    activation: Activation | None = None
    decks: list[PlayerDeck] = field(default_factory=lambda: [PlayerDeck(), PlayerDeck()])

    @classmethod
    def new(cls, players, scenario, phases, rosters, catalog, *, scenario_id=None):
        players = [player.strip() for player in players]
        if len(players) != 2 or not all(players):
            raise ValueError("Enter a name for both players.")
        phases = whole_number(phases, "Phase count", minimum=1)
        if len(rosters) != 2 or not all(rosters):
            raise ValueError("Add at least one published unit to each squad.")
        match = cls(players, scenario.strip(), phases, [], scenario_id=scenario_id)
        for player, roster in enumerate(rosters):
            added = set()
            for slot, card_number in enumerate(roster, 1):
                if card_number not in catalog:
                    raise ValueError(f"{card_number} is unavailable in the published catalog.")
                card = catalog[card_number]
                if not card.can_add_to(added):
                    raise ValueError(f"{card.name} [{card.number}] can only appear once in the same squad.")
                added.add(card_number)
                stack = len(match.tokens(player, 1, card.timeline))
                match.units.append(
                    Unit(len(match.units) + 1, player, slot, card, card.hp, round=card.timeline, stack=stack)
                )
        return match

    def to_json(self):
        payload = asdict(self)
        if not any(deck.cards for deck in self.decks):
            del payload["decks"]
        if self.activation is None:
            del payload["activation"]
        if not self.responses:
            del payload["responses"]
        if self.pending_attack is None:
            del payload['pending_attack']
        if self.scenario_id is None:
            del payload["scenario_id"]
        for unit in payload["units"]:
            if unit["original_card"] is None:
                del unit["original_card"]
            if not unit["mines_deployed"]:
                del unit["mines_deployed"]
            if not unit["disabled"]:
                del unit["disabled"]
            if unit["shield_slots"] is None:
                del unit["shield_slots"]
            if not unit["remote_weapon_hp"]:
                del unit["remote_weapon_hp"]
            if not unit["card"]["mass_produced"]:
                del unit["card"]["mass_produced"]
        return json.dumps(payload, ensure_ascii=False)

    @classmethod
    def from_json(cls, payload):
        data = json.loads(payload)
        if data.get("activation"):
            data["activation"] = Activation(**data["activation"])
        if "decks" in data:
            data["decks"] = [PlayerDeck(**deck) for deck in data["decks"]]
        units = []
        for record in data.pop("units"):
            record["card"] = Card(**record["card"])
            if record.get("original_card"):
                record["original_card"] = Card(**record["original_card"])
            units.append(Unit(**record))
        scores = []
        for score in data.pop("scores"):
            # Earlier releases recorded a rescue as "Garrison rescue · #slot Name [· note]".
            if "rescue" not in score:
                score["rescue"] = (score["points"] == GARRISON_POINTS
                                   and score["reason"].startswith(f"{GARRISON_RESCUE} · #"))
            scores.append(ScoreEntry(**score))
        return cls(**data, units=units, scores=scores)

    def unit(self, unit_id):
        return next(unit for unit in self.units if unit.id == unit_id)

    @property
    def timeline_units(self):
        return [unit for unit in self.units if not unit.disabled]

    def tokens(self, player, phase, round_number):
        return sorted(
            (unit for unit in self.timeline_units if (unit.player, unit.phase, unit.round) == (player, phase, round_number)),
            key=lambda unit: unit.stack,
        )

    def set_cursor(self, phase, round_number):
        phase = whole_number(phase, "Phase", 1, self.phases)
        round_number = whole_number(round_number, "Round", 1, ROUNDS)
        self.phase, self.round = phase, round_number

    def adjacent_cursor(self, direction):
        index = (self.phase - 1) * ROUNDS + self.round - 1 + direction
        if 0 <= index < self.phases * ROUNDS:
            phase, round_number = divmod(index, ROUNDS)
            return phase + 1, round_number + 1
        return None

    def move_token(self, unit_id, phase, round_number, position=None):
        phase = whole_number(phase, "Scheduled Phase", 1)
        round_number = whole_number(round_number, "Scheduled round", 1, ROUNDS)
        unit = self.unit(unit_id)
        unit.require_enabled()
        if position is None and (unit.phase, unit.round) == (phase, round_number):
            return
        destination = [token for token in self.tokens(unit.player, phase, round_number) if token.id != unit_id]
        last = len(destination) + 1
        position = last if position is None else whole_number(position, "Stack position", 1, last)
        destination.insert(position - 1, unit)
        unit.phase, unit.round = phase, round_number
        for stack, token in enumerate(destination):
            token.stack = stack

    def edit_unit(self, unit_id, *, hp, energy, deployed, statuses, note, upgrades,
                  shield_slots=None, keep_extra_shields=True):
        unit = self.unit(unit_id)
        unit.require_enabled()
        hp = whole_number(hp, "HP", 0, unit.card.hp)
        energy = whole_number(energy, "Energy", 0)
        keys = UPGRADES if shield_slots is None else COUNTED_UPGRADES
        counts = {key: whole_number(upgrades[key], key.replace("_", " ").capitalize(), 0) for key in keys}
        if shield_slots is None:
            if (unit.shield_active, unit.shield_spent) != (counts["shield_active"], counts["shield_spent"]):
                unit.shield_slots = None
        else:
            if len(shield_slots) != SHIELD_SLOTS or any(state not in SHIELD_STATES for state in shield_slots):
                raise ValueError("Each of the five Shield tokens needs a valid state.")
            extra_active, extra_spent = unit.extra_shields if keep_extra_shields else (0, 0)
            counts["shield_active"] = shield_slots.count("active") + extra_active
            counts["shield_spent"] = shield_slots.count("spent") + extra_spent
            if tuple(shield_slots) != unit.shields:
                unit.shield_slots = list(shield_slots)
        if not deployed and set(statuses) - set(unit.statuses):
            raise ValueError('A unit in Reserve cannot gain a status effect.')
        unit.hp, unit.energy = hp, energy
        if deployed:
            unit.deploy()
        else:
            unit.deployed = False
            if self.active_id == unit_id:
                self.activation = None
            unit.remote_weapon_hp.clear()
        unit.statuses = [status for status in STATUS_EFFECTS if status in statuses]
        unit.note = note.strip()
        for key, value in counts.items():
            setattr(unit, key, value)

    def clear_unit_status(self, unit_id, status):
        if self.winner is not None:
            return
        statuses = self.unit(unit_id).statuses
        if status in STATUS_EFFECTS and status in statuses:
            statuses.remove(status)

    @property
    def active_id(self):
        return self.activation.unit_id if self.activation else 0

    @property
    def activation_label(self):
        if not self.activation:
            return ""
        actor = self.unit(self.active_id)
        bonus = self.activation.summary(self.rescue_count(actor.player))
        if actor.card.number == "DX01-U10":
            bonus = f"Mines · {actor.mine_supply}/6 in supply · {actor.mines_deployed} deployed"
        if actor.card.number == "DX01-U01" and not bonus and self.activation_command(actor.id):
            bonus = "Federation Icon · Ally Move 2 within 4 hexes"
        extra = self.extra_attack(actor.id, "Rex Claws")
        if extra:
            bonus = " · ".join(filter(None, (extra, bonus)))
        label = f"ACTIVE  P{actor.player + 1}  {actor.label}"
        return f"{label}  ·  {bonus}" if bonus else label

    def toggle_activation(self, unit_id):
        """Opt in, hand off, or return to manual play in a single undoable edit."""
        if self.pending_attack:
            raise ValueError("Resolve or undo the declared attack before changing activations.")
        unit = self.unit(unit_id)
        self._require_deployed_action(unit)
        self.responses.clear()
        if self.active_id == unit_id:
            self.activation = None
            return
        self.activation = Activation(unit_id)
        # The manual + control also acquires a Shield when none are spent.
        if unit.shield_spent:
            self.adjust_shields(unit, 1)

    def preferred_actor(self, player, selected):
        if self.activation:
            actor = self.unit(self.active_id)
            if actor.player == player and actor.operational:
                return actor.id
        return selected

    def rescue_notice(self, unit_id):
        if self.active_id == unit_id and self.unit(unit_id).card.number == "DX01-U05":
            return "Attitude Control Vernier · Ball may Move 2"
        return ""

    def rescue_reward(self, unit_id):
        if not self.activation or unit_id != self.active_id or self.pending_attack:
            return ""
        unit = self.unit(unit_id)
        if unit.card.number == "ST01-U01":
            return "Rescue + 1 Energy"
        if unit.card.number == "EX01-U02" and unit.shield_active + unit.shield_spent < 8:
            return "Rescue + 1 Shield"
        return ""

    def can_rescue_maneuver(self, unit_id):
        if not self.activation or unit_id != self.active_id or self.pending_attack or self.winner is not None:
            return False
        actor = self.unit(unit_id)
        return (actor.card.number == "EX01-U02" and actor.operational and actor.energy >= 1
                and not self.command_used(unit_id, RESCUE_MANEUVER))

    def status_command(self, unit_id):
        command = self.activation_command(unit_id)
        if command and command.status and not self.command_used(unit_id, command.name):
            return command

    def repeat_weapon(self, unit_id):
        return self.activation.repeat_weapon if self.activation and self.active_id == unit_id else ""

    def extra_attack(self, unit_id, weapon):
        if not self.activation or unit_id != self.active_id or self.pending_attack:
            return ""
        actor = self.unit(unit_id)
        if self.repeat_weapon(unit_id) == weapon and weapon:
            return "Repeat · TL 0"
        if (actor.card.number == "ST01-U03" and weapon == "Rex Claws" and self.activation.tail_blade
                and actor.energy and ANNIHILATE not in self.activation.used):
            return "Annihilate · 1 Energy · TL 0"
        return ""

    def _status_target(self, actor, command, target_id):
        if not command or not target_id:
            raise ValueError("Choose an enemy unit for this Command.")
        target = self._enemy(actor, target_id)
        if command.status in target.statuses:
            raise ValueError(f"That unit already has {command.status}.")
        return target

    def command_used(self, unit_id, name):
        return self.activation is not None and self.active_id == unit_id and name in self.activation.used

    def check_command(self, unit_id, name):
        if self.activation:
            if self.active_id != unit_id:
                raise ValueError("Activate this unit or end activation tracking before using its Command.")
            self.activation.check(name)

    def record_command(self, unit_id, name):
        if self.activation:
            self.check_command(unit_id, name)
            self.responses.clear()
            self.activation.used.append(name)
            self.activation.repeat_weapon = ""

    def mine_choices(self, unit_id):
        """One tap per Command or mine removed independently at the table."""
        unit = self.unit(unit_id)
        if (unit.card.number != "DX01-U10" or not unit.operational or self.winner is not None
                or self.pending_attack or not self.activation):
            return []
        choices = []
        if unit.mines_deployed:
            choices.append((MINE_REMOVED, 1, "Mine removed · +1 supply"))
        if self.active_id != unit_id:
            return choices
        if unit.energy and not self.command_used(unit_id, MINE_CLUSTER):
            for n in range(1, min(2, unit.mine_supply) + 1):
                choices.append((MINE_CLUSTER, n, f"Place {n} · 1 Energy"))
        if unit.mines_deployed and not self.command_used(unit_id, THRUSTERS):
            choices.extend((THRUSTERS, n, f"Return {n}" if n else "Move only")
                           for n in range(unit.mines_deployed + 1))
        return choices

    def use_mines(self, unit_id, command, count):
        if type(count) is not int or not any((command, count) == (name, n)
                                             for name, n, _ in self.mine_choices(unit_id)):
            raise ValueError("Check the active Minelayer, unused Commands, Energy and mine supply.")
        actor = self.unit(unit_id)
        if command == MINE_REMOVED:
            # Token removed at the table, independent of either Command.
            actor.mines_deployed -= 1
            return
        self.record_command(unit_id, command)
        if command == MINE_CLUSTER:
            actor.energy -= 1
            actor.mines_deployed += count
        else:
            actor.mines_deployed -= count

    def challenge_choices(self, attacker, ids):
        """Potential swaps. Players check Range 2, sight and the physical swap."""
        if not ids or attacker != self.active_id or self.pending_attack or self.winner is not None:
            return []
        actor = self.unit(attacker)
        if not actor.operational or actor.card.number == "EX01-U01":
            return []
        defenders = [u for u in self.units if u.player != actor.player and u.operational]
        return [(ally.id, gm.id, f"{gm.label} for {ally.label}") for ally in defenders
                if ally.id in ids and not ally.card.is_carrier
                for gm in defenders if gm.card.number == "DX01-U04" and gm.id not in ids]

    def challenged_targets(self, attacker, targets, challenges):
        if not challenges:
            return targets
        legal = {(ally, gm) for ally, gm, _ in self.challenge_choices(attacker, [t.id for t in targets])}
        swaps = {}
        for pair in challenges:
            if (not isinstance(pair, (tuple, list)) or len(pair) != 2
                    or any(type(uid) is not int for uid in pair) or tuple(pair) not in legal
                    or pair[0] in swaps or pair[1] in swaps.values()):
                raise ValueError("Choose a defending ally and an unused non-defending GM for Challenge.")
            swaps[pair[0]] = pair[1]
        return [self.unit(swaps[t.id]) if t.id in swaps else t for t in targets]

    def guard_choices(self):
        attack = self.pending_attack
        if (not attack or attack["values"] is None or attack["finalized"] or attack.get("extra_roll")
                or self.winner is not None or attack["attacker"] != self.active_id):
            return []
        choices = []
        for _, uid in attack.get("challenges", []):
            gm = self.unit(uid)
            if (gm.operational and gm.card.number == "DX01-U04" and gm.energy > 0
                    and gm.shield_active + gm.shield_spent < 8 and uid not in attack.get("guards", [])
                    and not self.responses_blocked(gm.player)):
                choices.append((uid, f"{gm.label} · Guard · 1 Energy → +1 Shield"))
        return choices

    def guard(self, unit_id):
        if unit_id not in [uid for uid, _ in self.guard_choices()]:
            raise ValueError("Guard requires a GM that challenged this attack, 1 Energy and room for a Shield.")
        cycle_upgrade(self, unit_id, "shields")
        self.unit(unit_id).energy -= 1
        self.pending_attack.setdefault("guards", []).append(unit_id)
        self._attack_continuation = True

    def _open_responses(self, garrison_defeated):
        # Preserve triggers even when the attacked ally fell. Damage may only
        # be assigned to surviving targets. Capture Unicorn before clearing the roll.
        self.responses.clear()
        p = self.pending_attack
        if not p or self.active_id != p["attacker"]:
            return
        actor = self.unit(self.active_id)
        ids = p.get("targets", [p["target"]])
        for unit in self.units:
            if not unit.operational or self.responses_blocked(unit.player):
                continue
            if (unit.card.number == "DX01-U11" and unit.player == actor.player and unit.id != actor.id):
                self.responses[str(unit.id)] = [str(uid) for uid in ids if uid or not garrison_defeated]
            if (unit.card.number == "DX01-U08" and unit.player != actor.player and unit.energy
                    and any(uid != unit.id for uid in ids)):
                self.responses[str(unit.id)] = [str(actor.id)]

    def response_targets(self, unit_id):
        if not self.activation or self.winner is not None or self.pending_attack:
            return []
        unit = self.unit(unit_id)
        if not unit.operational or (unit.card.number == "DX01-U08" and not unit.energy):
            return []
        return [key for key in self.responses.get(str(unit_id), [])
                if key == "0" or self.unit(int(key)).operational]

    def response_units(self):
        if not self.responses or not self.activation:
            return []
        return sorted((u for u in self.units if self.response_targets(u.id)),
                      key=lambda u: u.player != self.unit(self.active_id).player)

    def consume_response(self, unit_id, removed_garrison):
        # Starting defending-side Responses closes the attacking side's window.
        responder = self.unit(unit_id)
        defending = responder.player != self.unit(self.active_id).player
        self.responses = {key: [t for t in ids if not removed_garrison or t != "0"]
                          for key, ids in self.responses.items() if key != str(unit_id)
                          and (not defending or self.unit(int(key)).player == responder.player)}

    def _prune_responses(self):
        self.responses = {str(u.id): self.response_targets(u.id) for u in self.response_units()}

    def activation_command(self, unit_id):
        if not self.activation or self.active_id != unit_id:
            return None
        actor = self.unit(unit_id)
        if actor.card.number == "DX01-U01" and not any(
                ally.player == actor.player and ally.id != unit_id and ally.operational
                and not ally.card.is_carrier and ally.card.number in FACTIONS["Earth Federation"]
                for ally in self.units):
            return None
        return COMMANDS.get(actor.card.number)

    def use_command(self, unit_id, name, target_id=None):
        command = self.activation_command(unit_id)
        if not command or name != command.name:
            raise ValueError("Activate the unit to use this Command.")
        if self.pending_attack:
            raise ValueError("Resolve or undo the declared attack first.")
        actor = self.unit(unit_id)
        self._require_deployed_action(actor)
        if actor.energy < command.energy:
            raise ValueError(f"{name} requires {command.energy} Energy.")
        if command.status:
            target = self._status_target(actor, command, target_id)
        self.record_command(unit_id, name)
        actor.energy -= command.energy
        if command.status:
            self.adjust_unit_counter(target.id, command.status, 1)

    def deploy_unit(self, unit_id):
        if self.winner is None:
            self.unit(unit_id).deploy()

    def deploy_remote_weapon(self, unit_id, weapon):
        unit = self._remote_weapon_parent(unit_id, weapon)
        if unit.hp == 0:
            raise ValueError("The parent unit needs HP to deploy its Remote Weapon System.")
        if weapon.number not in unit.remote_weapon_hp:
            self.record_command(unit_id, weapon.name + " Direct")
            unit.remote_weapon_hp[weapon.number] = weapon.hp

    def adjust_remote_weapon_hp(self, unit_id, weapon, delta):
        unit = self._remote_weapon_parent(unit_id, weapon)
        hp = unit.remote_weapon_hp.get(weapon.number)
        if hp is None:
            return
        hp = min(weapon.hp, hp + whole_number(delta, "HP change"))
        if hp > 0:
            unit.remote_weapon_hp[weapon.number] = hp
            return
        self._return_defeated_remote_weapon(unit, weapon, self.phase)

    def defeat_remote_weapon(self, unit_id, weapon, scoring_phase, *, note=""):
        unit = self._remote_weapon_parent(unit_id, weapon)
        if weapon.number not in unit.remote_weapon_hp:
            raise ValueError("Choose a deployed Remote Weapon System. This system is in supply.")
        self._return_defeated_remote_weapon(unit, weapon, scoring_phase, note=note)

    def _return_defeated_remote_weapon(self, unit, weapon, scoring_phase, *, note=""):
        scoring_phase = whole_number(scoring_phase, "Scoring Phase", 1, self.phases)
        if weapon.vp:
            reason = f"RWS defeat · {weapon.name} · {unit.label}"
            if note := note.strip():
                reason += f" · {note}"
            self.scores.append(ScoreEntry(1 - unit.player, scoring_phase, weapon.vp, reason))
        del unit.remote_weapon_hp[weapon.number]

    def _remote_weapon_parent(self, unit_id, weapon):
        unit = self.unit(unit_id)
        if unit.card.number != weapon.parent:
            raise ValueError("Select the parent unit of this Remote Weapon System.")
        self._require_deployed_action(unit)
        return unit

    def energize_unit(self, unit_id):
        unit = self.unit(unit_id)
        self._require_deployed_action(unit)
        self.responses.clear()
        self._advance_token(unit, 2)
        unit.energy += 1

    def blocked_deployment(self, unit_id):
        unit = self.unit(unit_id)
        if self.winner is not None or unit.deployed:
            raise ValueError("Choose a Reserve unit in an active match.")
        self.responses.clear()
        self._advance_token(unit, 2)
        unit.energy += 1

    def dash_unit(self, unit_id):
        unit = self.unit(unit_id)
        self._require_deployed_action(unit)
        self.responses.clear()
        self._advance_token(unit, 2)

    def consume_disarm(self, attacker_id):
        try:
            attacker = self.unit(attacker_id)
        except StopIteration:
            raise ValueError('Choose an attacker from this match.') from None
        self._require_deployed_action(attacker)
        if 'Disarm' not in attacker.statuses:
            raise ValueError('Disarm changed. Close this roll and start a new attack.')
        attacker.statuses.remove('Disarm')

    def attack_target(self, target_id):
        if target_id == GARRISON.id:
            return GARRISON
        target = self.unit(target_id)
        target.require_enabled()
        return target

    def _enemy(self, actor, target_id):
        if type(target_id) is not int:
            raise ValueError("Choose an enemy target.")
        try:
            target = self.attack_target(target_id)
        except StopIteration:
            raise ValueError("Choose a target from this match.") from None
        if target is not GARRISON:
            self._require_deployed_action(target)
            if actor.player == target.player:
                raise ValueError("Choose an enemy target.")
        return target

    def attack_modifiers(self, actor, weapon, targets, *, entrenched=False, spend=False, firing_line=False,
                         use_status=False, challenges=()):
        active = self.activation if self.active_id == actor.id else None
        if firing_line and (not active or actor.card.number != "PA01-U02"):
            raise ValueError("Firing Line requires the active In Position Guncannon.")
        if use_status:
            command = self.status_command(actor.id)
            target = self._status_target(actor, command, targets[0].id if len(targets) == 1 else None)
            # Preview the status before evaluating Exploit Weakness, without mutating the target.
            targets = [replace(target, statuses=[*target.statuses, command.status])]
        targets = self.challenged_targets(actor.id, targets, challenges)
        bonus = weapon.modifiers(targets, attacker=actor, entrenched=entrenched, spend=spend,
                                 commands=active.used if active else ())
        if not active:
            return bonus
        strength, accuracy, note = active.bonuses(weapon, self.rescue_count(actor.player))
        if use_status:
            bonus = replace(bonus, energy=bonus.energy + command.energy)
            note = f"{command.name} · {command.status}"
        if firing_line:
            strength, accuracy, note = 1, 1, "Firing Line +1 STR / +1 ACC"
        return replace(bonus, strength=bonus.strength + strength, accuracy=accuracy,
                       summary="  ·  ".join(filter(None, (bonus.summary, note))))

    def declare_attack(self, attacker_id, target_id, weapon, count, accuracy, *, terrain=None,
                       entrenched=False, spend=False, firing_line=False,
                       use_status=False, extra=False, challenges=()):
        """Count includes upgrades and manual adjustments, before conditional Strength.
        Accuracy is the editable total including the printed weapon modifier.
        """
        if self.pending_attack:
            raise ValueError("Resume the declared attack or Undo it first.")
        actor = self.unit(attacker_id)
        self._require_deployed_action(actor)
        ids = list(target_id) if isinstance(target_id, (tuple, list)) else [target_id]
        if not 1 <= len(ids) <= weapon.target_limit:
            raise ValueError(f"Choose between 1 and {weapon.target_limit} targets for this weapon.")
        targets = [self._enemy(actor, uid) for uid in ids]
        if len(set(ids)) != len(ids):
            raise ValueError("Each enemy can only be targeted once.")
        if extra and not self.extra_attack(actor.id, weapon.name):
            raise ValueError("This additional attack is unavailable.")
        repeat = extra and self.repeat_weapon(actor.id) == weapon.name
        annihilate = extra and not repeat
        bonus = self.attack_modifiers(actor, weapon, targets, entrenched=entrenched, spend=spend,
                                      firing_line=firing_line, use_status=use_status, challenges=challenges)
        final_ids = [t.id for t in self.challenged_targets(actor.id, targets, challenges)]
        if annihilate:
            bonus = replace(bonus, energy=bonus.energy + 1)
        if actor.energy < bonus.energy:
            if weapon.target_mode == "saturated":
                raise ValueError("Saturated Fire requires 1 Energy for the additional target.")
            raise ValueError("This attack option requires 1 Energy.")
        terrain = [0] * len(ids) if terrain is None else terrain
        if len(terrain) != len(ids):
            raise ValueError("Check terrain Accuracy for each target.")
        terrain = [whole_number(n, "Terrain Accuracy", -99, 99) for n in terrain]
        count = whole_number(whole_number(count, "Dice count") + bonus.strength, "Dice count", 0, MAX_DICE)
        accuracy = whole_number(whole_number(accuracy, "Accuracy") + bonus.accuracy, "Accuracy", -99, 99)
        if len(ids) == 1:
            accuracy = whole_number(accuracy + terrain[0], "Accuracy", -99, 99)
        # All choices are validated before applying the pre-attack Command.
        if use_status:
            command = self.status_command(actor.id)
            self.record_command(actor.id, command.name)
            self.adjust_unit_counter(ids[0], command.status, 1)
        ids = final_ids
        self.responses.clear()
        if annihilate:
            self.record_command(actor.id, ANNIHILATE)
        if not extra:
            self._advance_token(actor, weapon.timeline)  # Free attacks leave the stack untouched.
        if self.activation:
            self.activation.repeat_weapon = ""
        actor.energy -= bonus.energy
        if self.active_id == actor.id and bonus.energy:
            if weapon.energy_option == "long_range":
                self.activation.record(LONG_RANGE)
            elif weapon.target_mode == "saturated":
                self.activation.record(SATURATED)
        # Keep the primary target key for older single-target saves and tray launchers.
        self.pending_attack = dict(attacker=actor.id, target=ids[0], weapon=weapon.name,
                                   count=count, accuracy=accuracy, values=None,
                                   disarmed="Disarm" in actor.statuses, finalized=False)
        if challenges:
            self.pending_attack["challenges"] = [list(pair) for pair in challenges]
        if repeat:
            self.pending_attack["repeat"] = True
        if len(ids) > 1:
            self.pending_attack.update(targets=ids, terrain=terrain)

    def attack_effect(self):
        p = self.pending_attack
        effect = roll_effect(self.unit(p["attacker"]).card.number if p else None, p)
        if p and effect.repeat and self.active_id == p["attacker"]:
            effect = replace(effect, reminder="After damage · Repeat available at TL 0")
        if p and p["values"] is not None and self.command_used(p["attacker"], CHECKMATE):
            return replace(effect, destroy=True)
        return effect

    def responses_blocked(self, player):
        """Newtype Destroyer applies only while the enemy Unicorn is involved."""
        p = self.pending_attack
        if not p:
            return False
        involved = [p["attacker"], *p.get("targets", [p["target"]])]
        return any(u.player != player and u.card.number == "EX01-U01" and u.id in involved
                   for u in self.units)

    def attack_can_escape(self, target):
        return target is not GARRISON and target.can_escape and not self.responses_blocked(target.player)

    def attack_defeat_summary(self, target):
        if target.can_escape and not self.attack_can_escape(target):
            return f"Newtype Destroyer · No Escape · Defeat +{target.card.vp} VP"
        return target.defeat_summary

    def roll_extra_dice(self, values, accuracy):
        # Critical effects come after player rerolls. Keep these faces separate so they
        # cannot trigger the same critical again or be rerolled on a resume.
        p = self.pending_attack
        count = self.attack_effect().extra_dice
        if not count or p.get("extra_roll") or list(values) != p["values"]:
            raise ValueError("Reopen the settled roll to resolve the critical effect.")
        p["accuracy"] = whole_number(accuracy, "Accuracy", -99, 99)
        p["extra_roll"] = [randbelow(10) + 1 for _ in range(count)]
        self._attack_continuation = True

    def extra_hits(self):
        p = self.pending_attack
        if not p or not p.get("extra_roll"):
            return 0
        return sum(die_result(face, p["accuracy"]) != "miss" for face in p["extra_roll"])

    def attack_notice(self):
        p = self.pending_attack
        if not p or p.get("targets"):
            return ""
        if p.get("extra_roll"):
            faces = ", ".join(map(str, p["extra_roll"]))
            return f"Extra dice [{faces}] · {self.extra_hits()} additional hits"
        return self.attack_effect().notice(self.attack_target(p["target"]))

    def preview_attack_damage(self, target, hits, modifier, weapon_bonus=0, destroy=""):
        return preview_damage(target, hits, modifier, weapon_bonus + self.extra_hits(), destroy,
                              deactivate_shields=self.attack_effect().deactivate_shields)

    def destroy_choices(self):
        p = self.pending_attack
        if not p or not p["target"] or p.get("destroyed_upgrade") or not self.attack_effect().destroy:
            return {}
        target = self.unit(p["target"])
        return {key: f"{label} ×{getattr(target, key)}" for key, label in UPGRADE_LABELS.items()
                if getattr(target, key) > 0}

    def _validate_destroy(self, key):
        choices = self.destroy_choices()
        if (key or choices) and key not in choices:
            raise ValueError("Choose one of the target’s upgrades to destroy.")

    @staticmethod
    def _destroy_upgrade(target, key):
        if key in ("shield_active", "shield_spent"):
            state = key.removeprefix("shield_")
            slots = list(target.shields)
            # Remove overflow first, keeping the five visible slots in place.
            if slots.count(state) == getattr(target, key):
                slots[len(slots) - 1 - slots[::-1].index(state)] = "empty"
            target.shield_slots = slots
        setattr(target, key, getattr(target, key) - 1)

    def save_attack_roll(self, values, accuracy, *, resolve_disarm=False, destroy=""):
        attack = self.pending_attack
        if not attack or attack["finalized"] or attack.get("extra_roll") or len(values) != attack["count"]:
            raise ValueError("This roll does not match the declared attack.")
        values = [whole_number(v, "Die", 1, 10) for v in values]
        accuracy = whole_number(accuracy, "Accuracy", -99, 99)
        if resolve_disarm:
            # Rick Dom destroys an upgrade after rolling, before the mandatory reroll.
            self._validate_destroy(destroy)
            self.consume_disarm(attack["attacker"])
            if destroy:
                self._destroy_upgrade(self.unit(attack["target"]), destroy)
                attack["destroyed_upgrade"] = destroy
        attack.update(values=values, accuracy=accuracy, finalized=resolve_disarm)
        self._attack_continuation = True

    def offers_newtype_reflexes(self):
        """The tray can offer this response once, even if Disarm is pending."""
        attack = self.pending_attack
        if (not attack or attack["finalized"] or attack.get("reflexes_used") or attack.get("guards")
                or attack["count"] < 2):
            return False
        actor = self.unit(attack["attacker"])
        return (actor.card.number == "DX01-U01" and actor.operational and actor.energy >= 1
                and not self.responses_blocked(actor.player))

    def use_newtype_reflexes(self, indices, accuracy):
        attack = self.pending_attack
        if not self.offers_newtype_reflexes() or attack["values"] is None:
            raise ValueError("Newtype Reflexes requires a settled Gundam roll and 1 Energy before Disarm.")
        values = attack["values"].copy()
        if (not isinstance(indices, (list, tuple)) or len(indices) != 2
                or any(type(i) is not int or not 0 <= i < len(values) for i in indices)
                or indices[0] == indices[1]):
            raise ValueError("Select exactly two different dice for Newtype Reflexes.")
        actor = self.unit(attack["attacker"])
        for i in indices:
            # Use the lowest critical face and preserve an existing 10.
            values[i] = max(values[i], critical_threshold(actor.card.number))
        self.save_attack_roll(values, accuracy)
        attack["reflexes_used"] = True
        actor.energy -= 1

    def preview_targets(self, weapon, accuracy, terrain, modifiers):
        """Evaluate every enemy against the same settled dice and pre-damage board."""
        p = self.pending_attack
        if not p or not p.get("targets") or p["values"] is None or p["weapon"] != weapon.name:
            raise ValueError("Resume a multi-target attack and finish the roll first.")
        ids = p["targets"]
        actor = self.unit(p["attacker"])
        self._require_deployed_action(actor)
        if p["disarmed"] and not p["finalized"]:
            raise ValueError("Resolve Disarm first.")
        if len(terrain) != len(ids) or len(modifiers) != len(ids):
            raise ValueError("Every target needs a terrain and damage adjustment.")
        accuracy = whole_number(accuracy, "Accuracy", -99, 99)
        terrain = [whole_number(n, "Terrain Accuracy", -99, 99) for n in terrain]
        if p["finalized"] and (accuracy != p["accuracy"] or terrain != p["terrain"]):
            raise ValueError("Accuracy is locked after Disarm.")
        number, values = actor.card.number, p["values"]
        bonus = critical_bonus(number, weapon, values, p["disarmed"], attacker=actor)
        status = self.attack_effect().status
        rows = []
        for uid, offset, modifier in zip(ids, terrain, modifiers):
            target = self._enemy(actor, uid)
            effective = accuracy + offset
            hits = sum(die_result(face, effective, number) != "miss" for face in values)
            result = combat_damage(hits, modifier, target.shield_active, "Fracture" in target.statuses, bonus)
            lethal = 0 < result.damage and result.damage >= target.hp
            inflict = status if target is not GARRISON else ""
            summary = f"{hits} {'hit' if hits == 1 else 'hits'} · ACC {effective:+d}"
            if bonus:
                summary += f" · Critical +{bonus}"
            if inflict:
                summary += " · Fracture after damage" if inflict == "Fracture" else f" · {inflict}"
            if result.fracture_bonus:
                summary += " · Fracture +3"
            summary += f" · Shields −{result.blocked} · {result.damage} damage"
            if lethal:
                summary += " · " + ("Remove Garrison · +2 VP" if target is GARRISON else self.attack_defeat_summary(target))
            else:
                summary += f" · {target.hp - result.damage} HP left"
            rows.append(TargetResult(uid, hits, effective, result, lethal,
                                     lethal and self.attack_can_escape(target), inflict, summary))
        return rows

    def damage_response(self, rows=(), *, lethal=False):
        """Check the final preview while all declared targets still exist."""
        attack = self.pending_attack
        if (not attack or attack["attacker"] != self.active_id or attack["values"] is None
                or self.winner is not None or (attack["disarmed"] and not attack["finalized"])):
            return DamageResponse()
        actor = self.unit(self.active_id)
        if not actor.operational or self.responses_blocked(actor.player):
            return DamageResponse()
        if actor.card.number == "PA01-U03":
            if len({row.target_id for row in rows if row.damage.damage > 0}) < 2:
                return DamageResponse()
            deck = self.decks[actor.player]
            if not deck.locked:
                return DamageResponse(hint="Crowd Control · You may draw 1 from your physical deck.")
            if not deck.pile:
                return DamageResponse(hint="Crowd Control · Deck empty.")
            if not deck.can_draw_extra(self.phase):
                return DamageResponse(hint="Crowd Control · Take the scheduled draw first, then use Effect draw +1.")
            return DamageResponse("Crowd Control · Draw 1 card privately.", draw=True)
        if actor.card.number == "DX01-U02" and attack["target"]:
            target = self.unit(attack["target"])
            # A Beam Rifle critical grants Energy before the after-damage window.
            if (target.operational and "Slow" not in target.statuses
                    and (not lethal or self.attack_can_escape(target))
                    and (actor.energy > 0 or self.attack_effect().gain_energy)):
                hint = "Cowardly Shot · Slow only if Zeong escapes" if lethal else "Cowardly Shot · Slow the target"
                return DamageResponse(hint, slow_target=target.id)
        if actor.card.number == "PA01-U02" and actor.energy > 0:
            results = [(r.target_id, r.lethal) for r in rows] or [(attack["target"], lethal)]
            # Defeated mobile units keep a token in Reserve. Disabled Carriers lose theirs.
            ids = tuple(uid for uid, defeated in results
                        if uid and not (defeated and self.unit(uid).card.is_carrier))
            if ids:
                noun = "target" if len(ids) == 1 else "targets"
                return DamageResponse(f"Stunning Shot · 1 Energy · {len(ids)} {noun} +1 TL", tokens=ids)
        return DamageResponse()

    def _apply_response(self, actor, response):
        if response.slow_target:
            # The defender may have declined Emergency Escape since the preview.
            if self.unit(response.slow_target).operational:
                self.adjust_unit_counter(response.slow_target, "Slow", 1)
                actor.energy -= 1
        elif response.tokens:
            actor.energy -= 1
            # Preserve the relative order of targets stacked in the same Timeline space.
            targets = [self.unit(uid) for uid in response.tokens]
            for unit in sorted(targets, key=lambda u: (u.phase, u.round, u.stack)):
                self._advance_token(unit, 1)
        elif response.draw:
            self.decks[actor.player].apply(self, actor.player, "extra")

    def resolve_targets(self, weapon, accuracy, terrain, modifiers, *, escape_form=None, respond=False):
        rows = self.preview_targets(weapon, accuracy, terrain, modifiers)
        actor = self.unit(self.pending_attack["attacker"])
        if escape_form is not None:
            escape = next((row for row in rows if row.can_escape), None)
            if escape is None:
                raise ValueError("Emergency Escape is unavailable.")
            self.unit(escape.target_id).validate_escape(escape_form)
        response = self.damage_response(rows).validate() if respond else None
        # All choices are validated before the first mutation. No target pays weapon TL.
        self._open_responses(any(row.target_id == 0 and row.lethal for row in rows))
        self.pending_attack = None
        self._attack_continuation = True
        for row in rows:
            self._apply_damage(actor, self.attack_target(row.target_id), row.damage, self.phase,
                               f"{actor.label} / {weapon.name}", escape_form if row.can_escape else None,
                               row.status)
        if response:
            self._apply_response(actor, response)
        self._prune_responses()
        return rows

    def resolve_attack(self, attacker_id, target_id, hits, *, timeline_cost=0, modifier=0, note="", weapon_bonus=0,
                       escape_form=None, destroy="", respond=False):
        """Apply one finalized weapon roll, including defeat, as one saved edit.

        Weapon/ability damage adjustments are adjudicated at the table before
        Fracture and Shields. Charge the selected weapon once, even on a miss.
        """
        try:
            attacker, target = self.unit(attacker_id), self.attack_target(target_id)
        except StopIteration:
            raise ValueError("Choose an attacker and target from this match.") from None
        self._require_deployed_action(attacker)
        if target is not GARRISON:
            self._require_deployed_action(target)
        if target is not GARRISON and target.player == attacker.player:
            raise ValueError("Choose a deployed enemy unit as the target.")
        if 'Disarm' in attacker.statuses:
            raise ValueError('Resolve Disarm before applying this attack.')
        phase = whole_number(self.phase, "Scoring Phase", 1, self.phases)
        if self.attack_effect().extra_dice and not self.pending_attack.get("extra_roll"):
            raise ValueError("Roll the extra critical dice before applying damage.")
        self._validate_destroy(destroy)
        result = self.preview_attack_damage(target, hits, modifier, weapon_bonus, destroy)
        lethal = result.damage > 0 and result.damage >= target.hp
        if escape_form is not None:
            if not lethal or not self.attack_can_escape(target):
                raise ValueError("Emergency Escape is only available before a lethal defeat.")
            target.validate_escape(escape_form)
        response = self.damage_response(lethal=lethal).validate() if respond else None
        cost = whole_number(timeline_cost, "Weapon TL cost", 0)
        effect = self.attack_effect()
        if self.pending_attack:
            if self.pending_attack.get("targets"):
                raise ValueError("Resolve all declared targets together.")
            if (attacker_id, target_id) != (self.pending_attack['attacker'], self.pending_attack['target']):
                raise ValueError("The declared attacker and target must match.")
            if self.active_id == attacker.id:
                weapon_name = self.pending_attack["weapon"]
                if attacker.card.number == "ST01-U03" and weapon_name == "Tail Blade":
                    self.activation.tail_blade = True
                if effect.repeat:
                    self.activation.repeat_weapon = weapon_name
            self._open_responses(target is GARRISON and lethal)
            self.pending_attack = None
            self._attack_continuation = True
        else:
            self._advance_token(attacker, cost)
        if destroy:
            self._destroy_upgrade(target, destroy)
        if effect.deactivate_shields and target is not GARRISON and target.shield_active:
            target.shield_slots = ["spent" if slot == "active" else slot for slot in target.shields]
            target.shield_spent += target.shield_active
            target.shield_active = 0
        if effect.gain_energy:
            attacker.energy += 1
        defeated = self._apply_damage(attacker, target, result, phase, note, escape_form, effect.status)
        if effect.upgrade:
            self.adjust_unit_counter(attacker.id, effect.upgrade, 1)
        if response:
            self._apply_response(attacker, response)
        self._prune_responses()
        return defeated

    def _apply_damage(self, attacker, target, result, phase, note, escape_form, status):
        if target is GARRISON:
            if result.damage:
                self.record_garrison(attacker.id, phase, GARRISON_DEFEAT, note=note)
            return bool(result.damage)
        if status and status != "Fracture":
            self.adjust_unit_counter(target.id, status, 1)
        blocked, damage = result.blocked, result.damage
        for _ in range(blocked):
            self.adjust_shields(target, -1)
        if result.fracture_bonus:
            target.statuses.remove('Fracture')
        if damage > 0 and damage >= target.hp:
            defeated = self.defeat_unit(target.id, phase, note=note, escape_form=escape_form)
        else:
            target.hp -= damage
            defeated = False
        # A new Fracture cannot amplify this attack. Escape keeps the unit in play.
        if status == "Fracture" and target.operational:
            self.adjust_unit_counter(target.id, status, 1)
        return defeated

    def defeat_unit(self, unit_id, scoring_phase, *, note="", defeated_weapons=(), escape_form=None):
        unit = self.unit(unit_id)
        defeated_weapons = tuple(defeated_weapons)
        numbers = {weapon.number for weapon in defeated_weapons}
        if len(numbers) != len(defeated_weapons):
            raise ValueError("Each defeated Remote Weapon System can only be recorded once.")
        if numbers - unit.remote_weapon_hp.keys() or any(weapon.parent != unit.card.number for weapon in defeated_weapons):
            raise ValueError("Choose a deployed Remote Weapon System belonging to the defeated unit.")
        if escape_form is not None:
            self._require_deployed_action(unit)
            unit.validate_escape(escape_form)
            unit.original_card = unit.card
            unit.card = Card(escape_form.number, escape_form.name, escape_form.title, escape_form.hp,
                             escape_form.vp, None, escape_form.image)
            unit.energy -= 1
            unit.hp = unit.card.hp
            return False

        carrier = unit.card.is_carrier
        self._score_and_advance(unit, 1 - unit.player, scoring_phase, unit.card.vp, UNIT_DEFEAT, note,
                                cost=unit.defeat_penalty)
        for weapon in defeated_weapons:
            self._return_defeated_remote_weapon(unit, weapon, scoring_phase)
        if self.active_id == unit.id:
            self.activation = None
        unit.statuses.clear()
        unit.remote_weapon_hp.clear()
        if carrier:
            unit.hp = 0
            unit.disabled = True
            # Keep the roster identity and board presence, but close the gap in its stack.
            for rank, token in enumerate(self.tokens(unit.player, unit.phase, unit.round)):
                token.stack = rank
        else:
            unit.deployed = False
            if unit.is_zeong_head:
                # Vengeful Echo follows the Head's defeat, after its VP and TL have resolved.
                unit.card, unit.original_card = unit.original_card, None
            unit.hp = unit.card.hp
        return True

    def record_garrison(self, unit_id, scoring_phase, reason, *, note="", unpaid_tl=0, reward=False, maneuver=False):
        if maneuver and (reason != GARRISON_RESCUE or not self.can_rescue_maneuver(unit_id)):
            raise ValueError("Rescue Maneuver requires active Torohachi, 1 Energy and an unused Command.")
        if reward and (reason != GARRISON_RESCUE or not self.rescue_reward(unit_id)):
            raise ValueError("This rescue reward is unavailable.")
        if reason not in (GARRISON_DEFEAT, GARRISON_RESCUE):
            raise ValueError("Choose Garrison defeat or Garrison rescue.")
        unit = self.unit(unit_id)
        cost = 2 if reason == GARRISON_RESCUE else whole_number(unpaid_tl, 'Unpaid TL', 0)
        if maneuver:
            note = f"{RESCUE_MANEUVER} · {note}" if note else RESCUE_MANEUVER
            cost = 0
        self._score_and_advance(unit, unit.player, scoring_phase, GARRISON_POINTS, reason, note, cost)
        if maneuver:
            self.record_command(unit_id, RESCUE_MANEUVER)
            unit.energy -= 1

        if reward:
            if unit.card.number == "ST01-U01":
                unit.energy += 1
            else:
                # Acquire one fresh Shield without refreshing spent ones or wrapping at capacity.
                cycle_upgrade(self, unit_id, "shields")

    def _score_and_advance(self, unit, player, scoring_phase, points, reason, note, cost=2):
        self._require_deployed_action(unit)
        scoring_phase = whole_number(scoring_phase, "Scoring Phase", 1, self.phases)
        rescue = reason == GARRISON_RESCUE
        reason = f"{reason} · {unit.label}"
        if note := note.strip():
            reason += f" · {note}"
        if cost:
            self._advance_token(unit, cost)
        self.scores.append(ScoreEntry(player, scoring_phase, points, reason, rescue=rescue))

    def rescue_count(self, player):
        return sum(s.rescue for s in self.scores if s.player == player)

    def _require_deployed_action(self, unit):
        if self.winner is not None:
            raise ValueError("The match is already complete.")
        unit.require_enabled()
        if not unit.deployed:
            raise ValueError("Select a deployed unit. This unit is in Reserve.")

    def _advance_token(self, unit, spaces):
        if self.active_id == unit.id:
            self.activation.repeat_weapon = ""
        phases_ahead, round_index = divmod(unit.round - 1 + spaces, ROUNDS)
        self.move_token(unit.id, unit.phase + phases_ahead, round_index + 1)

    def adjust_unit_counter(self, unit_id, counter, delta):
        if self.winner is not None:
            return
        unit = self.unit(unit_id)
        unit.require_enabled()
        if counter == "shields":
            self.adjust_shields(unit, delta)
        elif counter in STATUS_EFFECTS:
            if delta > 0 and counter not in unit.statuses:
                if not unit.deployed:
                    raise ValueError('A unit in Reserve cannot gain a status effect.')
                unit.statuses = [status for status in STATUS_EFFECTS if status == counter or status in unit.statuses]
            elif delta < 0:
                self.clear_unit_status(unit_id, counter)
        elif counter in ("hp", "energy", *COUNTED_UPGRADES):
            value = max(0, getattr(unit, counter) + delta)
            setattr(unit, counter, min(value, unit.card.hp) if counter == "hp" else value)
        else:
            raise ValueError("Select a unit counter to adjust.")

    @staticmethod
    def adjust_shields(unit, delta):
        slots = list(unit.shields)
        if delta > 0:
            if unit.shield_spent:
                slots = ["active" if slot == "spent" else slot for slot in slots]
                unit.shield_active += unit.shield_spent
                unit.shield_spent = 0
            elif "empty" in slots and unit.shield_active < SHIELD_SLOTS:
                slots[slots.index("empty")] = "active"
                unit.shield_active += 1
            else:
                return
        elif delta < 0 and unit.shield_active:
            if "active" in slots:
                index = max(index for index, slot in enumerate(slots) if slot == "active")
                slots[index] = "spent"
            unit.shield_active -= 1
            unit.shield_spent += 1
        else:
            return
        unit.shield_slots = slots

    def record_score(self, player, phase, points, reason):
        if player not in (0, 1):
            raise ValueError("Select a scoring player.")
        phase = whole_number(phase, "Scoring Phase", 1, self.phases)
        points = whole_number(points, "VP")
        reason = reason.strip()
        if not points or not reason:
            raise ValueError("Enter a nonzero VP adjustment and its reason.")
        self.scores.append(ScoreEntry(player, phase, points, reason))

    def total(self, player):
        return sum(entry.points for entry in self.scores if entry.player == player)

    def finish(self, last_to_act=None):
        left, right = self.total(0), self.total(1)
        if left == right:
            if last_to_act not in (0, 1):
                raise ValueError("Select the player who acted last to break the tie.")
            self.winner = last_to_act
        else:
            self.winner = 0 if left > right else 1
        self.activation = None
