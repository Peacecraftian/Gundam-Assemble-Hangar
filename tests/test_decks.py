import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from companion.catalog import load_catalog, load_tactics
from companion.decks import FACTIONS, REQUIREMENTS, access, capacity, change_deck, deck_view
from companion.match import Match
from companion.storage import MatchStore, SaveConflict

ROOT = Path(__file__).resolve().parents[1]
FREE = [key for key, value in REQUIREMENTS.items() if not value]


def squad():
    return Match.new(['Blue', 'Red'], '', 2, [['DX01-U09'], ['ST01-U01']], load_catalog())


def fill(match, side=0):
    for card in FREE[:capacity(match)]:
        change_deck(match, side, 'add', card)
    change_deck(match, side, 'lock')


class DeckTests(unittest.TestCase):
    def test_requirements_match_all_published_masters(self):
        self.assertEqual(set(REQUIREMENTS), set(load_tactics()))
        cards = ROOT / 'authoring/cards'
        for number, need in REQUIREMENTS.items():
            root = ET.parse(cards / 'Tactics Cards/SVG' / (number+'.svg'))
            self.assertEqual(need, root.findtext(".//*[@id='card-trait']", ''), number)
        for number, card in load_catalog().items():
            root = ET.parse(cards / 'Unit Cards/SVG' / (number+'.svg'))
            traits = [node.text for node in root.iter() if node.get('id','').startswith('trait-')
                      and node.get('id').endswith('-text')]
            for need, members in FACTIONS.items():
                self.assertEqual(need in traits, number in members, number)
            self.assertEqual(card.title, traits[0], number)

    def test_old_save_and_original_squad_access(self):
        match = squad()
        payload = match.to_json()
        self.assertNotIn('decks', json.loads(payload))
        match = Match.from_json(payload)
        for card in ('DX01-T18','DX01-T24','DX01-T34'):
            self.assertTrue(access(match, 0, card)[0])
            self.assertFalse(access(match, 1, card)[0])
        self.assertTrue(access(match, 1, 'ST01-T01')[0])
        self.assertFalse(access(match, 1, 'PA01-T01')[0])
        self.assertTrue(access(match, 1, 'DX01-T06')[0])
        self.assertFalse(access(match, 1, 'EX01-T04')[0])
        self.assertFalse(access(match, 1, 'NEW-T01')[0])
        match.unit(1).original_card = match.unit(1).card
        match.unit(1).card = match.unit(2).card
        self.assertTrue(access(match, 0, 'DX01-T18')[0])

    def test_legality_and_player_isolation(self):
        match = squad()
        for action, card in [('lock',''), ('add','ST01-T01'), ('add','missing'), ('draw','')]:
            with self.assertRaises(ValueError):
                change_deck(match, 0, action, card)
        for side in (0,1):
            change_deck(match, side, 'add', FREE[0])
        with self.assertRaises(ValueError):
            change_deck(match, 0, 'add', FREE[0])
        change_deck(match, 0, 'remove', FREE[0])
        fill(match)
        self.assertEqual(match.decks[1].cards, FREE[:1])
        with self.assertRaises(ValueError):
            change_deck(match, 0, 'remove', FREE[0])
        change_deck(match, 0, 'unlock')
        with self.assertRaises(ValueError):
            change_deck(match, 0, 'add', FREE[10])
        change_deck(match, 0, 'lock')
        change_deck(match, 0, 'draw')
        self.assertEqual(deck_view(match, 0)['rows'], [])
        self.assertEqual(len(deck_view(match, 0, reveal=True)['rows']), 3)
        for action in ('draw', 'unlock', 'lock'):
            with self.assertRaises(ValueError):
                change_deck(match, 0, action)

    def test_finite_deck_phase_draws_and_attached_cards(self):
        match = squad()
        match.phases = 3
        fill(match)
        deck = match.decks[0]
        self.assertEqual(len(deck.pile), 12)
        order = deck.pile.copy()
        for phase in (1,2,3):
            match.phase = phase
            change_deck(match, 0, 'draw')
            self.assertEqual(deck.hand, order[:3*phase])
        match.phase = 1
        with self.assertRaises(ValueError):
            change_deck(match, 0, 'draw')
        change_deck(match, 0, 'play', order[1])
        change_deck(match, 0, 'attach', order[0])
        self.assertEqual(deck.attached, order[:1])
        change_deck(match, 0, 'detach', order[0])
        self.assertEqual(deck.discard, [order[1],order[0]])
        for _ in range(3):
            change_deck(match, 0, 'extra')
        with self.assertRaises(ValueError):
            change_deck(match, 0, 'extra')
        self.assertCountEqual(deck.hand+deck.discard, deck.cards)
        match.winner=1
        with self.assertRaises(ValueError):
            change_deck(match, 0, 'play', deck.hand[0])

    def test_undo_preserves_shuffled_order_and_conflict(self):
        match = squad()
        fill(match)
        order = match.decks[0].pile.copy()
        with tempfile.TemporaryDirectory() as folder:
            store = MatchStore(Path(folder)/'test.sqlite3')
            try:
                rev = store.save(match, 0)
                change_deck(match, 0, 'draw')
                next_rev = store.save(match, rev)
                self.assertEqual(store.load()[0].decks, match.decks)
                with self.assertRaises(SaveConflict):
                    store.save(match, rev)
                restored, _ = store.undo(next_rev)
                self.assertEqual(restored.decks[0].pile, order)
                self.assertFalse(restored.decks[0].hand)
            finally:
                store.close()
