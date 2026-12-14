"""Optional after-damage responses and Torohachi's alternate rescue."""
import unittest

from companion.attacks import load_attacks
from companion.catalog import load_catalog, load_unit_forms
from companion.match import GARRISON_RESCUE, GARRISON_DEFEAT, Match, ZEONG_HEAD


class AssistedResponseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()
        cls.weapons = load_attacks(cls.catalog)

    def battle(self, card, foes=("ST01-U04", "ST01-U06"), *, tracked=True):
        m = Match.new(["Blue", "Red"], "", 2, [[card], list(foes)], self.catalog)
        for u in m.units:
            m.deploy_unit(u.id)
            u.energy = 2
        if tracked:
            m.toggle_activation(1)
        return m

    def roll(self, m, ids, faces=(4,), index=0):
        weapon = self.weapons[m.unit(1).card.number][index]
        m.declare_attack(1, ids, weapon, len(faces), 0)
        m.save_attack_roll(list(faces), 0)
        return weapon, 0, [0]*len(ids), [0]*len(ids)

    def deck(self, m):
        d = m.decks[0]
        for i in (4, 5, 6, 7, 8, 9, 13, 14, 15):
            d.apply(m, 0, "add", f"ST01-T{i:02d}")
        d.apply(m, 0, "lock")
        d.apply(m, 0, "draw")
        return d

    def test_crowd_control_counts_damage_after_shields_and_does_not_expose_card(self):
        m = self.battle("PA01-U03")
        d = self.deck(m)
        m.unit(2).shield_active = 1
        args = self.roll(m, [2, 3], index=1)
        self.assertFalse(m.damage_response(m.preview_targets(*args)).label)
        before = m.to_json()
        with self.assertRaises(ValueError):
            m.resolve_targets(*args, respond=True)
        self.assertEqual(before, m.to_json())
        args[3][0] = 1
        option = m.damage_response(m.preview_targets(*args))
        self.assertTrue(option.label)
        top = d.pile[0]
        self.assertNotIn(top, option.hint + option.label)
        self.assertEqual(before, m.to_json())
        m.resolve_targets(*args, respond=True)
        self.assertEqual((d.hand[-1], len(d.hand), len(d.pile), d.drawn_phase), (top, 4, 5, 1))
        with self.assertRaises(ValueError):
            m.resolve_targets(*args, respond=True)
        self.assertEqual(len(d.hand), 4)

    def test_crowd_control_counts_garrison_and_draws_once_for_three_victims(self):
        m = self.battle("PA01-U03")
        d = self.deck(m)
        args = self.roll(m, [2, 3, 0], index=1)
        args[3][1] = -1
        self.assertTrue(m.damage_response(m.preview_targets(*args)).label)
        args[3][1] = 0
        m.resolve_targets(*args, respond=True)
        self.assertEqual((len(d.hand), m.total(0)), (4, 2))

    def test_physical_empty_and_scheduled_decks_have_hints_only(self):
        m = self.battle("PA01-U03")
        args = self.roll(m, [2, 3], index=1)
        rows = m.preview_targets(*args)
        self.assertIn("physical", m.damage_response(rows).hint)
        d = self.deck(m)
        m.set_cursor(2, 1)
        self.assertFalse(m.damage_response(rows).label)
        self.assertIn("scheduled", m.damage_response(rows).hint)
        d.pile.clear()
        self.assertIn("empty", m.damage_response(rows).hint)
        self.assertFalse(m.damage_response(rows).label)
        m.resolve_targets(*args)
        self.assertEqual(len(d.hand), 3)

    def test_stunning_shot_miss_costs_once_and_preserves_stack_through_rollover(self):
        m = self.battle("PA01-U02")
        for uid in (2, 3):
            m.move_token(uid, 1, 10)
        args = self.roll(m, [3, 0, 2], faces=(1,))
        m.resolve_targets(*args, respond=True)
        self.assertEqual(m.unit(1).energy, 1)
        self.assertEqual([u.id for u in m.tokens(1, 2, 1)], [2, 3])
        self.roll(m, [2], faces=(1,), index=1)
        m.resolve_attack(1, 2, 0, respond=True)
        self.assertEqual((m.unit(1).energy, m.unit(2).round), (0, 2))
        self.roll(m, [3])
        self.assertFalse(m.damage_response().label)
        with self.assertRaises(ValueError):
            m.resolve_attack(1, 3, 1, respond=True)

    def test_stunning_shot_after_defeat_skips_disabled_carrier(self):
        m = self.battle("PA01-U02", ("DX01-U06", "ST01-U04"))
        m.unit(2).hp = m.unit(3).hp = 1
        m.move_token(3, 1, 8)
        args = self.roll(m, [2, 3])
        self.assertEqual(m.damage_response(m.preview_targets(*args)).tokens, (3,))
        m.resolve_targets(*args, respond=True)
        self.assertTrue(m.unit(2).disabled)
        self.assertFalse(m.unit(3).deployed)
        self.assertEqual((m.unit(3).phase, m.unit(3).round), (2, 1))

    def test_stunning_shot_after_escape_and_against_a_garrison(self):
        m = self.battle("PA01-U02", ("DX01-U09",))
        m.unit(2).hp = 1
        m.move_token(2, 1, 5)
        self.roll(m, [2])
        m.resolve_attack(1, 2, 1, escape_form=load_unit_forms(self.catalog)[ZEONG_HEAD], respond=True)
        self.assertTrue(m.unit(2).is_zeong_head)
        self.assertEqual(m.unit(2).round, 6)
        self.roll(m, [0])
        self.assertFalse(m.damage_response().label)
        m.resolve_attack(1, 0, 1)
        self.assertEqual(m.unit(1).energy, 1)

    def test_manual_wrong_printing_and_unicorn_cannot_trigger(self):
        for card, tracked, enemy in (("PA01-U02", False, "ST01-U01"), ("DX01-U02", False, "ST01-U01"),
                                     ("DX01-U02", True, "EX01-U01"),
                                     ("PA01-U02", True, "EX01-U01")):
            m = self.battle(card, (enemy,), tracked=tracked)
            self.roll(m, [2])
            before = m.to_json()
            with self.assertRaises(ValueError):
                m.resolve_attack(1, 2, 1, respond=True)
            self.assertEqual(m.to_json(), before)
        m = self.battle("PA01-U03", ("EX01-U01", "ST01-U04"))
        self.deck(m)
        args = self.roll(m, [2, 3], index=1)
        self.assertFalse(m.damage_response(m.preview_targets(*args)).hint)

    def test_cowardly_shot_uses_critical_energy_only_after_final_roll(self):
        m = self.battle("DX01-U02")
        m.unit(1).energy = 0
        m.unit(2).shield_active = 1
        self.roll(m, [2], (10,), index=1)
        self.assertEqual(m.damage_response().slow_target, 2)
        m.save_attack_roll([1], 0)
        self.assertFalse(m.damage_response().label)
        m.save_attack_roll([9], 0)
        decline = Match.from_json(m.to_json())
        decline.resolve_attack(1, 2, 1)
        self.assertEqual(decline.unit(1).energy, 1)
        self.assertFalse(decline.unit(2).statuses)
        m.resolve_attack(1, 2, 1, respond=True)
        self.assertEqual(m.unit(1).energy, 0)
        self.assertEqual(m.unit(2).statuses, ["Slow"])
        self.assertEqual(m.unit(2).hp, m.unit(2).card.hp)

    def test_cowardly_shot_stacks_with_cannon_disarm_but_never_with_slow(self):
        m = self.battle("DX01-U02")
        self.roll(m, [2], (9,))
        m.resolve_attack(1, 2, 1, respond=True)
        self.assertEqual(m.unit(2).statuses, ["Disarm", "Slow"])
        self.roll(m, [2], (1,))
        self.assertFalse(m.damage_response().label)
        before = m.to_json()
        with self.assertRaises(ValueError):
            m.resolve_attack(1, 2, 0, respond=True)
        self.assertEqual(before, m.to_json())
        m.resolve_attack(1, 2, 0)
        self.roll(m, [3], (1,))
        m.resolve_attack(1, 3, 0, respond=True)
        self.assertEqual(m.unit(3).statuses, ["Slow"])

    def test_cowardly_shot_disarmed_rifle_cannot_fund_itself(self):
        m = self.battle("DX01-U02")
        m.unit(1).statuses = ["Disarm"]
        m.unit(1).energy = 0
        self.roll(m, [2], (9,), index=1)
        self.assertFalse(m.damage_response().label)
        m.save_attack_roll([10], 0, resolve_disarm=True)
        self.assertFalse(m.damage_response().label)
        self.assertIn("Push 2", m.attack_notice())
        m.resolve_attack(1, 2, 1)
        self.assertEqual(m.unit(1).energy, 0)

    def test_cowardly_shot_only_spends_on_surviving_units(self):
        for enemy in ("DX01-U06", "DX01-U05", "DX01-U09"):
            m = self.battle("DX01-U02", (enemy,))
            self.roll(m, [0])
            self.assertFalse(m.damage_response().label)
            m.resolve_attack(1, 0, 0)
            m.unit(2).hp = 1
            self.roll(m, [2])
            eligible = enemy == "DX01-U09"
            self.assertEqual(bool(m.damage_response(lethal=True).label), eligible)
            if eligible:
                escape = Match.from_json(m.to_json())
                escape.resolve_attack(1, 2, 1, escape_form=load_unit_forms(self.catalog)[ZEONG_HEAD], respond=True)
                self.assertTrue(escape.unit(2).is_zeong_head)
                self.assertEqual(escape.unit(2).statuses, ["Slow"])
                self.assertEqual(escape.unit(1).energy, 1)
            m.resolve_attack(1, 2, 1, respond=eligible)
            self.assertFalse(m.unit(2).statuses)
            self.assertEqual(m.unit(1).energy, 2)

    def test_push_through_once_per_activation_no_timeline_cost(self):
        m = self.battle("DX01-U07", tracked=False)
        self.assertIsNone(m.activation_command(1))
        m.toggle_activation(1)
        before = m.unit(1).round
        m.use_command(1, "Push Through")
        m = Match.from_json(m.to_json())
        with self.assertRaises(ValueError):
            m.use_command(1, "Push Through")
        self.assertEqual((m.unit(1).round, m.unit(1).energy), (before, 1))
        m.toggle_activation(2)
        m.toggle_activation(1)
        m.use_command(1, "Push Through")
        self.assertEqual(m.unit(1).energy, 0)

    def test_federation_icon_needs_another_movable_deployed_federation_ally(self):
        m = Match.new(["Blue", "Red"], "", 2,
                      [["DX01-U01", "DX01-U06", "DX01-U08", "PA01-U02"], ["DX01-U02"]], self.catalog)
        for uid in (1, 2, 3, 5):
            m.deploy_unit(uid)
        m.toggle_activation(1)
        self.assertIsNone(m.activation_command(1))
        with self.assertRaises(ValueError):
            m.use_command(1, "Federation Icon")
        m.deploy_unit(4)
        self.assertIn("Federation Icon", m.activation_label)
        m.use_command(1, "Federation Icon")
        self.assertIn("Federation Icon used", m.activation_label)
        self.assertEqual(m.unit(1).energy, 0)
        with self.assertRaises(ValueError):
            m.use_command(1, "Federation Icon")

    def test_maneuver_is_once_per_activation_and_standard_rescue_remains_available(self):
        m = self.battle("EX01-U02")
        u = m.unit(1)
        original = (u.phase, u.round, u.stack)
        m.record_garrison(1, 1, GARRISON_RESCUE, maneuver=True, reward=True)
        self.assertEqual((u.phase, u.round, u.stack), original)
        self.assertEqual((u.energy, u.shield_active, m.total(0), m.rescue_count(0)), (1, 1, 2, 1))
        m = Match.from_json(m.to_json())
        self.assertFalse(m.can_rescue_maneuver(1))
        with self.assertRaises(ValueError):
            m.record_garrison(1, 1, GARRISON_RESCUE, maneuver=True)
        m.record_garrison(1, 1, GARRISON_RESCUE, reward=True)
        self.assertEqual((m.unit(1).round, m.total(0), m.rescue_count(0)), (original[1]+2, 4, 2))
        m.toggle_activation(2)
        m.toggle_activation(1)
        m.record_garrison(1, 1, GARRISON_RESCUE, maneuver=True)
        self.assertEqual((m.unit(1).energy, m.unit(1).shield_active), (0, 2))

    def test_invalid_maneuver_never_charges(self):
        for m in (self.battle("EX01-U02", tracked=False), self.battle("ST01-U01"), self.battle("EX01-U02")):
            for reason, phase in ((GARRISON_DEFEAT, 1), (GARRISON_RESCUE, 99)):
                before = m.to_json()
                with self.assertRaises(ValueError):
                    m.record_garrison(1, phase, reason, maneuver=True)
                self.assertEqual(m.to_json(), before)
            m.unit(1).energy = 0
            with self.assertRaises(ValueError):
                m.record_garrison(1, 1, GARRISON_RESCUE, maneuver=True)
