import json
import shutil
import tempfile
import unittest
from pathlib import Path

from companion.storage import SaveConflict
from platforms.android.app.src.main.python.tablet import Session


class TabletSessionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        repo = Path(__file__).resolve().parents[1]
        for name in ("catalog.json", "unit_forms.json", "scenarios.json", "attacks.json", "remote_weapons.json"):
            shutil.copyfile(repo / name, self.root / name)
        self.s = Session(self.root)
        self.addCleanup(lambda: self.s.close())

    def start(self, scenario=""):
        self.s.start("Blue", "Red", 2, scenario, json.dumps([["EX01-U03"], ["EX02-U03"]]))

    def reopen(self):
        self.s.close()
        self.s = Session(self.root)

    def test_multi_target_roll_reopens_and_undo_restores_saturated_fire(self):
        self.s.start("Blue", "Red", 2, "", json.dumps([["DX01-U11"], ["ST01-U01", "DX01-U09"]]))
        s = self.s
        for uid in (1, 2, 3):
            s.deploy(uid)
        s.energize(1)
        s.energize(3)
        before = s.match.to_json()
        gun, = s.attacks(1)
        s.declare_targets(1, "[2,3]", gun.name, 3, 0, "[0,0]")
        paid = (s.unit(1).round, s.unit(1).energy)
        self.assertEqual(paid, (6, 0))
        s.settle_roll("[1,4,9]", 0, False)
        s.settle_roll("[3,4,9]", 0, False)
        self.reopen()
        s = self.s
        self.assertEqual(json.loads(s.pending())["targets"], [2, 3])
        roll = json.dumps({"values": [3, 4, 9], "accuracy": 0})
        args = (roll, "[-1,1]", "[0,10]")
        rows = s.preview_group(*args)
        self.assertEqual([r.hits for r in rows], [1, 3])
        self.assertTrue(rows[1].can_escape)
        with self.assertRaises(ValueError):
            s.finish_group(roll.replace("3, 4", "2, 4"), "[-1,1]", "[0,10]", True)
        s.finish_group(*args, True)
        self.assertEqual((s.unit(1).round, s.unit(1).energy), paid)
        self.assertTrue(s.unit(3).is_zeong_head)
        self.assertEqual(s.unit(2).statuses, ["Disarm"])
        self.assertEqual(s.unit(3).statuses, ["Disarm"])
        self.assertEqual(s.match.total(0), 0)
        self.reopen()
        self.s.undo()
        self.assertEqual(self.s.match.to_json(), before)

    def test_optional_strength_paid_once_across_rerolls_reopen_and_undo(self):
        s = self.s
        s.start("Blue", "Red", 2, "", json.dumps([["DX01-U09"], ["DX01-U01", "DX01-U06"]]))
        for uid in (1, 2, 3):
            s.deploy(uid)
        s.energize(1)
        before = s.match.to_json()
        arm = s.attacks(1)[1]
        preview = s.attack_modifiers(1, "[2,3]", arm.name, False, True)
        self.assertEqual((preview.strength, preview.energy), (2, 1))
        self.assertEqual(s.match.to_json(), before)
        s.declare_targets(1, "[2,3]", arm.name, 6, 0, "[0,0]", False, True)
        self.assertEqual((s.unit(1).energy, s.unit(1).round), (0, 9))
        s.settle_roll("[1,1,1,1,1,1,1,1]", 0, False)
        values = [1, 1, 1, 1, 1, 4, 9, 10]
        s.settle_roll(json.dumps(values), 0, False)
        self.reopen()
        s = self.s
        self.assertEqual(json.loads(s.pending())["count"], 8)
        s.finish_group(json.dumps(dict(values=values, accuracy=0)), "[0,0]", "[0,0]", False)
        self.assertEqual((s.unit(1).energy, s.unit(1).round), (0, 9))
        self.assertEqual([s.unit(i).card.hp - s.unit(i).hp for i in (2, 3)], [4, 4])
        self.reopen()
        self.s.undo()
        self.assertEqual(self.s.match.to_json(), before)

    def test_critical_upgrade_choice_before_disarm_reopens_and_undoes_once(self):
        s = self.s
        s.start("Blue", "Red", 2, "", json.dumps([["DX01-U08"], ["DX01-U02"]]))
        s.deploy(1)
        s.deploy(2)
        s.upgrade(2, "shields")
        s.upgrade(2, "speed")
        s.condition(1, "Disarm")
        before = s.match.to_json()
        gun = s.attacks(1)[1]
        s.declare(1, 2, gun.name, 2, 0)
        s.settle_roll("[4,1]", 0, False)
        self.assertEqual(set(json.loads(s.pending())["destroy_choices"]), {"speed", "shield_active"})
        with self.assertRaises(ValueError):
            s.settle_roll("[9,1]", 0, True)
        self.assertIn("Disarm", s.unit(1).statuses)
        s.settle_roll("[9,1]", 0, True, "shield_active")
        self.reopen()
        s = self.s
        self.assertFalse(json.loads(s.pending())["destroy_choices"])
        self.assertEqual(s.unit(2).shield_active, 0)
        self.assertEqual(s.roll_bonus(1, gun.name, "[9,1]"), 0)
        s.finish_attack(1, 2, "[9,1]", 0, 0, gun.name)
        self.assertEqual(s.unit(2).hp, s.unit(2).card.hp - 1)
        self.assertEqual(s.unit(2).speed, 1)
        self.reopen()
        self.s.undo()
        self.assertEqual(self.s.match.to_json(), before)

    def test_repairs_and_rescue_count_survive_reopen_and_undo(self):
        self.s.start("Blue", "Red", 2, "", json.dumps([["DX01-U04"], ["DX01-U05", "DX01-U06", "DX01-U04"]]))
        for uid in (2, 3, 4):
            self.s.deploy(uid)
        self.s.change(4, "hp", -4)
        self.s.change(2, "energy", 1)
        self.s.change(3, "energy", 1)
        self.s.garrison_rescue(4)
        self.s.garrison_rescue(3)
        self.s.undo()
        self.reopen()
        for uid, name, hp in ((2, "Emergency Repairs", 7), (3, "Battlefield Assistance", 8)):
            before = self.s.match.to_json()
            self.assertEqual(self.s.ability_names(uid)[0], name)
            plan = self.s.ability_plan(uid, name)
            self.assertEqual(list(plan.targets), ["4"])
            self.assertIn(f"HP 6 → {hp}", plan.preview("4"))
            self.s.ability_repair(uid, "4")
            self.reopen()
            self.assertEqual((self.s.unit(uid).energy, self.s.unit(4).hp), (0, hp))
            self.s.undo()
            self.assertEqual(self.s.match.to_json(), before)

    def test_ability_damage_oggo_shared_undo_and_reopen(self):
        s = self.s
        s.start("Blue", "Red", 2, "", json.dumps([["DX01-U11", "DX01-U09"], ["DX01-U02", "DX01-U04"]]))
        for uid in (1, 2, 3, 4):
            s.deploy(uid)
        s.upgrade(3, "shields")
        s.condition(3, "Fracture")
        before = s.match.to_json()
        name = s.ability_names(1)[0]
        self.assertEqual(name, "Artillery Support")
        args = (1, name, 1, '["3","4","0"]', 1, 0)
        self.assertEqual([r.damage for r in s.ability_preview(*args)], [1, 2, 2])
        self.assertEqual(before, s.match.to_json())
        s.ability_damage(*args, False)
        self.reopen()
        self.assertEqual(self.s.unit(3).hp, self.s.unit(3).card.hp - 1)
        self.assertEqual(self.s.unit(4).hp, self.s.unit(4).card.hp - 2)
        self.assertEqual(self.s.unit(3).statuses, ["Fracture"])
        self.assertEqual(self.s.match.total(0), 2)
        self.s.undo()
        self.assertEqual(before, self.s.match.to_json())

    def test_critical_upgrade_android_preview_includes_destroyed_shield(self):
        s = self.s
        s.start("Blue", "Red", 2, "", json.dumps([["DX01-U04"], ["DX01-U09"]]))
        s.deploy(1)
        s.deploy(2)
        s.upgrade(2, "shields")
        gun = s.attacks(1)[1]
        s.declare(1, 2, gun.name, 2, 0)
        s.settle_roll("[9,1]", 0, False)
        preview = json.loads(s.damage_preview(2, 1, 0, 0, "shield_active"))
        self.assertEqual(preview["hp_loss"], 1)
        self.assertEqual(s.unit(2).shield_active, 1)
        s.finish_attack(1, 2, "[9,1]", 0, 0, gun.name, False, "shield_active")
        self.assertEqual(s.unit(2).hp, preview["remaining"])
        self.assertEqual(s.unit(2).shield_spent, 0)

    def test_newtype_reflexes_persist_across_reroll_and_reopen(self):
        s = self.s
        s.start("Blue", "Red", 2, "", json.dumps([["DX01-U01"], ["DX01-U02"]]))
        s.deploy(1)
        s.deploy(2)
        s.energize(1)
        s.energize(1)
        before = s.match.to_json()
        gun = s.attacks(1)[1]
        s.declare(1, 2, gun.name, 7, 0)
        self.assertTrue(json.loads(s.pending())["offer_reflexes"])
        values = "[1,2,3,1,2,3,10]"
        s.settle_roll(values, 0, False)
        for bad in ("[0]", "[2,2]", "[0,1,2]", "[-1,2]", "[1,7]", "[true,1]"):
            with self.assertRaises(ValueError):
                s.use_reflexes(bad, 0, values)
        with self.assertRaises(ValueError):
            s.use_reflexes("[1,3]", 0, "[2,2,3,1,2,3,10]")
        self.assertEqual(s.unit(1).energy, 2)
        s.use_reflexes("[1,3]", -1, values)
        changed = [1, 9, 3, 9, 2, 3, 10]
        self.assertEqual(json.loads(s.pending())["values"], changed)
        self.assertEqual(s.roll_bonus(1, gun.name, json.dumps(changed)), 3)
        changed[0] = 9
        s.settle_roll(json.dumps(changed), -1, False)
        self.reopen()
        s = self.s
        self.assertFalse(json.loads(s.pending())["offer_reflexes"])
        self.assertEqual(s.unit(1).energy, 1)
        with self.assertRaises(ValueError):
            s.use_reflexes("[2,4]", -1, json.dumps(changed))
        s.finish_attack(1, 2, json.dumps(changed), -1, 0, gun.name)
        self.assertEqual(s.unit(2).hp, s.unit(2).card.hp - 8)
        self.reopen()
        self.s.undo()
        self.assertEqual(self.s.match.to_json(), before)

    def test_zeong_escape_and_head_attack_resume_on_tablet(self):
        self.s.start("Blue", "Red", 2, "", json.dumps([["ST01-U02"], ["DX01-U09"]]))
        s = self.s
        s.deploy(1)
        s.deploy(2)
        s.energize(2)
        before = s.match.to_json()
        rifle = "Twin Buster Rifle"
        s.declare(1, 2, rifle, 1, 0)
        s.settle_roll("[9]", 0, False)
        s.finish_attack(1, 2, "[9]", 0, 15, rifle, True)
        self.reopen()
        s = self.s
        self.assertEqual((s.unit(2).hp, s.unit(2).energy, s.match.total(0)), (3, 0, 0))
        self.assertNotIn("DX01-U09A", s.catalog)
        cannon, = s.attacks(2)
        self.assertEqual((cannon.timeline, cannon.range, cannon.strength, cannon.accuracy), (2, 3, 4, 1))
        roll = "[3,9,10,1]"
        s.declare(2, 1, cannon.name, 4, cannon.accuracy)
        s.settle_roll(roll, 1, False)
        self.reopen()
        s = self.s
        self.assertEqual(s.roll_bonus(2, cannon.name, roll), 2)
        self.assertEqual(s.roll_bonus(2, cannon.name, "[4,5,6,7]"), 0)
        s.finish_attack(2, 1, roll, 1, 0, cannon.name)
        self.assertEqual(s.unit(2).round, 7)
        self.assertEqual(s.unit(1).hp, s.unit(1).card.hp - 5)
        s.unit_defeat(2)
        self.assertEqual((s.unit(2).card.number, s.unit(2).deployed, s.match.total(0)), ("DX01-U09", False, 9))
        s.undo()
        s.undo()
        s.undo()
        self.assertEqual(s.match.to_json(), before)

    def test_carrier_disable_and_undo_on_tablet(self):
        self.s.start("Blue", "Red", 2, "", json.dumps([["ST01-U02"], ["DX01-U12"]]))
        self.s.deploy(1)
        self.s.deploy(2)
        before = self.s.match.to_json()
        rifle = "Twin Buster Rifle"
        self.s.declare(1, 2, rifle, 1, 0)
        self.s.settle_roll("[10]", 0, False)
        self.s.finish_attack(1, 2, "[10]", 0, 50, rifle)
        self.reopen()
        s = self.s
        self.assertEqual(s.match.total(0), 12)
        self.assertEqual(s.unit(2).deployment_label, "Disabled")
        self.assertFalse(s.attacks(2))
        with self.assertRaisesRegex(ValueError, "disabled"):
            s.declare(1, 2, rifle, 1, 0)
        with self.assertRaisesRegex(ValueError, "disabled"):
            s.unit_defeat(2)
        s.undo()
        self.assertEqual(s.match.to_json(), before)

    def test_declared_zero_system_rifle_resumes_and_undo_restores_everything(self):
        self.s.start("Blue", "Red", 2, "", json.dumps([["ST01-U02"], ["EX02-U03"]]))
        s = self.s
        s.deploy(1)
        s.deploy(2)
        before = s.match.to_json()
        rifle = "Twin Buster Rifle"
        s.declare(1, 2, rifle, 6, -9)
        self.assertEqual(s.unit(1).round, 7)
        rolled = "[7,8,9,10,7,1]"
        s.settle_roll(rolled, -9, False)
        self.reopen()
        s = self.s
        self.assertEqual(json.loads(s.pending())["values"], json.loads(rolled))
        self.assertEqual(s.roll_bonus(1, rifle, rolled), 4)
        s.finish_attack(1, 2, rolled, -9, 0, rifle)
        self.assertEqual(s.unit(2).hp, s.unit(2).card.hp-9)
        self.assertEqual(s.unit(1).round, 7)
        with self.assertRaises(ValueError):
            s.finish_attack(1, 2, rolled, -9, 0, rifle)
        s.undo()
        self.assertEqual(s.match.to_json(), before)
        s.condition(1, "Disarm")
        disarmed = s.match.to_json()
        s.declare(1, 0, rifle, 1, -9)
        s.settle_roll("[7]", -9, False)
        s.settle_roll("[8]", -9, True)
        self.assertEqual(s.roll_bonus(1, rifle, "[8]"), 0)
        s.finish_attack(1, 0, "[8]", -9, 0, rifle)
        self.assertEqual(s.match.total(0), 2)
        s.undo()
        self.assertEqual(s.match.to_json(), disarmed)

    def test_failed_save_does_not_leak_nested_changes_into_live_match(self):
        self.start()
        self.s.deploy(1)
        other = Session(self.root)
        self.addCleanup(other.close)
        other.change(1, "energy", 1)
        with self.assertRaises(SaveConflict):
            self.s.condition(1, "Slow")
        self.assertEqual(self.s.unit(1).statuses, [])
        self.assertEqual(self.s.unit(1).energy, 0)

    def test_reserve_and_tabletop_garrison_paths(self):
        self.start()
        s = self.s
        before = s.match.to_json()
        with self.assertRaisesRegex(ValueError, "Reserve"):
            s.condition(1, "Slow")
        with self.assertRaisesRegex(ValueError, "Reserve"):
            s.service(1, json.dumps(dict(hp=1, energy=0, deployed=False, statuses=["Fracture"],
                      note="", upgrades=dict(speed=0,strength=0,shield_active=0,shield_spent=0))))
        s.blocked_deployment(1)
        self.assertEqual((s.unit(1).deployed,s.unit(1).round,s.unit(1).energy),(False,4,1))
        s.undo()
        self.assertEqual(s.match.to_json(), before)
        s.deploy(1)
        with self.assertRaises(ValueError):
            s.blocked_deployment(1)
        w = s.attacks(1)[0]
        s.declare(1, 0, w.name, 1, 0)
        s.settle_roll("[1]", 0, False)
        s.finish_attack(1, 0, "[1]", 0, 0, w.name)
        self.assertEqual((s.unit(1).round,s.match.total(0)),(2+w.timeline,0))
        s.garrison_defeat(1)
        self.assertEqual((s.unit(1).round,s.match.total(0)),(2+w.timeline,2))
        s.garrison_defeat(1, 3)
        self.assertEqual((s.unit(1).round,s.match.total(0)),(5+w.timeline,4))

    def test_official_copy_and_import_get_distinct_ids_and_resume_the_selected_map(self):
        s = self.s
        official = next(iter(s.official))
        record = json.loads(s.battlefield(official))["scenario"]
        record["palette"] = "space"
        record["cells"]["01-01"] = {"terrain": "height2", "special_terrain": "water", "token": "energy"}
        contents = json.dumps(record)
        custom = s.save_board(contents, official)
        imported = s.save_board(contents)
        self.assertEqual(len({custom, imported, official}), 3)
        self.assertEqual(len(set(s.scenarios.values())), len(s.boards))
        self.assertNotEqual(s.boards[official], s.boards[custom])
        self.start(custom)
        self.reopen()
        board = json.loads(self.s.battlefield())
        self.assertEqual(board["scenario"]["cells"], record["cells"])
        self.assertEqual(board["scenario"]["palette"], "space")
        self.s.save_board(contents, custom, board["revision"])
        with self.assertRaises(SaveConflict):
            self.s.save_board(contents, custom, board["revision"])
        with self.assertRaises(ValueError):
            self.s.delete_board(official, 0)

    def test_disarm_and_damage_are_separately_undoable_and_noop_edits_preserve_history(self):
        self.start()
        s = self.s
        s.deploy(1)
        s.deploy(2)
        s.condition(1, "Disarm")
        s.condition(2, "Fracture")
        s.upgrade(2, "shields")
        before = s.match.to_json()
        s.disarm(1)
        prepared = s.match.to_json()
        rev = s.revision
        s.cursor(1, 1)
        self.assertEqual(s.revision, rev)
        faces = "[4, 5, 9, 1]"
        hits = s.attack_hits(faces, 0)
        preview = json.loads(s.damage_preview(2, hits, 0))
        s.attack(1, 2, faces, 0, 0, "Beam Rifle")
        self.assertEqual(s.unit(1).round, s.unit(1).card.timeline + 4)
        self.assertEqual(preview["hp_loss"], 5)
        self.assertEqual(preview["remaining"], s.unit(2).hp)
        self.assertEqual(s.unit(2).shield_spent, 1)
        self.reopen()
        self.s.undo()
        self.assertEqual(self.s.match.to_json(), prepared)
        self.s.undo()
        self.assertEqual(self.s.match.to_json(), before)

    def test_missed_weapon_attack_pays_selected_cost_after_preview_only(self):
        self.start()
        s = self.s
        s.deploy(1)
        s.deploy(2)
        s.schedule(1, 1, 10, 1)
        before = s.match.to_json()
        for faces in ("[3,2,1]", "[1,1,2]"):
            s.damage_preview(2, s.attack_hits(faces, 0), 0)
            self.assertEqual(s.match.to_json(), before)
        s.attack(1, 2, faces, 0, 0, "Twin-Barreled Grenade Launcher")
        self.reopen()
        self.assertEqual((self.s.unit(1).phase, self.s.unit(1).round), (2, 2))
        self.assertEqual(self.s.unit(2).hp, self.s.unit(2).card.hp)
        self.s.undo()
        self.assertEqual(self.s.match.to_json(), before)

    def test_fueled_and_basic_model_persist_and_undo_with_their_actions(self):
        s = self.s
        s.start("Blue", "Red", 2, "", json.dumps([["DX01-U03"], ["DX01-U04"]]))
        s.deploy(1)
        self.assertEqual(s.unit(1).energy, 1)
        fields = dict(hp=11, energy=1, deployed=True, statuses=[], note="Objective",
                      upgrades=dict(strength=0, speed=0), shield_slots=["empty"] * 5)
        s.service(1, json.dumps(fields))
        self.assertEqual(s.unit(1).energy, 1)
        s.unit_defeat(1)
        before = s.match.to_json()
        s.service(1, json.dumps(fields))
        self.reopen()
        s = self.s
        self.assertEqual((s.unit(1).deployed, s.unit(1).energy), (True, 2))
        s.undo()
        self.assertEqual(s.match.to_json(), before)
        s.deploy(2)
        s.schedule(2, 1, 10, 1)
        before = s.match.to_json()
        s.unit_defeat(2)
        self.reopen()
        gm = self.s.unit(2)
        self.assertEqual((gm.phase, gm.round, self.s.match.total(0)), (2, 1, 6))
        self.s.undo()
        self.assertEqual(self.s.match.to_json(), before)

    def test_service_timeline_and_unit_state_save_and_undo_together(self):
        self.start()
        before = self.s.match.to_json()
        fields = dict(hp=4, energy=2, deployed=True, statuses=["Slow"], note="Objective",
                      upgrades=dict(strength=1, speed=0), shield_slots=["empty"] * 5)
        with self.assertRaises(ValueError):
            self.s.service(1, json.dumps(dict(fields, timeline=[2, 7, 2])))
        self.assertEqual(self.s.match.to_json(), before)
        self.s.service(1, json.dumps(dict(fields, timeline=[2, 7, 1])))
        self.reopen()
        unit = self.s.unit(1)
        self.assertEqual((unit.phase, unit.round, unit.hp, unit.energy), (2, 7, 4, 2))
        self.s.undo()
        self.assertEqual(self.s.match.to_json(), before)

    def test_service_remote_launch_and_legacy_shields_are_one_edit(self):
        self.start()
        s = self.s
        # Older saves can contain Shields in excess of the five displayed slots.
        s.service(2, json.dumps(dict(hp=13, energy=0, deployed=False, statuses=[], note="",
                                     upgrades=dict(strength=0, speed=0, shield_active=7, shield_spent=0))))
        before = s.match.to_json()
        fields = dict(hp=0, energy=3, deployed=True, note="", statuses=[],
                      upgrades=dict(strength=1, speed=0), shield_slots=["active"] * 5,
                      keep_extra_shields=False, launch_systems=["EX02-U03A"])
        with self.assertRaises(ValueError):
            s.service(2, json.dumps(fields))
        self.assertEqual(s.match.to_json(), before)
        s.service(2, json.dumps(dict(fields, hp=10)))
        self.reopen()
        self.assertEqual(self.s.unit(2).remote_weapon_hp, {"EX02-U03A": 1})
        self.assertEqual(self.s.unit(2).shield_active, 5)
        self.s.undo()
        self.assertEqual(self.s.match.to_json(), before)
        self.assertEqual(self.s.unit(2).shield_active, 7)

    def test_remote_defeat_award_and_finished_match_guard(self):
        self.start()
        s = self.s
        s.deploy(2)
        s.deploy_system(2, "EX02-U03A")
        before = s.match.to_json()
        s.unit_defeat(2, '["EX02-U03A"]')
        self.assertEqual(s.match.total(0), s.unit(2).card.vp + 2)
        s.undo()
        self.assertEqual(s.match.to_json(), before)
        s.defeat_system(2, "EX02-U03A")
        self.assertTrue(s.unit(2).deployed)
        self.assertEqual(s.match.total(0), 2)
        s.score(1, 1, 2, "Scenario goal")
        s.finish(1)
        self.reopen()
        self.assertEqual(self.s.match.winner, 1)
        with self.assertRaises(ValueError):
            self.s.schedule(2, 1, 6, 1)
        self.s.undo()
        self.assertIsNone(self.s.match.winner)
