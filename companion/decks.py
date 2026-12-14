"""Tactics deck construction and finite draws, Core Rulebook v1.3 pp. 8, 12, 41–43.

Only printed deck requirements belong here. Targeting and effect text are
resolved at the table. Never infer faction from a model name or set prefix.
"""
from dataclasses import dataclass, field
from random import SystemRandom


# Printed card-trait labels in authoring/cards/Tactics Cards/SVG. Explicit
# unrestricted ranges keep newly published, unreviewed cards out of decks.
def _requirements():
    result = {}

    def group(series, first, last, trait=''):
        for index in range(first, last+1):
            result[f'{series}-T{index:02d}'] = trait

    for series, start, titles in (
        ('ST01', 1, ('Legendary Hero', 'Wing of Destruction', 'Final Stand')),
        ('ST01', 10, ('Fast Encounter', 'Crimson Cataclysm', 'Cold Justice')),
        ('PA01', 1, ('Elite Mobile Suit', 'In Position', 'Battlefield Bombarder')),
        ('EX01', 1, ("Laplace's Guardian", 'Petite Mobile Suit', 'Rapid Response')),
        ('EX02', 1, ('Protective Heroine', 'Silent Hunter', 'Frontline Duelist')),
        ('DX01', 1, ('Committed to the End', 'Bastion of Fire', 'Long-Range Support',
                     'Federation Backbone', 'Tactical Pod')),
        ('DX01', 16, ('Early Prototype', 'Charging Bulwark', 'Zeon’s Final Weapon',
                      'Minefield Architect', 'Last Reserves')),
    ):
        for index, title in enumerate(titles, start):
            group(series, index, index, title)
    group('ST01', 4, 9)
    group('ST01', 13, 18)
    group('PA01', 4, 5, 'Earth Federation')
    group('PA01', 6, 9)
    group('EX01', 4, 8, 'Londo Bell')
    group('EX01', 9, 9)
    group('EX02', 4, 8, 'Asticassia')
    group('EX02', 9, 9)
    group('DX01', 6, 12, 'Earth Federation')
    group('DX01', 13, 15)
    group('DX01', 21, 27, 'Zeon')
    group('DX01', 28, 30)
    group('DX01', 31, 31, 'Committed to the End')
    group('DX01', 32, 33, 'Earth Federation')
    group('DX01', 34, 34, 'Zeon’s Final Weapon')
    group('DX01', 35, 36, 'Zeon')
    return result


REQUIREMENTS = _requirements()
# Only traits referenced by the published Tactics library.
FACTIONS = {
    'Earth Federation': {'ST01-U01', 'EX01-U01', 'EX01-U02', 'EX01-U03',
                         'PA01-U01', 'PA01-U02', 'PA01-U03',
                         'DX01-U01', 'DX01-U02', 'DX01-U03', 'DX01-U04', 'DX01-U05', 'DX01-U06'},
    'Zeon': {'ST01-U04', 'DX01-U07', 'DX01-U08', 'DX01-U09', 'DX01-U10', 'DX01-U11', 'DX01-U12'},
    'Londo Bell': {'EX01-U01', 'EX01-U03'},
    'Asticassia': {'EX02-U01', 'EX02-U02', 'EX02-U03'},
}


def capacity(match):
    return 9 + 3 * max(0, match.phases - 2)


def access(match, side, number):
    """Return an explanation and the matching original squad member, if required."""
    if number not in REQUIREMENTS:
        return False, 'Requirement unverified', None
    need = REQUIREMENTS[number]
    if not need:
        return True, 'Any squad', None
    faction = FACTIONS.get(need)
    for unit in match.units:
        if unit.player != side:
            continue
        card = unit.original_card or unit.card
        if (card.number in faction if faction else card.title.replace("’", "'") == need.replace("’", "'")):
            return True, 'Trait match' if faction else 'Signature match', card
    return False, 'Requires trait' if faction else 'Requires signature', None


