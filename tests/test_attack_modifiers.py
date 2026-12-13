import unittest

from companion.attacks import critical_bonus, load_attacks
from companion.catalog import load_catalog
from companion.match import Match


class AttackModifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()
        cls.profiles = load_attacks(cls.catalog)

    def game(self, actor):
        match = Match.new(["Blue", "Red"], "", 2, [[actor], ["DX01-U02", "DX01-U09", "DX01-U06", "DX01-U12"]],
                          self.catalog)
        for unit in match.units:
            match.deploy_unit(unit.id)
        return match

    def test_vp_and_carrier_checks_include_boundary_but_exclude_garrisons(self):
        # Garrison, 8 VP, 9 VP, White Base, Musai
        for card, index, bonuses in (
            ("DX01-U01", 1, (0, 0, 3, 3, 3)),
            ("DX01-U01", 0, (0, 0, 0, 0, 0)),
            ("DX01-U12", 0, (0, 0, 0, 3, 3)),
        ):
            weapon = self.profiles[card][index]
            for target, bonus in zip((0, 2, 3, 4, 5), bonuses):
                with self.subTest(card=card, target=target, weapon=weapon.name):
                    m = self.game(card)
                    m.declare_attack(1, target, weapon, weapon.strength, 0)
                    self.assertEqual(m.pending_attack["count"], weapon.strength + bonus)

    def test_entrenched_applies_once_and_can_stack_with_long_range(self):
        for index, ids, count in ((0, [2, 3, 4], 5), (1, [2], 9)):
            m = self.game("DX01-U03")
            m.unit(1).energy = 1
            gun = self.profiles["DX01-U03"][index]
            m.declare_attack(1, ids, gun, gun.strength, 0, entrenched=True, spend=index == 1)
            self.assertEqual(m.pending_attack["count"], count)
            self.assertEqual(m.unit(1).energy, 1-index)
        self.assertFalse(any(w.objective_check for w in self.profiles["PA01-U03"]))

    def test_illegal_options_or_excess_dice_do_not_charge(self):
        m = self.game("DX01-U09")
        waist, arm = self.profiles["DX01-U09"]
        for gun, energy, count, options in (
            (arm, 0, 6, dict(spend=True)), (arm, 1, 59, dict(spend=True)),
            (waist, 1, 4, dict(spend=True)), (arm, 1, 6, dict(entrenched=True)),
        ):
            m.unit(1).energy = energy
            before = m.to_json()
            with self.assertRaises(ValueError):
                m.declare_attack(1, 2, gun, count, 0, **options)
            self.assertEqual(m.to_json(), before)

    def test_newtype_reflexes_only_on_eligible_rolled_attacks(self):
        for card, energy, count, stage in (
            ("PA01-U01", 1, 4, "rolled"), ("DX01-U01", 0, 4, "rolled"),
            ("DX01-U01", 1, 1, "rolled"), ("DX01-U01", 1, 4, "unrolled"),
            ("DX01-U01", 1, 4, "finalized"),
        ):
            m = self.game(card)
            m.unit(1).energy = energy
            m.unit(1).statuses = ["Disarm"]
            m.declare_attack(1, 2, self.profiles[card][0], count, 0)
            if stage != "unrolled":
                m.save_attack_roll([1] * count, 0, resolve_disarm=stage == "finalized")
            before = m.to_json()
            with self.assertRaises(ValueError):
                m.use_newtype_reflexes([0, 1], 0)
            self.assertEqual(m.to_json(), before)

    def test_card_critical_damage_is_capped_or_once_and_disarm_blocks_it(self):
        for card, index, cap in (("DX01-U01", 1, 4), ("DX01-U06", 0, 4), ("DX01-U12", 0, 4),
                                 ("DX01-U07", 1, 1), ("DX01-U08", 1, 1), ("ST01-U04", 1, 0)):
            gun = self.profiles[card][index]
            for n in (0, 1, 2, 5):
                values = [8] + [9] * n
                self.assertEqual(critical_bonus(card, gun, values, False), min(n, cap))
                self.assertEqual(critical_bonus(card, gun, values, True), 0)
