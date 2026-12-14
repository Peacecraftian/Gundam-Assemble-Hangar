"""Original English Unit Card printings. Exercise the same declarations both clients use."""
import unittest

from companion.attacks import critical_bonus, load_attacks
from companion.catalog import load_catalog, load_unit_forms
from companion.match import Match, ZEONG_HEAD


class OriginalUnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()
        cls.attacks = load_attacks(cls.catalog)

    def battle(self, number, *enemies):
        match = Match.new(["A", "B"], "", 2, [[number], list(enemies or ["ST01-U01"])], self.catalog)
        for unit in match.units:
            match.deploy_unit(unit.id)
        return match

    def test_flat_bonuses_once_and_zero_system_counts_sevens(self):
        for number, index, damage in (
                ("ST01-U01", 1, 2), ("ST01-U03", 1, 1), ("ST01-U04", 1, 2),
                ("ST01-U05", 1, 1), ("ST01-U06", 1, 2), ("PA01-U02", 1, 1),
                ("PA01-U03", 1, 1), ("EX02-U01", 1, 2)):
            with self.subTest(number=number):
                gun = self.attacks[number][index]
                self.assertEqual(critical_bonus(number, gun, [7, 8], False), 0)
                self.assertEqual(critical_bonus(number, gun, [9, 10], False), damage)
                self.assertEqual(critical_bonus(number, gun, [10], True), 0)
        rifle = self.attacks["ST01-U02"][1]
        self.assertEqual(critical_bonus("ST01-U02", rifle, [7, 8, 9, 10, 7], False), 4)

    def test_ongoing_strength_is_added_once_to_both_weapons(self):
        for damage, expected in ((5, 0), (6, 1), (11, 1), (12, 2)):
            for weapon in self.attacks["ST01-U03"]:
                match = self.battle("ST01-U03")
                match.unit(1).hp -= damage
                match.declare_attack(1, 2, weapon, weapon.strength + 1, 0)
                self.assertEqual(match.pending_attack["count"], weapon.strength + 1 + expected)
        for weapon in self.attacks["ST01-U05"]:
            match = self.battle("ST01-U05")
            match.unit(2).statuses = ["Slow", "Fracture"]
            match.declare_attack(1, 2, weapon, 4, 0)
            self.assertEqual(match.pending_attack["count"], 6)
            self.assertEqual(weapon.modifiers([match.attack_target(0)]).strength, 0)

    def test_shield_deactivation_on_miss_and_disarm_and_no_preview_mutation(self):
        for number in ("ST01-U01", "EX02-U02"):
            for disarmed, hits in ((False, 0), (True, 1)):
                m = self.battle(number)
                t = m.unit(2)
                t.shield_active, t.shield_spent = 2, 1
                t.shield_slots = ["spent", "empty", "active", "empty", "active"]
                if disarmed:
                    m.unit(1).statuses = ["Disarm"]
                m.declare_attack(1, 2, self.attacks[number][1], 1, 0)
                m.save_attack_roll([9 if hits else 1], 0, resolve_disarm=disarmed)
                before = m.to_json()
                self.assertEqual(m.preview_attack_damage(t, hits, 0).damage, hits)
                self.assertEqual(m.to_json(), before)
                m.resolve_attack(1, 2, hits)
                self.assertEqual((t.shield_active, t.shield_spent, t.hp), (0, 3, t.card.hp - hits))
                self.assertEqual(t.shields, ("spent", "empty", "spent", "empty", "spent"))

    def test_upgrade_damage_includes_inactive_shields_and_caps_at_four(self):
        for number, expected in (("EX01-U01", 4), ("EX01-U02", 2)):
            unit = self.battle(number).unit(1)
            gun = self.attacks[number][-1]
            unit.shield_active = unit.shield_spent = unit.speed = unit.strength = 1
            self.assertEqual(critical_bonus(number, gun, [9, 10], False, attacker=unit), expected)
            unit.shield_spent = 5
            self.assertEqual(critical_bonus(number, gun, [10], False, attacker=unit), 4)
            self.assertEqual(critical_bonus(number, gun, [10], True, attacker=unit), 0)

    def test_unicorn_earns_strength_and_blocks_only_opposing_responses_in_its_attack(self):
        m = self.battle("EX01-U01", "DX01-U09")
        m.unit(2).energy = m.unit(2).hp = 1
        m.declare_attack(1, 2, self.attacks["EX01-U01"][0], 2, 0)
        m.save_attack_roll([9, 10], 0)
        self.assertFalse(m.attack_can_escape(m.unit(2)))
        with self.assertRaises(ValueError):
            m.resolve_attack(1, 2, 2, escape_form=load_unit_forms(self.catalog)[ZEONG_HEAD])
        self.assertEqual(m.unit(1).strength, 0)
        m.resolve_attack(1, 2, 2)
        self.assertEqual(m.unit(1).strength, 1)
        self.assertEqual(m.total(0), 9)
        for targets, expected in (([2], False), ([3], True)):
            m = self.battle("DX01-U01", "EX01-U01", "EX01-U02")
            m.unit(1).energy = 1
            m.declare_attack(1, targets, self.attacks["DX01-U01"][0], 2, 0)
            self.assertEqual(m.offers_newtype_reflexes(), expected)

    def test_original_patterns_and_per_target_fracture_timing(self):
        cannon, rifle = self.attacks["PA01-U02"]
        self.assertEqual((cannon.target_limit, rifle.target_limit, self.attacks["ST01-U02"][1].target_limit),
                         (4, 7, 9))
        self.assertIn("adjacent", rifle.targeting_hint)
        self.assertIn("Ignore line of sight", self.attacks["PA01-U03"][0].targeting_hint)
        m = self.battle("PA01-U02", "ST01-U01", "ST01-U02", "ST01-U03")
        m.unit(2).statuses = ["Fracture"]
        m.unit(3).shield_active = 3
        m.unit(4).hp = 1
        m.declare_attack(1, [2, 3, 4, 0], cannon, 3, 0)
        m.save_attack_roll([9, 5, 5], 0)
        m = Match.from_json(m.to_json())
        args = (cannon, 0, [0]*4, [0]*4)
        before = m.to_json()
        rows = m.preview_targets(*args)
        self.assertEqual([r.damage.damage for r in rows], [6, 0, 3, 3])
        self.assertEqual(m.to_json(), before)
        m.resolve_targets(*args)
        self.assertEqual([u.statuses for u in m.units[1:]], [["Fracture"], ["Fracture"], []])
        self.assertEqual(m.total(0), 12)
        self.assertEqual(m.unit(1).round, m.unit(1).card.timeline + 2)
