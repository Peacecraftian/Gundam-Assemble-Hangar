import unittest

from companion.abilities import DirectDamage, OTHER
from companion.attacks import load_attacks
from companion.catalog import load_catalog, load_remote_weapons, load_unit_forms
from companion.match import Match, ZEONG, ZEONG_HEAD


class AbilityDamageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()
        cls.weapons = load_remote_weapons(cls.catalog)
        cls.head = load_unit_forms(cls.catalog)[ZEONG_HEAD]

    def game(self, allies, enemies=("DX01-U06",)):
        match = Match.new(["Blue", "Red"], "", 2, [allies, enemies], self.catalog)
        for unit in match.units:
            match.deploy_unit(unit.id)
        return match

    def plan(self, match, name, uid=1):
        return DirectDamage(match, uid, name, self.weapons)

    def test_direct_damage_ignores_fracture_and_disarm_but_consumes_shields(self):
        m = self.game(["DX01-U08", ZEONG])
        actor, zeong, target = m.units
        actor.energy = 1
        actor.statuses = ["Disarm"]
        target.statuses = ["Fracture", "Slow"]
        target.shield_active = 1
        plan = self.plan(m, "Tri-Star Assault")
        before = m.to_json()
        with self.assertRaisesRegex(ValueError, "4 hexes"):
            plan.apply(1, ["3"])
        self.assertEqual(plan.preview(1, ["3"], 0)[0].damage, 2)
        self.assertEqual(plan.preview(1, ["3"], 1)[0].damage, 3)
        self.assertEqual(before, m.to_json())
        plan.apply(1, ["3"], 1)
        self.assertEqual((actor.energy, actor.round, actor.statuses), (0, actor.card.timeline, ["Disarm"]))
        self.assertEqual((target.hp, target.shield_spent), (target.card.hp - 3, 1))
        self.assertEqual(target.statuses, ["Fracture", "Slow"])

    def test_self_bonus_head_and_ally_trait_and_reserve(self):
        m = self.game([ZEONG, "ST01-U04", "DX01-U02"])
        for form in (ZEONG, ZEONG_HEAD):
            if form == ZEONG_HEAD:
                m.unit(1).energy = 1
                m.defeat_unit(1, 1, escape_form=self.head)
            direct = self.plan(m, OTHER.name)
            self.assertFalse(direct.needs_range(1))
            self.assertEqual(direct.preview(1, ["4"], amount=2)[0].damage, 3)
            kick = self.plan(m, "Char Kick", 2)
            self.assertTrue(kick.needs_range(2))
            self.assertEqual(kick.preview(2, ["4"], 1)[0].damage, 2)
            fire = self.plan(m, "Reactive Fire", 3)
            self.assertEqual(fire.preview(3, ["4"], 1)[0].damage, 2)
        m.unit(1).deployed = False
        self.assertEqual(self.plan(m, "Char Kick", 2).preview(2, ["4"], 1)[0].damage, 1)

    def test_call_to_arms_uses_dealer_trait_and_musai_energy(self):
        m = self.game(["DX01-U12", ZEONG, "DX01-U07", "DX01-U01"], ["EX02-U01"])
        m.deploy_remote_weapon(5, self.weapons["EX02-U01A"])
        m.unit(1).energy = 1
        plan = self.plan(m, "Call to Arms")
        self.assertEqual(list(plan.targets), ["5"])
        before = m.to_json()
        for dealer, keys in ((1, ["5"]), (5, ["5"]), (2, ["0"]), (2, ["5:EX02-U01A"]), (3, ["5"])):
            with self.assertRaises(ValueError):
                plan.apply(dealer, keys)
        self.assertEqual(m.to_json(), before)
        self.assertEqual(plan.preview(2, ["5"])[0].damage, 3)
        self.assertEqual(plan.preview(3, ["5"], 1)[0].damage, 3)
        self.assertEqual(plan.preview(4, ["5"], 1)[0].damage, 2)
        plan.apply(3, ["5"], 0)
        self.assertEqual(m.unit(5).hp, m.unit(5).card.hp - 2)
        self.assertEqual(m.unit(1).energy, 0)

    def test_artillery_support_combines_rws_parent_garrison_and_carrier(self):
        m = self.game(["DX01-U11", ZEONG], ["EX02-U01", "DX01-U06"])
        w = self.weapons["EX02-U01A"]
        m.deploy_remote_weapon(3, w)
        m.unit(3).hp = m.unit(4).hp = 2
        plan = self.plan(m, "Artillery Support")
        before = m.to_json()
        for keys in ([], ["3", "3"], ["3", "2"], ["3", "99"]):
            with self.assertRaises(ValueError):
                plan.apply(1, keys, 1)
        self.assertEqual(m.to_json(), before)
        plan.apply(1, ["3", "4", "0", "3:EX02-U01A"], 1)
        self.assertEqual(m.total(0), w.vp + 2 + m.unit(3).card.vp + 15)
        self.assertTrue(m.unit(4).disabled)
        self.assertFalse(m.unit(3).deployed)
        self.assertEqual(m.unit(3).round, m.unit(3).card.timeline + 2)
        self.assertEqual(m.unit(1).round, m.unit(1).card.timeline)
        self.assertNotIn("4", self.plan(m, "Artillery Support").targets)

    def test_enemy_zeong_does_not_boost_and_escape_still_works(self):
        m = self.game(["DX01-U08"], [ZEONG])
        m.unit(1).energy = 1
        target = m.unit(2)
        target.energy = 1
        target.statuses = ["Fracture"]
        target.hp = 3
        plan = self.plan(m, "Tri-Star Assault")
        row, = plan.preview(1, ["2"])
        self.assertEqual(row.damage, 3)
        self.assertTrue(row.can_escape)
        plan.apply(1, ["2"], escape_form=self.head)
        self.assertTrue(target.is_zeong_head)
        self.assertEqual(target.statuses, ["Fracture"])
        self.assertEqual(m.total(0), 0)
        self.plan(m, OTHER.name).apply(1, ["2"], amount=3)
        self.assertFalse(target.deployed)
        self.assertEqual(target.card.number, ZEONG)
        self.assertEqual(m.total(0), 9)

    def test_guard_pending_roll_cost_and_reserve(self):
        m = self.game(["DX01-U08"])
        with self.assertRaisesRegex(ValueError, "Energy"):
            self.plan(m, "Tri-Star Assault").apply(1, ["2"])
        m.unit(1).deployed = False
        with self.assertRaisesRegex(ValueError, "Reserve"):
            self.plan(m, "Tri-Star Assault")
        m.deploy_unit(1)
        m.declare_attack(1, 2, load_attacks(self.catalog)["DX01-U08"][0], 4, 0)
        with self.assertRaisesRegex(ValueError, "attack"):
            self.plan(m, OTHER.name)
