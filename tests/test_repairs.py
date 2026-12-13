import json
import unittest

from companion.abilities import RepairPlan, ability_options
from companion.catalog import load_catalog
from companion.match import GARRISON_DEFEAT, GARRISON_RESCUE, Match


class RepairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()

    def setUp(self):
        self.m = Match.new(["Blue", "Red"], "", 2,
                           [["DX01-U05", "DX01-U06", "DX01-U04", "DX01-U04"], ["DX01-U05"]], self.catalog)
        self.ball, self.base, self.gm, self.other, self.enemy = self.m.units
        for unit in self.m.units:
            self.m.deploy_unit(unit.id)
            unit.energy = 1
        self.gm.hp = 6

    def test_rescues_follow_player_across_phases_and_legacy_saves(self):
        m = self.m
        m.record_garrison(3, 1, GARRISON_RESCUE, note="North")
        m.record_garrison(2, 2, GARRISON_RESCUE)
        m.record_garrison(1, 2, GARRISON_DEFEAT)
        m.record_garrison(5, 1, GARRISON_RESCUE)
        m.record_score(0, 1, 2, "Garrison rescue")
        m.record_score(0, 2, 6, "Scenario goal")
        legacy = json.loads(m.to_json())
        for entry in legacy["scores"]:
            del entry["rescue"]
        saved = Match.from_json(json.dumps(legacy))
        self.assertEqual(saved.to_json(), m.to_json())
        saved.record_score(0, 1, 2, saved.scores[0].reason)
        saved = Match.from_json(saved.to_json())
        self.assertEqual((saved.rescue_count(0), saved.rescue_count(1)), (2, 1))
        plan = RepairPlan(saved, 1)
        before = saved.to_json()
        self.assertIn("HP 6 → 8", plan.preview("3"))
        self.assertEqual(saved.to_json(), before)
        plan.apply("3")
        self.assertEqual((saved.unit(1).energy, saved.unit(3).hp), (0, 8))

    def test_white_base_caps_hp_and_leaves_other_state_untouched(self):
        self.gm.hp = 9
        self.gm.statuses = ["Fracture", "Slow"]
        self.gm.shield_active = 1
        self.gm.shield_spent = 1
        self.base.statuses = ["Disarm"]
        expected = Match.from_json(self.m.to_json())
        expected.unit(2).energy -= 1
        expected.unit(3).hp = 10
        plan = RepairPlan(self.m, 2)
        self.assertIn("HP 9 → 10", plan.preview("3"))
        plan.apply("3")
        self.assertEqual(self.m.to_json(), expected.to_json())

    def test_targets_exclude_self_enemy_full_hp_reserve_disabled_and_components(self):
        self.base.hp = self.ball.hp = self.enemy.hp = 2
        self.m.record_garrison(3, 1, GARRISON_RESCUE)
        self.m.defeat_unit(2, 1)
        self.gm.deployed = False
        plan = RepairPlan(self.m, 1)
        self.assertFalse(plan.targets)
        before = self.m.to_json()
        for key in ("0", "1", "2", "3", "4", "5", "3:EX02-U01A"):
            with self.assertRaises(ValueError):
                plan.apply(key)
        self.assertEqual(self.m.to_json(), before)
        self.gm.deployed = True
        self.assertEqual(list(plan.targets), ["3"])
        for key in ("1", "5"):
            with self.assertRaises(ValueError):
                plan.apply(key)

    def test_failed_repairs_never_charge(self):
        plan = RepairPlan(self.m, 1)
        with self.assertRaisesRegex(ValueError, "Rescue"):
            plan.apply("3")
        self.assertEqual(self.ball.energy, 1)
        self.m.record_garrison(3, 1, GARRISON_RESCUE)
        self.ball.energy = 0
        with self.assertRaisesRegex(ValueError, "Energy"):
            plan.apply("3")
        self.ball.energy = 1
        self.ball.deployed = False
        with self.assertRaisesRegex(ValueError, "Reserve"):
            plan.apply("3")
        self.ball.deployed = True
        self.m.pending_attack = {"attacker": 5}
        with self.assertRaisesRegex(ValueError, "attack"):
            plan.apply("3")
        self.m.pending_attack = None
        self.m.finish()
        with self.assertRaisesRegex(ValueError, "complete"):
            plan.apply("3")
        self.assertEqual((self.ball.energy, self.gm.hp), (1, 6))

    def test_only_printed_commands_are_offered(self):
        self.assertEqual([a.name for a in ability_options(self.ball)], ["Emergency Repairs", "Other ability"])
        self.assertEqual([a.name for a in ability_options(self.base)], ["Battlefield Assistance", "Other ability"])
        with self.assertRaises(ValueError):
            RepairPlan(self.m, 3)
