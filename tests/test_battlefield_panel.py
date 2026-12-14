"""Regression checks for the shared objective data and Battlefield controls."""
import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from companion.catalog import load_catalog
from companion.scenarios import (
    HEX_KEYS, hex_label, load_scenarios, locator_entries, move_objective, objective_locations,
    parse_scenario_export, set_scenario_token, with_objective_scores,
)
from companion.storage import MatchStore
from companion.theme import BATTLEFIELD
from companion.ui import Companion


class ObjectiveLocatorTests(unittest.TestCase):
    def test_bundled_scores_are_bound_to_number_and_scenario(self):
        scenarios = {s["id"]: s for s in load_scenarios()}
        lockdown = scenarios["official-lockdown"]
        self.assertEqual(objective_locations(lockdown), [
            (1, "07-08", 8), (2, "03-02", 5), (3, "11-02", 5), (4, "07-12", 5),
        ])
        # Special objective tokens have independent numbering.
        grave = scenarios["official-gravedigger"]
        self.assertEqual(objective_locations(grave), [
            (1, "07-08", 5), (2, "07-01", 8), (3, "08-15", 8),
        ])
        custom = dict(lockdown, id="local-example")
        self.assertEqual(objective_locations(custom),
                         [(n, key, None) for n, key, _ in objective_locations(lockdown)])

    def test_labels_are_column_first_and_unique(self):
        self.assertEqual(len({hex_label(key) for key in HEX_KEYS}), len(HEX_KEYS))
        self.assertEqual([hex_label(k) for k in ("01-01", "07-08", "13-14", "14-15")],
                         ["A01", "H07", "N13", "O14"])

    def test_move_keeps_scores_numbering_and_terrain(self):
        board = next(s for s in load_scenarios() if s["id"] == "official-gravedigger")
        cells = with_objective_scores(board)["cells"]
        cells["01-01"] = {"terrain": "height2", "special_terrain": "water"}
        source = cells["07-08"].copy()
        self.assertTrue(move_objective(cells, "07-08", "01-01"))
        self.assertEqual(cells["01-01"], dict(source, terrain="height2", special_terrain="water"))
        self.assertEqual(cells["07-08"], {"terrain": "ground", "special_terrain": "minovsky_particles"})
        self.assertFalse(move_objective(cells, "01-01", "01-01"))
        with self.assertRaises(ValueError):
            move_objective(cells, "01-01", "07-01")
        self.assertEqual(cells["01-01"]["objective_vp"], 5)
        set_scenario_token(cells, "01-01", "upgrade")
        self.assertNotIn("objective_vp", cells["01-01"])
        self.assertEqual(cells["07-01"]["objective_number"], 1)
        self.assertEqual(cells["07-01"]["objective_vp"], 8)

    def test_invalid_or_orphaned_points_rejected(self):
        board = next(s for s in load_scenarios() if s["id"] == "official-lockdown")
        for value in (-1, True, 1.5, "5", None):
            board["cells"]["07-08"]["objective_vp"] = value
            with self.assertRaises(ValueError):
                parse_scenario_export(json.dumps(board).encode())
        board["cells"]["07-08"]["objective_vp"] = 0
        board["cells"]["01-01"]["objective_vp"] = 1
        with self.assertRaises(ValueError):
            parse_scenario_export(json.dumps(board).encode())


