import unittest

from companion.attacks import die_result, load_attacks
from companion.catalog import load_catalog


class AttackRulesTests(unittest.TestCase):
    def test_natural_faces_ignore_accuracy(self):
        self.assertEqual(die_result(1, 99), "miss")
        self.assertEqual(die_result(9, -99), "critical")
        self.assertEqual(die_result(10, -99), "critical")
        self.assertEqual(die_result(8, 2), "hit")

    def test_middle_faces_use_modified_threshold(self):
        self.assertEqual(die_result(3, 1), "hit")
        self.assertEqual(die_result(4, -1), "miss")
        self.assertEqual(die_result(4, 0), "hit")
        self.assertEqual(die_result(8, -5), "miss")

    def test_current_cards_have_published_attack_profiles(self):
        catalog = load_catalog()
        attacks = load_attacks(catalog)
        self.assertEqual(attacks.keys(), catalog.keys() | {"DX01-U09A"})
        self.assertEqual([profile.strength for profile in attacks["EX02-U01"]], [3, 6])
        self.assertEqual(attacks["PA01-U02"][0].range, "SP")
        self.assertEqual(len(attacks["EX01-U02"]), 1)
        self.assertEqual(sum(len(attacks[f"DX01-U{i:02}"]) for i in range(1, 13)), 20)
        self.assertEqual(attacks["DX01-U03"][0].range, "SP")
        self.assertEqual(attacks["DX01-U09"][1].range, "SP")
        self.assertEqual([attacks[n][0].strength for n in ("DX01-U06", "DX01-U12")], [10, 13])
