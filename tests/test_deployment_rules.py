import unittest

from companion.abilities import DirectDamage
from companion.attacks import load_attacks
from companion.catalog import load_catalog
from companion.match import Match


class DeploymentRulesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()

    def test_basic_model_wraps_only_defeated_copy_and_preserves_vp(self):
        m = Match.new(["Blue", "Red"], "", 2, [["DX01-U04", "DX01-U04"], ["DX01-U10"]], self.catalog)
        for unit in m.units:
            m.deploy_unit(unit.id)
            m.move_token(unit.id, 1, 10)
        m.defeat_unit(1, 1)
        m.defeat_unit(3, 1)
        self.assertEqual([(u.phase, u.round, u.deployed) for u in m.units],
                         [(2, 1, False), (1, 10, True), (2, 2, False)])
        self.assertEqual((m.total(0), m.total(1)), (m.unit(3).card.vp, 6))

    def test_basic_model_applies_to_each_target_of_one_roll(self):
        m = Match.new(["Blue", "Red"], "", 2, [["DX01-U03"], ["DX01-U04", "DX01-U07"]], self.catalog)
        for unit in m.units:
            m.deploy_unit(unit.id)
        m.unit(2).hp = m.unit(3).hp = 2
        gun = load_attacks(self.catalog)["DX01-U03"][0]
        m.declare_attack(1, [2, 3], gun, 3, 0)
        m.save_attack_roll([6, 6, 6], 0)
        args = (gun, 0, [0, 0], [0, 0])
        for row in m.preview_targets(*args):
            self.assertIn("Basic Model", row.summary)
        m.resolve_targets(*args)
        self.assertEqual([u.round for u in m.units], [5, 2, 2])
        self.assertEqual(m.total(0), 11)

    def test_zaku_i_defeated_by_ability(self):
        m = Match.new(["Blue", "Red"], "", 2, [["DX01-U02"], ["DX01-U07"]], self.catalog)
        m.deploy_unit(1)
        m.deploy_unit(2)
        m.unit(2).hp = 2
        DirectDamage(m, 1, "Reactive Fire", {}).apply(1, ["2"])
        self.assertEqual((m.unit(2).round, m.unit(2).deployed, m.total(0)), (2, False, 5))

    def test_fueled_requires_a_real_deployment_of_dx01_guntank(self):
        m = Match.new(["Blue", "Red"], "", 2, [["DX01-U03"], ["PA01-U03"]], self.catalog)
        tank, other = m.units
        m.blocked_deployment(1)
        self.assertEqual((tank.deployed, tank.energy, tank.round), (False, 1, 5))
        m.deploy_unit(1)
        m.deploy_unit(1)
        m.deploy_unit(2)
        self.assertEqual((tank.energy, other.energy), (2, 0))
        m.defeat_unit(1, 1)
        self.assertEqual((tank.deployed, tank.energy, tank.round), (False, 2, 7))
        m.deploy_unit(1)
        self.assertEqual(tank.energy, 3)
