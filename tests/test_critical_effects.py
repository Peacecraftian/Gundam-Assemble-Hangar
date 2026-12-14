import unittest

from companion.attacks import load_attacks
from companion.catalog import load_catalog, load_unit_forms
from companion.match import Match, preview_damage


class CriticalEffectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()
        cls.profiles = load_attacks(cls.catalog)

    def attack(self, number, index, *, faces=(9, 10), disarmed=False, target=2):
        m = Match.new(["Blue", "Red"], "", 2, [[number], ["DX01-U09"]], self.catalog)
        for u in m.units:
            m.deploy_unit(u.id)
        if disarmed:
            m.unit(1).statuses = ["Disarm"]
        m.declare_attack(1, target, self.profiles[number][index], len(faces), 0)
        m.save_attack_roll(faces, 0)
        return m

    def test_statuses_apply_once_through_shields_and_only_on_the_right_printing(self):
        for number, index, effect in (
                ("DX01-U01", 0, "Fracture"), ("DX01-U02", 0, "Disarm"),
                ("DX01-U03", 1, "Disarm"), ("DX01-U08", 0, "Slow"),
                ("DX01-U09", 0, "Slow"), ("DX01-U10", 0, "Disarm"),
                ("DX01-U11", 0, "Disarm"), ("PA01-U01", 0, "Fracture"),
                ("PA01-U01", 1, "Disarm"), ("PA01-U02", 0, "Fracture"),
                ("PA01-U03", 0, "Disarm"), ("ST01-U03", 0, "Slow"),
                ("ST01-U04", 0, "Fracture"), ("ST01-U05", 0, "Disarm"),
                ("EX01-U03", 0, "Slow"), ("EX02-U03", 0, "Disarm"),
                ("ST01-U02", 0, None)):
            with self.subTest(number=number):
                m = self.attack(number, index)
                target = m.unit(2)
                target.shield_active = 2
                m.resolve_attack(1, 2, 2)
                self.assertEqual(target.statuses, [effect] if effect else [])
                self.assertEqual(target.hp, target.card.hp)

    def test_fracture_only_after_damage_and_does_not_follow_defeat(self):
        for old, hp, escape, expected_hp, statuses in (
                (False, 13, False, 10, ["Fracture"]), (True, 13, False, 7, ["Fracture"]),
                (False, 2, False, 13, []), (False, 2, True, 3, ["Fracture"])):
            m = self.attack("DX01-U01", 0, faces=(9, 4, 4))
            target = m.unit(2)
            target.statuses = ["Fracture"] if old else []
            target.hp, target.energy = hp, 1
            form = load_unit_forms(self.catalog)["DX01-U09A"] if escape else None
            m.resolve_attack(1, 2, 3, escape_form=form)
            self.assertEqual((target.hp, target.statuses), (expected_hp, statuses))

    def test_energy_is_once_per_attack_and_can_trigger_on_garrisons(self):
        for number, index in (("DX01-U02", 1), ("DX01-U05", 0)):
            for uid in (0, 2):
                m = self.attack(number, index, target=uid)
                m.unit(2).shield_active = 2
                m.resolve_attack(1, uid, 2)
                self.assertEqual(m.unit(1).energy, 1)
        m = self.attack("DX01-U10", 0, target=0)
        m.resolve_attack(1, 0, 2)
        self.assertEqual(m.total(0), 2)

    def test_final_roll_and_disarm_gate_all_critical_effects(self):
        for number, index in (("DX01-U02", 1), ("DX01-U05", 0), ("DX01-U08", 0),
                              ("DX01-U01", 0), ("DX01-U04", 1), ("DX01-U11", 0)):
            for disarm in (False, True):
                m = self.attack(number, index, disarmed=disarm)
                m.unit(2).strength = 1
                m.save_attack_roll([9, 10] if disarm else [4, 5], 0, resolve_disarm=disarm)
                self.assertEqual(m.destroy_choices(), {})
                m.resolve_attack(1, 2, 2)
                self.assertEqual((m.unit(1).energy, m.unit(2).statuses, m.unit(2).strength), (0, [], 1))

    def test_destroy_one_before_shields_and_reject_missing_or_invalid_choices(self):
        for key in ("shield_active", "shield_spent", "strength", "speed"):
            m = self.attack("DX01-U04", 1)
            t = m.unit(2)
            t.shield_active = t.shield_spent = t.strength = t.speed = 1
            t.shield_slots = ["spent", "empty", "active", "empty", "empty"]
            before = m.to_json()
            for bad in ("", "energy", "hp"):
                with self.assertRaises(ValueError):
                    m.resolve_attack(1, 2, 2, destroy=bad)
                self.assertEqual(m.to_json(), before)
            damage = preview_damage(t, 2, 0, destroy=key)
            m.resolve_attack(1, 2, 2, destroy=key)
            self.assertEqual(t.card.hp - t.hp, damage.damage)
            self.assertEqual(damage.damage, 2 if key == "shield_active" else 1)
            self.assertEqual(t.shield_active, 0)
            self.assertEqual(t.shields.count("spent"), t.shield_spent)
            self.assertEqual(t.strength + t.speed + t.shield_spent, 3)
            if key.startswith("shield"):
                self.assertEqual(t.shields[2 if key == "shield_active" else 0], "empty")
            else:
                self.assertEqual(getattr(t, key), 0)

    def test_destroy_with_no_upgrade_or_on_miss(self):
        m = self.attack("DX01-U04", 1)
        self.assertEqual(m.destroy_choices(), {})
        m.resolve_attack(1, 2, 2)
        m = self.attack("DX01-U08", 1, faces=(1, 1))
        m.unit(2).strength = 2
        m.resolve_attack(1, 2, 0, destroy="strength")
        self.assertEqual(m.unit(2).strength, 1)
