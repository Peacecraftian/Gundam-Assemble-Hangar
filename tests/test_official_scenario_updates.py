"""Verify newly bundled boards against their preserved authoring exports."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from companion.scenarios import load_scenarios,read_scenario_file,scenario_choices
from companion.storage import MatchStore

ROOT=Path(__file__).resolve().parents[1]


class OfficialScenarioUpdateTests(unittest.TestCase):
    def test_vortex_map_and_pulses(self):
        from collections import Counter
        from companion.scenarios import SHATTERED_VORTEX, hex_label, locator_entries, timeline_pulses
        catalog = load_scenarios(ROOT)
        self.assertNotIn("Shattered Vortex", [s["name"] for s in catalog])
        board, = [s for s in catalog if s["name"] == "Operation Shattered Vortex"]
        self.assertEqual(board["id"], SHATTERED_VORTEX)
        self.assertTrue(board["overview"].startswith("Seize Control of the Extreme Battlefield!"))
        self.assertTrue(board["objectives"].startswith("Objective 1 is the Singularity."))
        source = read_scenario_file(ROOT / board["source"])
        self.assertEqual({k: board[k] for k in source}, source)
        self.assertEqual(board["palette"], "space")
        self.assertEqual([(n, hex_label(key), vp) for n, key, vp in locator_entries(board)],
                         [(1, "H07", 5), (2, "C05", 5), (3, "M05", 5), (4, "C10", 5), (5, "M10", 5)])
        cells = board["cells"]
        self.assertEqual(Counter(c["terrain"] for c in cells.values()), dict(ground=169, height1=18, height2=16))
        self.assertEqual(Counter(c["token"] for c in cells.values() if "token" in c),
                         dict(red_base=2, blue_base=2, red_garrison=7, blue_garrison=7, objective=5,
                              upgrade=10, energy=2))
        # The terrain rotates, but the printed garrison colors do not all swap.
        for token, expected in {
            "red_garrison": "C04 J04 B07 J07 H08 F10 M11",
            "blue_garrison": "F04 M04 H06 F07 N07 J10 C11",
            "red_base": "A01 O01", "blue_base": "A14 O14",
            "energy": "A07 O08", "upgrade": "H02 E03 K03 D07 L07 O07 A08 E12 K12 H12",
        }.items():
            self.assertEqual({hex_label(k) for k, c in cells.items() if c.get("token") == token},
                             set(expected.split()))

        for key, cell in cells.items():
            row, col = map(int, key.split("-"))
            opposite = cells[f"{14 + col % 2 - row:02}-{16 - col:02}"]
            self.assertEqual(cell["terrain"], opposite["terrain"], key)
        for phase in (1, 2):
            markers = timeline_pulses(SHATTERED_VORTEX, phase)
            self.assertEqual([(m["round"], m["art"]) for m in markers],
                             [(5, "red-singularity"), (10, "blue-singularity")])
            self.assertEqual([m["number"] for m in markers], [phase*2-1, phase*2])
            for marker in markers:
                self.assertIn(marker["effect"], board["objectives"])
        for other in (None, "Shattered Vortex", "local-copy", "official-gravedigger"):
            self.assertFalse(timeline_pulses(other, 1))
        self.assertFalse(timeline_pulses(SHATTERED_VORTEX, 3))

    def test_gravedigger_preserves_complete_authoring_scenario(self):
        official=next(s for s in load_scenarios(ROOT) if s['id']=='official-gravedigger')
        source=read_scenario_file(ROOT/official['source'])
        self.assertEqual({key:official[key] for key in source},source)
        self.assertEqual(official['palette'],'space')
        for token,count in (('objective',3),('special_objective',2)):
            numbers=sorted(c['objective_number'] for c in official['cells'].values() if c.get('token')==token)
            self.assertEqual(numbers,list(range(1,count+1)))

    def test_azure_restores_only_two_deployment_hexes_and_keeps_identity(self):
        official=next(s for s in load_scenarios(ROOT) if s['id']=='official-azure-fang')
        before=read_scenario_file(ROOT/'authoring/scenarios/export-official-azure-fang-rev2.json')
        after=read_scenario_file(ROOT/official['source'])
        self.assertEqual(official['name'],'Operation Azure Fang')
        for key in ('location','overview','objectives','palette'):
            self.assertEqual(official[key],before[key])
        self.assertEqual(official['cells'],after['cells'])
        changed={key for key in before['cells'] if before['cells'][key]!=official['cells'][key]}
        self.assertEqual(changed,{'01-08','13-08'})
        self.assertEqual(official['cells']['01-08'],{'terrain':'height1','token':'red_base'})
        self.assertEqual(official['cells']['13-08'],{'terrain':'height1','token':'blue_base'})

    def test_shared_selectors_expose_official_entries_with_deletion_protection(self):
        with TemporaryDirectory() as folder:
            store=MatchStore(Path(folder)/'review.sqlite3')
            try:
                choices,labels=scenario_choices(store)
                for identifier in ('official-gravedigger','official-azure-fang','official-shattered-vortex'):
                    position=next(i for i,(s,_) in enumerate(choices) if s['id']==identifier)
                    scenario,revision=choices[position]
                    self.assertEqual(revision,0)
                    self.assertEqual(labels[position],scenario['name'])
                    with self.assertRaises(ValueError):
                        store.delete_scenario(identifier,revision)
            finally:
                store.close()
