import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .file_hash import current_digest


ASSETS = Path(__file__).resolve().parent.parent
ROUNDS = 10
UNIT_CARDS = "Unit Cards"
TACTICS_CARDS = "Tactics Cards"
PUBLISHED_IMAGE = re.compile(r"img_card_(?:front_)?([A-Z0-9]+-(?:U[0-9]+[A-Z]*|T[0-9]+))_en\.webp", re.IGNORECASE)
TACTIC_NUMBER = re.compile(r"[A-Z0-9]+-T[0-9]+")


@dataclass(frozen=True)
class Card:
    number: str
    name: str
    title: str
    hp: int
    vp: int
    timeline: int | None
    image: str
    mass_produced: bool = False

    @property
    def label(self):
        return f"{self.name} · {self.title} [{self.number}]"

    @property
    def is_carrier(self):
        return self.number in {"DX01-U06", "DX01-U12"}

    def can_add_to(self, roster):
        return self.mass_produced or self.number not in roster


@dataclass(frozen=True)
class UnitForm:
    """An alternate form with no starting Timeline slot or separate squad slot."""
    number: str
    parent: str
    name: str
    title: str
    hp: int
    vp: int
    image: str


@dataclass(frozen=True)
class TacticCard:
    number: str
    name: str
    image: str


@dataclass(frozen=True)
class RemoteWeapon:
    number: str
    name: str
    image: str
    parent: str
    icon_bounds: tuple[float, float, float, float]
    hp: int
    vp: int


def published_number(filename):
    match = PUBLISHED_IMAGE.fullmatch(filename)
    return match[1].upper() if match else None


def sortie_filename(printed):
    """Published companion artwork for a playable Unit's English rules front."""
    if isinstance(printed, str) and re.fullmatch(r'img_card_front_[a-z0-9]+-u[0-9]+[a-z]*_en\.webp', printed):
        return printed.replace('img_card_front_', 'img_card_', 1)
    return None


def read_manifest(cache):
    """Read fresh metadata for build steps that edit or verify a manifest."""
    try:
        entries = json.loads((cache / "sources.json").read_text(encoding="utf-8"))
        return entries if isinstance(entries, dict) else {}
    except (OSError, ValueError):
        return {}


@lru_cache(maxsize=8)
def _display_manifest(cache, digest):
    # Share one parsed manifest across cards until its contents change.
    return read_manifest(cache)


def display_record(cache, number):
    digest = current_digest(cache / "sources.json")
    if digest is None:
        return {}
    return _display_manifest(cache, digest).get(number, {})


def published_preview(display, number, manifest_digest):
    """Return the verified preview path and checksum, if available."""
    if not manifest_digest:
        return None
    try:
        record = _display_manifest(display, manifest_digest)[number]
        entry = record["variants"]["preview"]
        filename = entry["file"]
        if re.fullmatch(r'[A-Z0-9]+-[UT][0-9]+[A-Z]*-preview-[a-f0-9]{16}\.webp', filename):
            path = display / filename
            digest = current_digest(path)
            if digest and digest == entry["sha256"]:
                return path, digest
    except (KeyError, TypeError):
        pass
    return None


def card_image_paths(filename, directory=ASSETS, folder=UNIT_CARDS):
    if any(separator in filename for separator in ("/", "\\", ":")):
        return ()
    base = card_source_directory(directory, folder)
    number = published_number(filename)
    original = base / filename
    if not number:
        return (original,)
    display = directory / folder / "Display"
    verified = published_preview(display, number, current_digest(display / "sources.json"))
    preview = verified[0] if verified else display / f"{number}-preview.webp"
    return (preview,
            directory / ".build" / "card-renders" / folder / "PNG" / f"{number}.png",
            base / "PNG" / f"{number}.png", original)


def card_source_directory(directory, folder):
    source = directory / "authoring" / "cards" / folder
    return source if source.is_dir() else directory / folder


def load_card_image(filename, directory=ASSETS, *, folder=UNIT_CARDS, size, mode="RGB"):
    from PIL import Image

    for path in card_image_paths(filename, directory, folder):
        try:
            with Image.open(path) as image:
                image.thumbnail(size, Image.Resampling.LANCZOS, reducing_gap=2.0)
                return image.convert(mode)
        except (OSError, Image.DecompressionBombError):
            continue
    return None


def load_tactics(directory=ASSETS):
    folder = card_source_directory(directory, TACTICS_CARDS)
    originals = {}
    for path in sorted(path for path in folder.iterdir() if path.is_file() and path.suffix.lower() == '.webp'):
        number = published_number(path.name)
        if number and TACTIC_NUMBER.fullmatch(number):
            if number in originals:
                raise ValueError(f"Duplicate published image for {number}.")
            originals[number] = path.name
    numbers = set(originals)
    numbers.update(path.stem.upper() for path in (folder / "PNG").glob("*.png")
                   if TACTIC_NUMBER.fullmatch(path.stem.upper()))
    labels = directory / "tactics.json"
    names = json.loads(labels.read_text(encoding="utf-8"), object_pairs_hook=unique_keys) if labels.is_file() else {}
    return {number: TacticCard(number, names.get(number, number),
                               originals.get(number, f"img_card_{number.lower()}_en.webp"))
            for number in sorted(numbers)}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate catalog key {key!r}.")
        result[key] = value
    return result


