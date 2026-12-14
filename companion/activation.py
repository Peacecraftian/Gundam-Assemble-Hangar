"""Optional, explicit tabletop activations. Selecting a unit never changes this state."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Command:
    name: str
    energy: int
    effect: str
    status: str = ""

    @property
    def label(self):
        cost = f"{self.energy} Energy" if self.energy else "Free"
        return f"{self.name} · {cost} · {self.effect}"


ANNIHILATE = "Annihilate"
POWER = "Full Power"
CHARGE = "Frenzied Charge"
CHECKMATE = "Checkmate"
TYPE_E = "Alaya-Vijnana Type E System"
LONG_RANGE = "Long Range Assault"
SATURATED = "Saturated Fire"

COMMANDS = {
    "ST01-U01": Command(CHARGE, 1, "Move 2 · Saber +1 STR per rescue"),
    "ST01-U02": Command(POWER, 1, "+3 STR this activation"),
    "ST01-U04": Command(CHECKMATE, 1, "+2 ACC · Destroy 1 upgrade after rolling"),
    "ST01-U05": Command("No Escape", 1, "Slow · Range 2 · Check sight", "Slow"),
    "EX02-U03": Command("Sundering Strike", 1, "Fracture · Adjacent · Check sight", "Fracture"),
    "ST01-U06": Command(TYPE_E, 0, "If you control 2+ Objectives · Move 2 · +1 STR"),
    "DX01-U01": Command("Federation Icon", 0, "Another Earth Federation ally within 4 hexes · Move 2"),
    "DX01-U07": Command("Push Through", 1, "Move 1, then Push 2 an adjacent enemy unit"),
    "DX01-U03": Command(LONG_RANGE, 1, "Cannons Range 7 · Ignore sight"),
    "DX01-U11": Command(SATURATED, 1, "Machine Gun · Second target in Range 3"),
}


@dataclass
class Activation:
    unit_id: int
    used: list[str] = field(default_factory=list)
    tail_blade: bool = False
    repeat_weapon: str = ""

    def check(self, name):
        if name in self.used:
            raise ValueError(f"{name} was already used this activation.")

    def record(self, name):
        self.check(name)
        self.used.append(name)

    def bonuses(self, weapon, rescues):
        if POWER in self.used:
            return 3, 0, "Full Power +3 STR"
        if CHARGE in self.used and weapon.name == "Beam Saber":
            return rescues, 0, f"Frenzied Charge +{rescues} STR"
        if TYPE_E in self.used:
            return 1, 0, "Type E +1 STR"
        if CHECKMATE in self.used:
            return 0, 2, "Checkmate +2 ACC"
        return 0, 0, ""

    def summary(self, rescues):
        labels = {POWER: "+3 STR", CHARGE: f"Saber +{rescues} STR", TYPE_E: "+1 STR",
                  CHECKMATE: "+2 ACC · Destroy 1", LONG_RANGE: "Cannons R7 · Ignore sight",
                  SATURATED: "2 targets"}
        notes = [labels.get(name, name + " used") for name in self.used]
        if self.repeat_weapon:
            notes.insert(0, f"Repeat {self.repeat_weapon} · TL 0")
        return " · ".join(notes)
