import unittest

from companion.abilities import DirectDamage, RepairPlan
from companion.activation import CHARGE, CHECKMATE, POWER, TYPE_E, LONG_RANGE, SATURATED
from companion.attacks import load_attacks
from companion.catalog import load_catalog, load_unit_forms
from companion.match import Match, GARRISON_RESCUE, ZEONG_HEAD


class ActivationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()
        cls.weapons = load_attacks(cls.catalog)

    def battle(self, number, friend="PA01-U02"):
        match = Match.new(["Blue", "Red"], "", 3, [[number, friend], ["DX01-U09", "DX01-U07"]], self.catalog)
        for u in match.units:
            match.deploy_unit(u.id)
            u.energy = 2
        return match

    def test_manual_match_is_unchanged_until_explicit_activation(self):
        m = self.battle("ST01-U02")
        m.unit(1).shield_spent = 2
        m.set_cursor(1, 3)
        m.move_token(1, 2, 4)
        m.energize_unit(1)
        self.assertNotIn('"activation"', m.to_json())
        with self.assertRaises(ValueError):
            m.use_command(1, POWER)
        self.assertEqual(m.unit(1).shield_spent, 2)
        self.assertEqual(Match.from_json(m.to_json()).to_json(), m.to_json())

    def test_handoff_refreshes_only_the_new_unit_without_granting_shields(self):
        m = self.battle("ST01-U02")
        u = m.unit(1)
        u.shield_slots = ["empty", "spent", "active", "empty", "spent"]
        u.shield_spent, u.shield_active = 2, 1
        m.unit(2).shield_spent = 1
        m.toggle_activation(1)
        self.assertEqual(u.shields, ("empty", "active", "active", "empty", "active"))
        self.assertEqual((u.shield_active, u.shield_spent, m.unit(2).shield_spent), (3, 0, 1))
        m.use_command(1, POWER)
        m.adjust_shields(u, -1)
        m.toggle_activation(2)
        self.assertEqual((u.shield_spent, m.unit(2).shield_active), (1, 1))
        self.assertEqual(m.activation.used, [])
        m.toggle_activation(4)
        self.assertEqual(m.unit(4).shield_active, 0)
        m.toggle_activation(4)
        self.assertIsNone(m.activation)

    def test_power_survives_an_attack_and_reopen_without_another_payment(self):
        m = self.battle("ST01-U02")
        m.toggle_activation(1)
        m.use_command(1, POWER)
        with self.assertRaises(ValueError):
            m.use_command(1, POWER)
        self.assertEqual(m.unit(1).energy, 1)
        for weapon in self.weapons["ST01-U02"]:
            m.declare_attack(1, 3, weapon, weapon.strength, 0)
            self.assertEqual(m.pending_attack["count"], weapon.strength + 3)
            before = m.to_json()
            with self.assertRaises(ValueError):
                m.toggle_activation(2)
            self.assertEqual(m.to_json(), before)
            m.save_attack_roll([1]*m.pending_attack["count"], 0)
            m.resolve_attack(1, 3, 0)
            m = Match.from_json(m.to_json())
        self.assertEqual(m.unit(1).energy, 1)
        m.toggle_activation(2)
        self.assertEqual(m.attack_modifiers(m.unit(1), weapon, []).strength, 0)

    def test_commands_check_actor_energy_and_weapon(self):
        m = self.battle("ST01-U01")
        m.toggle_activation(1)
        m.unit(1).energy = 0
        for actor, name in ((1, POWER), (2, CHARGE), (1, CHARGE)):
            with self.assertRaises(ValueError):
                m.use_command(actor, name)
        self.assertEqual(m.activation.used, [])
        m.record_garrison(2, 1, GARRISON_RESCUE)
        m.unit(1).energy = 1
        m.use_command(1, CHARGE)
        self.assertEqual([m.attack_modifiers(m.unit(1), w, []).strength
                          for w in self.weapons["ST01-U01"]], [0, 1])
        m = self.battle("ST01-U06")
        m.toggle_activation(1)
        m.use_command(1, TYPE_E)
        self.assertEqual(m.unit(1).energy, 2)
        self.assertEqual(m.attack_modifiers(m.unit(1), self.weapons["ST01-U06"][0], []).strength, 1)

    def test_checkmate_applies_even_on_miss_and_preserves_fracture_on_critical(self):
        m = self.battle("ST01-U04")
        m.toggle_activation(1)
        m.use_command(1, CHECKMATE)
        m.unit(3).speed = 2
        for face in (1, 9):
            m.declare_attack(1, 3, self.weapons["ST01-U04"][0], 1, -1)
            self.assertEqual(m.pending_attack["accuracy"], 1)
            m.save_attack_roll([face], 1)
            self.assertIn("speed", m.destroy_choices())
            m.resolve_attack(1, 3, int(face == 9), destroy="speed")
        self.assertEqual(m.unit(3).speed, 0)
        self.assertEqual(m.unit(3).statuses, ["Fracture"])

    def test_dx_commands_pay_once_and_keep_their_effect_until_handoff(self):
        for card, index, command, ids in (("DX01-U03", 1, LONG_RANGE, [3]),
                                           ("DX01-U11", 0, SATURATED, [3, 4])):
            m = self.battle(card)
            m.toggle_activation(1)
            m.unit(1).energy = 1
            gun = self.weapons[card][index]
            for _ in range(2):
                m.declare_attack(1, ids, gun, 1, 0, spend=command == LONG_RANGE)
                self.assertEqual(m.unit(1).energy, 0)
                self.assertEqual(m.activation.used, [command])
                m.save_attack_roll([1], 0)
                if len(ids) == 1:
                    m.resolve_attack(1, 3, 0)
                    self.assertIn("Range 7", m.attack_modifiers(m.unit(1), gun, []).summary)
                else:
                    m.resolve_targets(gun, 0, [0, 0], [0, 0])

    def test_repair_is_once_per_activation_and_responses_are_independent(self):
        m = self.battle("DX01-U06", "ST01-U04")
        m.toggle_activation(1)
        m.unit(2).hp -= 5
        RepairPlan(m, 1).apply("2")
        with self.assertRaisesRegex(ValueError, "already used"):
            RepairPlan(m, 1).apply("2")
        self.assertEqual(m.unit(1).energy, 1)
        for _ in range(2):
            DirectDamage(m, 2, "Char Kick", {}).apply(2, ["3"])
        self.assertEqual(m.activation.used, ["Battlefield Assistance"])
        m.toggle_activation(1)
        RepairPlan(m, 1).apply("2")

    def test_defeat_reserve_and_finish_clear_only_the_right_activation(self):
        m = self.battle("ST01-U02")
        m.toggle_activation(3)
        m.defeat_unit(3, 1, escape_form=load_unit_forms(self.catalog)[ZEONG_HEAD])
        self.assertEqual(m.active_id, 3)
        m.defeat_unit(4, 1)
        with self.assertRaises(ValueError):
            m.toggle_activation(4)
        self.assertEqual(m.active_id, 3)
        m.defeat_unit(3, 1)
        self.assertIsNone(m.activation)
        m.toggle_activation(1)
        m.finish()
        self.assertIsNone(m.activation)

    def test_actor_default_and_rewards_are_limited_to_the_rescuing_printing(self):
        m = self.battle("ST01-U01", "PA01-U01")
        self.assertEqual(m.preferred_actor(0, 2), 2)
        with self.assertRaises(ValueError):
            m.record_garrison(1, 1, GARRISON_RESCUE, reward=True)
        m.toggle_activation(1)
        self.assertEqual(m.preferred_actor(0, 2), 1)
        self.assertEqual(m.preferred_actor(1, 4), 4)
        self.assertFalse(m.rescue_reward(2))
        u = m.unit(1)
        start = u.round
        m.record_garrison(1, 1, GARRISON_RESCUE)
        self.assertEqual(u.energy, 2)
        m.record_garrison(1, 1, GARRISON_RESCUE, reward=True)
        self.assertEqual((u.round, u.energy, m.total(0), m.rescue_count(0)), (start + 4, 3, 4, 2))

    def test_supply_never_refreshes_or_wraps_shields(self):
        m = self.battle("EX01-U02")
        m.toggle_activation(1)
        u = m.unit(1)
        u.shield_slots = ["empty", "spent", "active", "empty", "empty"]
        u.shield_spent = u.shield_active = 1
        m.record_garrison(1, 1, GARRISON_RESCUE, reward=True)
        self.assertEqual(u.shields, ("active", "spent", "active", "empty", "empty"))
        self.assertEqual((u.shield_spent, u.shield_active), (1, 2))
        u.shield_active = 7
        self.assertFalse(m.rescue_reward(1))
        before = m.to_json()
        with self.assertRaises(ValueError):
            m.record_garrison(1, 1, GARRISON_RESCUE, reward=True)
        self.assertEqual(before, m.to_json())

    def test_status_preview_and_declaration_are_atomic(self):
        for card, status, bonus in (("ST01-U05", "Slow", 2), ("EX02-U03", "Fracture", 0)):
            m = self.battle(card)
            actor, target = m.unit(1), m.unit(3)
            weapon = self.weapons[card][1]
            target.statuses = ["Disarm"]
            with self.assertRaises(ValueError):
                m.declare_attack(1, 3, weapon, 7, 0, use_status=True)
            m.toggle_activation(1)
            before = m.to_json()
            preview = m.attack_modifiers(actor, weapon, [target], use_status=True)
            self.assertEqual((preview.strength, preview.energy), (bonus, 1))
            for uid, count in ((0, 7), (2, 7), (3, 61)):
                with self.assertRaises(ValueError):
                    m.declare_attack(1, uid, weapon, count, 0, use_status=True)
            self.assertEqual(before, m.to_json())
            m.declare_attack(1, 3, weapon, 7, 0, use_status=True)
            self.assertEqual(m.pending_attack["count"], 7 + bonus)
            self.assertIn(status, target.statuses)
            self.assertEqual(actor.energy, 1)
            m.save_attack_roll([4] * (7 + bonus), 0)
            hp = target.hp
            m.resolve_attack(1, 3, 3)
            self.assertEqual(hp - target.hp, 6 if status == "Fracture" else 3)
            with self.assertRaises(ValueError):
                m.declare_attack(1, 4, weapon, 7, 0, use_status=True)

    def test_status_command_can_target_a_different_enemy(self):
        m = self.battle("ST01-U05")
        m.toggle_activation(1)
        m.use_command(1, "No Escape", 4)
        self.assertEqual(m.unit(4).statuses, ["Slow"])
        m.declare_attack(1, 3, self.weapons["ST01-U05"][1], 7, 0)
        self.assertEqual(m.pending_attack["count"], 7)

    def test_annihilate_remembers_tail_blade_miss_and_spends_once(self):
        m = self.battle("ST01-U03")
        claws, tail = self.weapons["ST01-U03"]
        m.toggle_activation(1)
        with self.assertRaises(ValueError):
            m.declare_attack(1, 3, claws, 3, 0, extra=True)
        m.declare_attack(1, 3, tail, 1, 0)
        m.save_attack_roll([1], 0)
        m.resolve_attack(1, 3, 0)
        # The Command checks the whole activation, not just the last weapon.
        m.declare_attack(1, 4, claws, 1, 0)
        m.save_attack_roll([1], 0)
        m.resolve_attack(1, 4, 0)
        m = Match.from_json(m.to_json())
        u = m.unit(1)
        before = u.phase, u.round, u.stack
        u.energy = 0
        with self.assertRaises(ValueError):
            m.declare_attack(1, 4, claws, 3, 0, extra=True)
        u.energy = 2
        m.declare_attack(1, 4, claws, 3, 0, extra=True)
        self.assertEqual((u.phase, u.round, u.stack), before)
        self.assertEqual(u.energy, 1)
        m.save_attack_roll([1]*3, 0)
        m.resolve_attack(1, 4, 0)
        with self.assertRaises(ValueError):
            m.declare_attack(1, 3, claws, 3, 0, extra=True)
        m.toggle_activation(2)
        m.toggle_activation(1)
        self.assertFalse(m.extra_attack(1, claws.name))

    def test_critical_repeats_ignore_shields_but_respect_disarm_and_cannot_chain(self):
        for card in ("ST01-U06", "EX02-U01"):
            m = self.battle(card)
            w, other = self.weapons[card]
            m.toggle_activation(1)
            m.unit(3).shield_active = 2
            m.unit(1).statuses = ["Disarm"]
            m.declare_attack(1, 3, w, 1, 0)
            m.save_attack_roll([9], 0, resolve_disarm=True)
            m.resolve_attack(1, 3, 0)
            self.assertFalse(m.repeat_weapon(1))
            m.declare_attack(1, 3, w, 2, 0)
            m.save_attack_roll([9, 10], 0)
            m.resolve_attack(1, 3, 2)
            self.assertEqual(m.unit(3).hp, m.unit(3).card.hp)
            self.assertEqual(m.repeat_weapon(1), w.name)
            self.assertFalse(m.extra_attack(1, other.name))
            self.assertFalse(m.extra_attack(2, w.name))
            position = m.unit(1).round
            m.declare_attack(1, 3, w, 1, 0, extra=True)
            m = Match.from_json(m.to_json())
            m.save_attack_roll([10], 0)
            self.assertFalse(m.attack_effect().repeat)
            self.assertNotIn("Repeat", m.attack_notice())
            m.resolve_attack(1, 3, 1)
            self.assertEqual(m.unit(1).round, position)
            self.assertFalse(m.repeat_weapon(1))
            self.assertEqual(m.unit(1).energy, 2)
