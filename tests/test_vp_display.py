"""The VP windows remain native score controls across refreshes and layout changes."""
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from companion.catalog import load_catalog
from companion.match import Match
from companion.storage import MatchStore
from companion.touch_scores_panel import ScoreDialog
from companion.ui import Companion
from companion.vp_display import vp_display


class VictoryPointTests(unittest.TestCase):
    def test_counters_fit_and_states_stay_distinct(self):
        for width, height in ((80, 72), (70, 72), (58, 62)):
            for value in ("00", "07", "123", "-45", "6789"):
                with self.subTest(size=(width, height), value=value):
                    window = vp_display(value, width, height, 0)
                    self.assertEqual(window.size, (width, height))
                    # The lit strokes must remain inside the glass even on small screens.
                    lit = window.getchannel("R").point(lambda r: 255 if r > 200 else 0)
                    left, top, right, bottom = lit.getbbox()
                    self.assertGreaterEqual(min(left, top, width - right, height - bottom), 7)
        states = ("normal", "hover", "focus", "pressed", "disabled")
        self.assertEqual(len({vp_display("05", 80, 72, 1, s).tobytes() for s in states}), len(states))

    def test_tap_adjust_undo_and_finish(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        root.withdraw()
        catalog = load_catalog()
        store = MatchStore(Path(":memory:"))
        match = Match.new(["Blue", "Red"], "", 2, [["PA01-U01"], ["ST01-U04"]], catalog)
        store.save(match, 0)
        app = Companion(root, catalog, store)
        self.addCleanup(app.close)
        root.geometry("1600x900+0+0")
        root.deiconify()
        root.update()
        left, right = app.score_readouts
        self.assertEqual(left.cget("text"), "00")
        original = left.cget("image")
        with patch.object(ScoreDialog, "__init__", return_value=None) as adjust:
            right.invoke()
            adjust.assert_called_once_with(app, 1, reason=ScoreDialog.ADJUST_VP)
        app.edit(lambda m: m.record_score(0, 1, -123, "Adjustment"), root)
        root.update_idletasks()
        self.assertEqual(left.cget("text"), "-123")
        self.assertEqual(right.cget("text"), "00")
        self.assertNotEqual(left.cget("image"), original)
        self.assertEqual((left.winfo_width(), left.winfo_height()), (80, 72))
        app.undo()
        root.update_idletasks()
        self.assertEqual(left.cget("text"), "00")
        self.assertEqual(left.cget("image"), original)
        app.edit(lambda m: m.finish(0), root)
        root.update_idletasks()
        for score in app.score_readouts:
            self.assertTrue(score.instate(["disabled"]))
            self.assertTrue(score.cget("image"))