class BattlefieldPanelTests(unittest.TestCase):
    def setUp(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        root.withdraw()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        app = Companion(root, load_catalog(), MatchStore(self.folder / "test.sqlite3"))
        self.addCleanup(app.close)
        app.battlefield_scenario = "official-lockdown"
        app.switch_workspace(BATTLEFIELD)
        self.screen = app.battlefield_screen

    def test_inspection_never_edits_the_scenario(self):
        screen = self.screen
        before = screen.scenario.copy()
        before["cells"] = {key: cell.copy() for key, cell in screen.cells.items()}
        screen.tabs["objectives"].invoke()
        self.assertEqual(screen.briefing.get("1.0", "end-1c"), before["objectives"])
        screen.brushes["special_terrain", "water"].invoke()
        self.assertEqual(screen.hud_terrain, "water")
        screen.expand_button.invoke()
        self.assertTrue(screen.expanded)
        screen.expand_button.invoke()
        screen.locators["11-02"].invoke()
        self.assertIsNone(screen.filter)
        self.assertIsNone(screen.hud_terrain)
        self.assertEqual(screen.selected, "11-02")
        self.assertEqual(screen.scenario, before)

    def test_edit_history_local_copy_and_file_roundtrip(self):
        screen = self.screen
        screen.start_edit()
        self.assertFalse(screen.can_delete())
        screen.choose_brush(("terrain", "height2"))
        screen.selected = "01-01"
        screen.paint_selected()
        screen.toggle_erase()
        screen.paint_selected()
        self.assertEqual(screen.cells["01-01"]["terrain"], "ground")
        screen.undo_button.invoke()
        self.assertEqual(screen.cells["01-01"]["terrain"], "height2")
        screen.redo_button.invoke()
        self.assertEqual(screen.cells["01-01"]["terrain"], "ground")
        screen.undo_button.invoke()
        screen.save_edit()
        self.assertEqual(screen.revision, 1)
        self.assertFalse(screen.edit_area.winfo_manager())
        self.assertEqual(screen.briefing_frame.winfo_manager(), "pack")
        original = screen.scenario
        path = str(self.folder / "scenario.json")
        with patch("companion.battlefield.filedialog.asksaveasfilename", return_value=path):
            screen.export_scenario()
        with patch("companion.battlefield.filedialog.askopenfilename", return_value=path):
            screen.import_scenario()
        self.assertNotEqual(original["id"], screen.scenario["id"])
        self.assertEqual(screen.cells, original["cells"])
        screen.start_edit()
        self.assertTrue(screen.can_delete())
        with patch("companion.battlefield.messagebox.askyesno", return_value=True):
            screen.delete_edit()
        screen.refresh_scenarios("official-lockdown")
        self.assertEqual(screen.cells["01-01"]["terrain"], "ground")

    def test_adjust_move_undo_and_reopen(self):
        screen = self.screen
        screen.start_edit()
        self.assertTrue(screen.edit_tabs["Markers"].instate(["selected"]))
        screen.marker_rows["07-08"][3].invoke()
        screen.marker_rows["07-08"][0].invoke()
        screen.place_marker("03-02")
        self.assertEqual(screen.moving, "07-08")
        screen.selected = "01-01"
        screen.paint_selected()
        self.assertEqual(screen.cells["01-01"]["objective_vp"], 9)
        self.assertIn("01-01", screen.marker_rows)
        screen.undo_button.invoke()
        self.assertEqual(screen.cells["07-08"]["objective_vp"], 9)
        screen.undo_button.invoke()
        self.assertEqual(screen.cells["07-08"]["objective_vp"], 8)
        screen.redo_button.invoke()
        screen.redo_button.invoke()
        screen.save_edit()
        self.assertEqual(objective_locations(screen.scenario)[0], (1, "01-01", 9))
        path = str(self.folder / "scored.json")
        with patch("companion.battlefield.filedialog.asksaveasfilename", return_value=path):
            screen.export_scenario()
        with patch("companion.battlefield.filedialog.askopenfilename", return_value=path):
            screen.import_scenario()
        self.assertEqual(objective_locations(screen.scenario)[0], (1, "01-01", 9))
        screen.refresh_scenarios("official-lockdown")
        self.assertEqual(objective_locations(screen.scenario)[0], (1, "07-08", 8))

    def test_special_marker_distinguishes_zero_from_unset(self):
        screen = self.screen
        screen.refresh_scenarios("official-gravedigger")
        screen.start_edit()
        key = objective_locations(screen.scenario, "special_objective")[0][1]
        move, minus, _, plus = screen.marker_rows[key]
        plus.invoke()
        minus.invoke()
        self.assertEqual(screen.cells[key]["objective_vp"], 0)
        minus.invoke()
        self.assertNotIn("objective_vp", screen.cells[key])
        screen.undo_button.invoke()
        move.invoke()
        screen.place_marker("01-01")
        screen.save_edit()
        self.assertIn((1, "01-01", 0), locator_entries(screen.scenario))
        self.assertIn("01-01", screen.locators)
