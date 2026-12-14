"""DX01 optional Responses, defender swaps and persistent Space Mine supply."""
import unittest

from companion.abilities import DirectDamage
from companion.attacks import load_attacks
from companion.catalog import load_catalog
from companion.match import Match, MINE_CLUSTER, THRUSTERS


class DX01Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()
        cls.weapons = load_attacks(cls.catalog)

    def battle(self, blue, red, tracked=True):
        m = Match.new(["A", "B"], "", 2, [blue, red], self.catalog)
        for u in m.units:
            m.deploy_unit(u.id)
            u.energy = 1
        if tracked:
            m.toggle_activation(1)
        return m

    def resolve(self, m, ids):
        gun = self.weapons[m.unit(1).card.number][0]
        m.declare_attack(1, ids, gun, 1, 0)
        m.save_attack_roll([1], 0)
        if len(ids) > 1:
            m.resolve_targets(gun, 0, [0]*len(ids), [0]*len(ids))
        else:
            m.resolve_attack(1, ids[0], 0)

    def test_copies_after_single_area_attack_and_declining_attacker_priority(self):
        m = self.battle(["DX01-U03", "DX01-U11", "DX01-U11"], ["DX01-U08", "DX01-U08", "DX01-U05"])
        self.resolve(m, [4, 5])
        self.assertEqual([u.id for u in m.response_units()], [2, 3, 4, 5])
        support = DirectDamage(m, 2, "Artillery Support", {})
        self.assertEqual(list(support.targets), ["4", "5"])
        with self.assertRaises(ValueError):
            support.apply(2, ["6"])
        support.apply(2, ["4", "5"])
        self.assertEqual(m.unit(5).hp, m.unit(5).card.hp - 1)
        with self.assertRaises(ValueError):
            support.apply(2, ["4"])
        m = Match.from_json(m.to_json())
        self.assertEqual([u.id for u in m.response_units()], [3, 4, 5])
        dom = DirectDamage(m, 4, "Tri-Star Assault", {})
        self.assertEqual(list(dom.targets), ["1"])
        dom.apply(4, ["1"])
        self.assertEqual((m.unit(4).energy, m.active_id), (0, 1))
        self.assertEqual(m.unit(1).hp, m.unit(1).card.hp - 3)
        self.assertEqual([u.id for u in m.response_units()], [5])
        with self.assertRaises(ValueError):
            DirectDamage(m, 3, "Artillery Support", {}).apply(3, ["5"])
        m.dash_unit(1)
        self.assertFalse(m.responses)

    def test_self_target_unicorn_energy_and_next_attack(self):
        m = self.battle(["DX01-U11"], ["DX01-U08", "ST01-U04"])
        self.resolve(m, [2])
        self.assertFalse(m.responses)
        self.resolve(m, [3])
        self.assertEqual(m.response_targets(2), ["1"])
        self.resolve(m, [2])
        self.assertFalse(m.responses)
        m.unit(2).energy = 0
        self.resolve(m, [3])
        self.assertFalse(m.responses)
        m = self.battle(["EX01-U01"], ["DX01-U08", "DX01-U04", "ST01-U04"])
        self.assertFalse(m.challenge_choices(1, [4]))
        self.resolve(m, [4])
        self.assertFalse(m.responses)
        m = self.battle(["DX01-U01", "DX01-U11"], ["EX01-U01"])
        self.resolve(m, [3])
        self.assertFalse(m.responses)

    def test_defeat_removes_target_but_preserves_trigger_and_judgement(self):
        m = self.battle(["DX01-U03", "DX01-U11"], ["DX01-U05", "DX01-U08", "DX01-U09"])
        m.unit(3).hp = 1
        self.resolve(m, [3])
        DirectDamage(m, 2, "Artillery Support", {}).apply(2, ["3"])
        self.assertFalse(m.unit(3).deployed)
        retaliation = DirectDamage(m, 4, "Tri-Star Assault", {})
        with self.assertRaises(ValueError):
            retaliation.apply(4, ["1"])
        self.assertEqual(retaliation.apply(4, ["1"], 1)[0].damage, 4)

    def test_consumed_garrison_is_not_targeted_twice(self):
        m = self.battle(["DX01-U01","DX01-U11","DX01-U11"], ["DX01-U08"])
        self.resolve(m, [0])
        self.assertEqual(m.response_targets(2), ["0"])
        DirectDamage(m, 2, "Artillery Support", {}).apply(2, ["0"])
        self.assertFalse(m.response_targets(3))
        self.assertEqual(m.total(0), 2)
        self.assertEqual(m.response_targets(4), ["1"])

    def test_challenge_recomputes_strength_and_guard_before_disarm(self):
        m = self.battle(["DX01-U01"], ["DX01-U09", "DX01-U04", "DX01-U04"])
        gun = self.weapons["DX01-U01"][1]
        actor, original, gm, other = m.units
        actor.statuses = ["Disarm"]
        gm.shield_spent = 1
        self.assertEqual(m.attack_modifiers(actor, gun, [original]).strength, 3)
        self.assertEqual(m.attack_modifiers(actor, gun, [original], challenges=[(2,3)]).strength, 0)
        m.declare_attack(1, 2, gun, gun.strength, 0, terrain=[-1], challenges=[(2,3)])
        self.assertEqual((m.pending_attack["target"], m.pending_attack["count"], m.pending_attack["accuracy"]),
                         (3, gun.strength, -1))
        self.assertEqual(actor.round, actor.card.timeline + gun.timeline)
        with self.assertRaises(ValueError):
            m.guard(3)
        m.save_attack_roll([4]*gun.strength, -1)
        with self.assertRaises(ValueError):
            m.guard(4)
        m.guard(3)
        self.assertEqual((gm.energy, gm.shield_spent, gm.shield_active), (0, 1, 1))
        gm.energy = 1
        m.save_attack_roll([5]*gun.strength, -1)
        with self.assertRaises(ValueError):
            m.guard(3)
        m.save_attack_roll([5]*gun.strength, -1, resolve_disarm=True)
        m.resolve_attack(1, 3, 1)
        self.assertEqual((gm.hp, gm.shield_spent), (gm.card.hp, 2))
        self.assertEqual(original.hp, original.card.hp)

    def test_challenge_rejects_defending_gm_carrier_and_duplicate_without_cost(self):
        m = self.battle(["DX01-U03"], ["DX01-U04","DX01-U04","DX01-U05","DX01-U06"])
        gun = self.weapons["DX01-U03"][0]
        before = m.to_json()
        for swaps in ([(4,2)], [(5,3)], [(0,3)], [(4,3),(2,3)]):
            with self.assertRaises(ValueError):
                m.declare_attack(1, [2,4,5,0], gun, 1, 0, challenges=swaps)
            self.assertEqual(m.to_json(), before)
        m.unit(3).shield_spent = 8
        m.declare_attack(1, [2,4], gun, 1, 0, challenges=[(4,3)])
        self.assertEqual(m.pending_attack["targets"], [2,3])
        m.save_attack_roll([1], 0)
        self.assertFalse(m.guard_choices())

    def test_manual_play_retains_free_target_selection(self):
        m = self.battle(["DX01-U10","DX01-U11"], ["DX01-U04","DX01-U08"], tracked=False)
        self.assertFalse(m.mine_choices(1))
        self.assertFalse(m.challenge_choices(1, [4]))
        self.resolve(m, [3])
        self.assertFalse(m.response_units())
        self.assertEqual(set(DirectDamage(m, 4, "Tri-Star Assault", {}).targets), {"1","2","0"})

    def test_independent_mine_removal_does_not_consume_thrusters(self):
        m = self.battle(["DX01-U10"], ["DX01-U04"])
        m.use_mines(1, MINE_CLUSTER, 2)
        m.toggle_activation(2)
        m.use_mines(1, "Mine removed", 1)
        self.assertEqual(m.unit(1).mine_supply, 5)
        self.assertFalse(m.activation.used)
        with self.assertRaises(ValueError):
            m.use_mines(1, THRUSTERS, 1)

    def test_six_mines_separate_commands_retrieval_and_defeat(self):
        m = self.battle(["DX01-U10"], ["DX01-U04"])
        unit = m.unit(1)
        unit.energy = 4
        for n in (2, 2, 1):
            m.use_mines(1, MINE_CLUSTER, n)
            with self.assertRaises(ValueError):
                m.use_mines(1, MINE_CLUSTER, 1)
            m.toggle_activation(2)
            m.toggle_activation(1)
        self.assertEqual(unit.mine_supply, 1)
        with self.assertRaises(ValueError):
            m.use_mines(1, MINE_CLUSTER, 2)
        m.use_mines(1, MINE_CLUSTER, 1)
        self.assertEqual((unit.energy, unit.round, unit.mine_supply), (0, unit.card.timeline, 0))
        m.use_mines(1, THRUSTERS, 0)
        self.assertEqual([name for name, _, _ in m.mine_choices(1)], ["Mine removed"])
        m.defeat_unit(1, 1)
        m = Match.from_json(m.to_json())
        m.deploy_unit(1)
        m.toggle_activation(1)
        self.assertEqual(m.unit(1).mines_deployed, 6)
        with self.assertRaises(ValueError):
            m.use_mines(1, THRUSTERS, 7)
        m.use_mines(1, THRUSTERS, 6)
        self.assertEqual(m.unit(1).mine_supply, 6)
        self.assertFalse(m.mine_choices(1))