@dataclass
class PlayerDeck:
    cards: list[str] = field(default_factory=list)
    locked: bool = False
    pile: list[str] = field(default_factory=list)
    hand: list[str] = field(default_factory=list)
    discard: list[str] = field(default_factory=list)
    attached: list[str] = field(default_factory=list)
    drawn_phase: int = 0

    def scheduled(self, phase):
        return self.locked and bool(self.pile) and self.drawn_phase < phase

    def can_draw_extra(self, phase):
        return self.locked and bool(self.drawn_phase and self.pile) and not self.scheduled(phase)

    def apply(self, match, side, action, number=''):
        if match.winner is not None:
            raise ValueError('This match is complete.')
        limit = capacity(match)
        if action in ('add', 'remove', 'lock'):
            if self.locked:
                raise ValueError('The deck is locked.')
            if action == 'add':
                if not access(match, side, number)[0]:
                    raise ValueError('This squad cannot include that card.')
                if number in self.cards:
                    raise ValueError('Only one copy of each card is allowed.')
                if len(self.cards) >= limit:
                    raise ValueError('The deck is full.')
                self.cards.append(number)
            elif action == 'remove':
                if number not in self.cards:
                    raise ValueError('Select a card in this deck.')
                self.cards.remove(number)
            else:
                if (len(self.cards) != limit or len(set(self.cards)) != limit or
                        not all(access(match, side, card)[0] for card in self.cards)):
                    raise ValueError(f'Choose {limit} different eligible cards.')
                self.pile = self.cards.copy()
                SystemRandom().shuffle(self.pile)
                self.locked = True
        elif not self.locked:
            raise ValueError('Lock the deck first.')
        elif action == 'unlock' and not self.drawn_phase:
            self.pile.clear()
            self.locked = False
        elif action == 'draw' and self.scheduled(match.phase):
            self.drawn_phase += 1
            self.hand.extend(self.pile[:3])
            del self.pile[:3]
        elif action == 'extra' and self.can_draw_extra(match.phase):
            self.hand.append(self.pile.pop(0))
        elif action in ('play', 'attach') and number in self.hand:
            self.hand.remove(number)
            (self.discard if action == 'play' else self.attached).append(number)
        elif action == 'detach' and number in self.attached:
            self.attached.remove(number)
            self.discard.append(number)
        else:
            raise ValueError('That deck action is unavailable.')


def change_deck(match, side, action, number=''):
    if side not in (0, 1):
        raise ValueError('Choose a player.')
    match.decks[side].apply(match, side, action, number)


def deck_view(match, side, number='', zone='hand', reveal=False):
    """Both UIs use the same controls. Never expose the shuffled order."""
    deck = match.decks[side]
    count, limit = len(deck.cards), capacity(match)
    started = bool(deck.drawn_phase)
    mutable = match.winner is None
    ok, reason, unit = access(match, side, number) if number else (False, 'Select a card', None)
    rows = deck.cards
    heading, counter = 'Deck', f'{count} / {limit}'
    primary = secondary = footer = alternate = ''
    primary_action = footer_action = ''
    if not deck.locked:
        if number in deck.cards:
            primary = 'In deck'
        elif count >= limit:
            primary = 'Deck full'
        else:
            primary = 'Add to deck'
            if ok:
                primary_action = 'add'
        remaining = limit-count
        status = 'Deck ready' if not remaining else ('1 slot open' if remaining == 1 else f'{remaining} slots open')
        footer = 'Lock deck'
        if not remaining:
            footer_action = 'lock'
    else:
        rows = []
        status = f'{len(deck.pile)} left   ·   {len(deck.hand)} in hand'
        if not started:
            primary, primary_action = 'Edit deck', 'unlock'
            heading = 'Deck locked'
        else:
            heading = {'hand': 'Hand', 'attached': 'Attached', 'discard': 'Discard'}[zone]
            counter = str(len(getattr(deck, zone)))
            if zone != 'hand' or reveal:
                rows = getattr(deck, zone)
            if zone == 'hand' and number in rows:
                primary, secondary, primary_action = 'Play & discard', 'Attach', 'play'
            elif zone == 'attached' and number in rows:
                primary, primary_action = 'Discard', 'detach'
            if zone == 'hand':
                alternate = 'Hide hand' if reveal else 'Reveal hand'
        if deck.scheduled(match.phase):
            footer_action = 'draw'
            n = min(3, len(deck.pile))
            footer = f'Draw {n}  ·  ' + ('Opening' if not started else f'Phase {deck.drawn_phase+1}')
        elif deck.pile:
            footer, footer_action = 'Effect draw +1', 'extra'
        else:
            footer = 'Deck empty'
    return dict(heading=heading, counter=counter, rows=rows, limit=limit, started=started,
                locked=deck.locked, status=status, primary=primary, secondary=secondary, footer=footer,
                alternate=alternate, eligible=ok, reason=reason, requirement=REQUIREMENTS.get(number, ''),
                unit=unit.name if unit else '', image=unit.image if unit else '', unit_number=unit.number if unit else '',
                primary_action=primary_action if mutable else '', footer_action=footer_action if mutable else '')
