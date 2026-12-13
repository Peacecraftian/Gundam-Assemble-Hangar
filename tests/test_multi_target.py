import unittest

from companion.attacks import load_attacks
from companion.catalog import load_catalog, load_unit_forms
from companion.match import Match, ZEONG_HEAD


class MultiTargetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()
        cls.attacks = load_attacks(cls.catalog)
        cls.head = load_unit_forms(cls.catalog)[ZEONG_HEAD]

    def game(self, actor, foes=("ST01-U01", "ST01-U04")):
        match = Match.new(["Blue", "Red"], "", 2, [[actor], list(foes)], self.catalog)
        for unit in match.units:
            match.deploy_unit(unit.id)
        match.move_token(1, 1, 10)
        return match

    def test_both_guntanks_and_zeong_share_roll_with_individual_modifiers(self):
        for number, index, cost in (("PA01-U03", 1, 3), ("DX01-U03", 0, 2), ("DX01-U09", 1, 4)):
            with self.subTest(number=number):
                m = self.game(number)
                weapon = self.attacks[number][index]
                m.unit(2).shield_active = 1
                m.unit(3).statuses = ["Fracture"]
                m.declare_attack(1, [2, 3], weapon, 4, 0)
                self.assertEqual((m.unit(1).phase, m.unit(1).round), (2, cost))
                m.save_attack_roll([1, 1, 9, 10], 0)
                m.save_attack_roll([3, 4, 9, 10], 0)
                m = Match.from_json(m.to_json())
                args = (weapon, 0, [-1, 1], [-1, 0])
                before = m.to_json()
                preview = m.preview_targets(*args)
                self.assertEqual([r.hits for r in preview], [2, 4])
                self.assertEqual([r.damage.damage for r in preview], [1, 8])
                self.assertEqual(m.to_json(), before)
                with self.assertRaises(ValueError):
                    m.resolve_attack(1, 2, 4)
                with self.assertRaises(ValueError):
                    m.resolve_targets(weapon, 0, [-1, 1], [0, "invalid"])
                self.assertEqual(m.to_json(), before)
                self.assertEqual(m.resolve_targets(*args), preview)
                self.assertEqual((m.unit(1).phase, m.unit(1).round), (2, cost))
                self.assertEqual(m.unit(2).shield_spent, 1)
                self.assertEqual(m.unit(3).statuses, [])
                self.assertIsNone(m.pending_attack)
                with self.assertRaises(ValueError):
                    m.resolve_targets(*args)

    def test_zeong_decision_and_carrier_and_garrison_are_independent(self):
        for escape in (True, False):
            m = self.game("DX01-U03", ("DX01-U09", "DX01-U06"))
            m.unit(2).hp = m.unit(3).hp = m.unit(2).energy = 1
            weapon = self.attacks["DX01-U03"][0]
            m.declare_attack(1, [0, 2, 3], weapon, 1, 0)
            m.save_attack_roll([4], 0)
            rows = m.resolve_targets(weapon, 0, [0]*3, [0]*3, escape_form=self.head if escape else None)
            self.assertEqual([r.can_escape for r in rows], [False, True, False])
            self.assertTrue(m.unit(3).disabled)
            self.assertEqual(m.unit(2).is_zeong_head, escape)
            self.assertEqual(m.total(0), 17 if escape else 26)
            self.assertEqual(m.unit(1).round, 2)

    def test_saturated_fire_spends_one_energy_and_applies_critical_through_shields(self):
        m = self.game("DX01-U11")
        gun, = self.attacks["DX01-U11"]
        before = m.to_json()
        with self.assertRaisesRegex(ValueError, "Energy"):
            m.declare_attack(1, [2, 3], gun, 3, 0)
        self.assertEqual(m.to_json(), before)
        m.unit(1).energy = 1
        m.unit(2).shield_active = 1
        m.declare_attack(1, [2, 3], gun, 3, 0)
        self.assertEqual(m.unit(1).energy, 0)
        m.save_attack_roll([9, 1, 1], 0)
        m.resolve_targets(gun, 0, [0, 0], [0, 0])
        for uid in (2, 3):
            self.assertIn("Disarm", m.unit(uid).statuses)
        self.assertEqual(m.unit(2).hp, m.unit(2).card.hp)
        self.assertEqual(m.unit(3).hp, m.unit(3).card.hp - 1)
        self.assertEqual(m.unit(1).round, 2)
        m.declare_attack(1, 2, gun, 3, 0)
        m.save_attack_roll([1, 1, 1], 0)
        m.resolve_attack(1, 2, 0)
        self.assertEqual(m.unit(1).energy, 0)

    def test_invalid_selections_never_pay_tl_or_energy(self):
        for number, index, ids in (("DX01-U09", 0, [2, 3]), ("DX01-U03", 1, [2, 3]),
                                  ("DX01-U11", 0, [2, 3, 0]), ("DX01-U03", 0, [2, 2]),
                                  ("DX01-U03", 0, []), ("DX01-U03", 0, [2, 1]),
                                  ("DX01-U03", 0, [2, 99])):
            m = self.game(number)
            m.unit(1).energy = 2
            before = m.to_json()
            with self.assertRaises(ValueError):
                m.declare_attack(1, ids, self.attacks[number][index], 3, 0)
            self.assertEqual(m.to_json(), before)

    def test_disarm_locks_terrain_and_blocks_all_critical_effects(self):
        m = self.game("DX01-U11")
        m.unit(1).energy = 1
        m.unit(1).statuses = ["Disarm"]
        gun, = self.attacks["DX01-U11"]
        m.declare_attack(1, [2, 3], gun, 2, 0, terrain=[-1, 1])
        m.save_attack_roll([3, 10], 0)
        with self.assertRaisesRegex(ValueError, "Disarm"):
            m.resolve_targets(gun, 0, [-1, 1], [0, 0])
        m.save_attack_roll([10, 1], 0, resolve_disarm=True)
        with self.assertRaisesRegex(ValueError, "locked"):
            m.resolve_targets(gun, 0, [0, 1], [0, 0])
        rows = m.resolve_targets(gun, 0, [-1, 1], [0, 0])
        self.assertEqual([r.hits for r in rows], [1, 1])
        self.assertTrue(all(not u.statuses for u in m.units))