def load_catalog(directory=ASSETS, *, verify_images=False):
    path = directory / "catalog.json"
    records = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    if not isinstance(records, dict) or not records:
        raise ValueError("The Unit Card catalog must contain at least one card.")

    catalog = {}
    for number, fields in records.items():
        if not re.fullmatch(r"[A-Z0-9]+(?:-[A-Z0-9]+)+", number):
            raise ValueError(f"Invalid published card number {number!r}.")
        if not isinstance(fields, dict) or fields.keys() - {"mass_produced"} != {
            "name", "title", "hp", "vp", "timeline", "image"
        }:
            raise ValueError(f"{number} has an incomplete or unexpected set of fields.")
        if type(fields.get("mass_produced", False)) is not bool:
            raise ValueError(f"{number} has an invalid Mass Produced flag.")
        for field in ("name", "title", "image"):
            if not isinstance(fields[field], str) or not fields[field].strip():
                raise ValueError(f"{number} has an invalid {field}.")
        for field, minimum in (("hp", 1), ("vp", 0), ("timeline", 1)):
            if type(fields[field]) is not int or fields[field] < minimum:
                raise ValueError(f"{number} has an invalid {field}.")
        if fields["timeline"] > ROUNDS:
            raise ValueError(f"{number} has an invalid starting Timeline round.")
        filename = fields["image"]
        if not any(path.is_file() for path in card_image_paths(filename, directory)):
            raise ValueError(f"{number} is missing its Unit Card image: {filename}.")
        if verify_images and load_card_image(filename, directory, size=(1, 1)) is None:
            raise ValueError(f"{number} has an unreadable Unit Card image: {filename}.")
        catalog[number] = Card(number, **fields)
    return catalog


def load_unit_forms(catalog, directory=ASSETS, *, check_images=True):
    path = directory / "unit_forms.json"
    if not path.exists():
        return {}
    records = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    if not isinstance(records, dict):
        raise ValueError("Expected Unit forms keyed by printed number.")
    forms = {}
    for number, fields in records.items():
        if not isinstance(fields, dict) or set(fields) != {"name", "title", "parent", "image", "hp", "vp"}:
            raise ValueError(f"{number}: incomplete Unit form.")
        form = UnitForm(number, **fields)
        if (not all(isinstance(s, str) and s.strip() for s in (form.parent, form.name, form.title, form.image))
                or number in catalog or form.parent not in catalog
                or type(form.hp) is not int or form.hp < 1 or type(form.vp) is not int or form.vp < 0
                or published_number(form.image) != number or not sortie_filename(form.image)
                or (check_images and not any(p.is_file() for p in card_image_paths(form.image, directory)))):
            raise ValueError(f"{number}: invalid Unit form or missing image.")
        forms[number] = form
    return forms


def load_remote_weapons(catalog, directory=ASSETS, *, verify_images=False):
    path = directory / "remote_weapons.json"
    records = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    if not isinstance(records, dict):
        raise ValueError("The Remote Weapon System catalog must be keyed by card number.")

    weapons = {}
    for number, fields in records.items():
        if not isinstance(fields, dict) or fields.keys() != {"name", "image", "parent", "icon_bounds", "hp", "vp"}:
            raise ValueError(f"{number} has an incomplete or unexpected set of Remote Weapon System fields.")
        for field in ("name", "image", "parent"):
            if not isinstance(fields[field], str) or not fields[field].strip():
                raise ValueError(f"{number} has an invalid {field}.")
        for field, minimum in (("hp", 1), ("vp", 0)):
            if type(fields[field]) is not int or fields[field] < minimum:
                raise ValueError(f"{number} has an invalid {field}.")
        filename, parent = fields["image"], fields["parent"]
        if not re.fullmatch(r"[A-Z0-9]+-U[0-9]+[A-Z]+", number) or published_number(filename) != number:
            raise ValueError(f"{number} does not match its published Remote Weapon System image: {filename}.")
        if parent not in catalog or number in catalog:
            raise ValueError(f"{number} must link to a playable parent ({parent}) and have its own card number.")
        bounds = fields["icon_bounds"]
        if not isinstance(bounds, list) or len(bounds) != 4 or any(type(value) not in (int, float) for value in bounds):
            raise ValueError(f"{number} has invalid companion icon bounds.")
        left, top, right, bottom = bounds
        if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
            raise ValueError(f"{number} has invalid companion icon bounds.")
        if verify_images and load_card_image(filename, directory, size=(1, 1)) is None:
            raise ValueError(f"{number} has an unreadable Remote Weapon System image: {filename}.")
        weapons[number] = RemoteWeapon(number, **{**fields, "icon_bounds": tuple(bounds)})
    return weapons
