import tkinter as tk
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from companion.artwork import PhotoCache
from companion.theme import setup_theme
from companion.catalog import load_catalog
from companion.match import Match
from companion.touch_service import TouchUnitDialog, destination_positions


class ServiceBayPositionsTests(unittest.TestCase):
    def setUp(self):
        self.match = Match.new(['P1','P2'], '', 2,
                              [['PA01-U01','PA01-U02','PA01-U03'], ['ST01-U04','ST01-U05']], load_catalog())
        for unit in self.match.units:
            self.match.move_token(unit.id, 1, 4)

    def test_current_stack_highlights_existing_position(self):
        self.match.move_token(2,1,4,1)
        display, enabled, selected = destination_positions(self.match,self.match.unit(1),1,4)
        self.assertEqual(display,(1,2,3,4,5))
        self.assertEqual(enabled,(1,2,3))
        self.assertEqual(selected,2)

    def test_new_space_only_allows_real_insertion_positions(self):
        self.match.move_token(2,2,8)
        display, enabled, selected = destination_positions(self.match,self.match.unit(1),2,8)
        self.assertEqual(enabled,(1,2))
        self.assertEqual(selected,2)
        for rank in enabled:
            draft=Match.from_json(self.match.to_json())
            draft.move_token(1,2,8,rank)
            self.assertEqual(draft.tokens(0,2,8)[rank-1].id,1)

    def test_opponent_stack_does_not_create_allied_positions(self):
        self.match.move_token(4,2,8)
        self.match.move_token(5,2,8)
        _, enabled, selected=destination_positions(self.match,self.match.unit(1),2,8)
        self.assertEqual((enabled,selected),((1,),1))

    def test_future_phases_remain_available(self):
        self.match.move_token(1,4,10)
        _, enabled, selected=destination_positions(self.match,self.match.unit(1),4,10)
        self.assertEqual((enabled,selected),((1,),1))
        self.match.move_token(1,5,1,1)
        self.assertEqual(self.match.unit(1).phase,5)


class ServiceBayDialogTests(unittest.TestCase):
    def setUp(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        self.addCleanup(root.destroy)
        root.withdraw()
        setup_theme(root)
        self.match = Match.new(["Blue", "Red"], "", 2, [["DX01-U01", "PA01-U02"], ["ST01-U04"]], load_catalog())
        self.unit = self.match.unit(1)
        self.unit.deployed = True
        self.match.move_token(2, 1, 5)

        def edit(action, _parent):
            action(self.match)
            return True

        self.app = SimpleNamespace(root=root, photos=PhotoCache(root), match=self.match, remote_weapons={}, edit=edit)

    def test_draft_validation_stack_and_save(self):
        bay = TouchUnitDialog(self.app, self.unit)
        bay.fields["Scheduled Round"].buttons[4].invoke()
        self.assertEqual(bay.rank.get(), "2")
        self.assertTrue(bay.ranks.buttons[2].instate(["disabled"]))
        bay.ranks.buttons[0].invoke()
        bay.status_buttons["Fracture"].invoke()
        bay.shield_buttons[1].invoke()
        bay.upgrade_buttons["speed"].invoke()
        bay.hp.set(str(self.unit.card.hp + 1))
        bay.save()
        self.assertTrue(bay.fields["HP"].instate(["invalid"]))
        self.assertEqual(self.unit.shields[1], "empty")
        bay.hp.set("8")
        bay.energy.set("103")
        bay.note.set("Hold position")
        bay.save()
        self.assertEqual((self.unit.hp, self.unit.energy, self.unit.note), (8, 103, "Hold position"))
        self.assertEqual(self.match.tokens(0, 1, 5)[0].id, 1)
        self.assertEqual(self.unit.shields[1], "active")
        self.assertEqual(self.unit.speed, 1)
        self.assertIn("Fracture", self.unit.statuses)

    def test_reserve_and_future_phase_can_be_discarded(self):
        bay = TouchUnitDialog(self.app, self.unit)
        bay.deploy_button.invoke()
        self.assertTrue(bay.status_buttons["Slow"].instate(["disabled"]))
        bay.phase_choices.buttons[-1].invoke()
        self.assertEqual(bay.phase.get(), "4")
        with patch("companion.dialogs.messagebox.askyesnocancel", return_value=False):
            bay.cancel()
        self.assertTrue(self.unit.deployed)
        self.assertEqual(self.unit.phase, 1)

    def test_completed_match_keeps_all_editors_disabled(self):
        self.match.winner = 0
        bay = TouchUnitDialog(self.app, self.unit)
        self.assertTrue(all(widget.instate(["disabled"]) for widget in bay.inputs))
        bay.cancel()


if __name__ == "__main__":
    unittest.main(verbosity=2)
