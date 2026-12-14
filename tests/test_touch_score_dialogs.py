import sys
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from companion.artwork import PhotoCache
from companion.catalog import load_catalog, load_unit_forms
from companion.match import Match, GARRISON_RESCUE, GARRISON_DEFEAT, UNIT_DEFEAT
from companion.theme import setup_theme
from companion.touch_scores import TouchScoreDialog


class TouchScoreTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"Native Tk display unavailable: {error}")
        self.root.withdraw()
        setup_theme(self.root)
        match = Match.new(['Blue', 'Red'], '', 3, [['PA01-U01', 'PA01-U02'], ['ST01-U04']], load_catalog())
        match.unit(2).deployed = match.unit(3).deployed = True
        self.app = SimpleNamespace(root=self.root, match=match, selected_id=2,
            photos=PhotoCache(self.root), remote_weapons={}, deployment=Mock(), announce=Mock())
        self.actions = []
        def edit(action, parent):
            draft = Match.from_json(self.app.match.to_json())
            action(draft)
            self.actions.append(self.app.match.to_json())
            self.app.match = draft
            return True
        self.app.edit = edit
        self.show = patch.object(TouchScoreDialog, 'show')
        self.show.start()

    def tearDown(self):
        self.show.stop()
        self.root.destroy()

    def open(self, reason):
        return TouchScoreDialog(self.app, 0, reason=reason)

    def test_inspection_does_not_change_rescuer_and_reward_is_optional(self):
        m = Match.new(['Blue','Red'], '', 2, [['EX01-U02','ST01-U01'],['ST01-U04']], load_catalog())
        for u in m.units:
            m.deploy_unit(u.id)
        self.app.match = m
        m.toggle_activation(1)
        for reason in (GARRISON_DEFEAT, GARRISON_RESCUE):
            d = self.open(reason)
            self.assertEqual(d.targets.current(), 0)
            self.assertEqual(bool(d.reward_button.winfo_manager()), reason == GARRISON_RESCUE)
            d.cancel()
        d = self.open(GARRISON_RESCUE)
        d.reward_button.invoke()
        self.assertEqual(self.app.match.unit(1).shield_active, 1)
        self.assertEqual(self.app.match.total(0), 2)
        self.assertEqual(len(self.actions), 1)

    def test_ball_move_reminder_only_on_its_own_tracked_rescue(self):
        for tracked, reason in ((True, GARRISON_DEFEAT), (False, GARRISON_RESCUE), (True, GARRISON_RESCUE)):
            m = Match.new(['Blue','Red'], '', 2, [['DX01-U05'], ['ST01-U04']], load_catalog())
            m.deploy_unit(1)
            m.deploy_unit(2)
            if tracked:
                m.toggle_activation(1)
            self.app.match = m
            self.app.selected_id = 1
            self.open(reason).record()
            self.assertEqual("Ball may Move 2" in self.app.announce.call_args.args[0],
                             tracked and reason == GARRISON_RESCUE)
            self.assertEqual(self.app.match.total(0), 2)
            self.assertEqual(self.app.match.rescue_count(0), int(reason == GARRISON_RESCUE))

    def test_maneuver_toggle_follows_actor_and_resets_on_switch(self):
        m = Match.new(['Blue','Red'], '', 2, [['EX01-U02','ST01-U01'],['ST01-U04']], load_catalog())
        for u in m.units:
            m.deploy_unit(u.id)
        m.unit(1).energy = 1
        self.app.match = m
        m.toggle_activation(1)
        d = self.open(GARRISON_RESCUE)
        d.maneuver_button.invoke()
        self.assertIn("TL 0", d.summary.cget("text"))
        d.targets.current(1)
        d.set_target_points()
        self.assertFalse(d.maneuver.get())
        self.assertFalse(d.maneuver_button.winfo_manager())
        d.targets.current(0)
        d.set_target_points()
        d.maneuver_button.invoke()
        d.reward_button.invoke()
        self.assertEqual(self.app.match.unit(1).round, m.unit(1).round)
        self.assertEqual(self.app.match.unit(1).shield_active, 1)
        self.assertEqual(self.app.match.unit(1).energy, 0)

    def test_adjustment_and_cancel_do_not_modify_until_record(self):
        d = self.open(TouchScoreDialog.ADJUST_VP)
        d.adjust_points(-5)
        d.adjust_points(1)
        self.assertEqual(d.points.get(), '-4')
        d.cancel()
        self.assertEqual(self.app.match.total(0), 0)
        self.assertEqual(self.actions, [])
        d = self.open(TouchScoreDialog.ADJUST_VP)
        d.adjust_points(-5)
        d.record()
        self.assertEqual(self.app.match.total(0), -5)
        self.assertEqual(len(self.actions), 1)

    def test_preview_tracks_signed_changes_and_player_without_saving(self):
        dialog = self.open(TouchScoreDialog.SCENARIO_GOAL)
        self.assertEqual(dialog.header.player, (0, 'Blue'))
        dialog.phase.set('2')
        dialog.adjust_points(-5)
        self.assertIn('Phase 2', dialog.summary.cget('text'))
        self.assertIn('-5 VP', dialog.summary.cget('text'))
        dialog.points.set('-')
        self.assertIn('—', dialog.delta.cget('text'))
        dialog.header.close.invoke()
        self.assertFalse(self.actions)
        self.assertEqual(self.app.match.total(0), 0)

    def test_enemy_portrait_keeps_scoring_player_on_header(self):
        dialog = self.open(UNIT_DEFEAT)
        dialog.targets.buttons[0].invoke()
        self.assertEqual(dialog.header.player, (0, 'Blue'))
        self.assertTrue(dialog.targets.buttons[0].instate(['selected']))
        self.assertEqual(dialog.selected_target()[0].player, 1)
        self.assertFalse(dialog.amount.winfo_manager())
        self.assertFalse(self.actions)

    def test_goal_phase_note_and_animation(self):
        d = self.open(TouchScoreDialog.SCENARIO_GOAL)
        d.phase.set('3')
        d.note.set('Objective 2')
        d.adjust_points(5)
        d.record()
        self.assertEqual(self.app.match.scores[-1].phase, 3)
        self.assertIn('Objective 2', self.app.match.scores[-1].reason)
        self.assertEqual(self.app.match.total(0), 5)
        self.app.deployment.play_goal.assert_called_once_with(side=0, points=5)

    def test_garrison_targets_second_deployed_slot_and_preserves_fixed_award(self):
        for reason in (GARRISON_RESCUE, GARRISON_DEFEAT):
            d = self.open(reason)
            self.assertEqual(d.selected_target()[0].id, 2)
            self.assertEqual(d.points.get(), '2')
            d.adjust_points(5)
            self.assertEqual(d.points.get(), '2')
            before = self.app.match.unit(2).round
            d.record()
            self.assertEqual(self.app.match.unit(2).round, before + (2 if reason == GARRISON_RESCUE else 0))
        self.assertEqual(self.app.match.total(0), 4)
        self.assertEqual(len(self.actions), 2)

    def test_zeong_can_cancel_or_escape_before_manual_defeat(self):
        catalog = load_catalog()
        self.app.match = Match.new(["Blue", "Red"], "", 2, [["ST01-U01"], ["DX01-U09"]], catalog)
        self.app.match.deploy_unit(2)
        self.app.match.unit(2).energy = 1
        d = self.open(UNIT_DEFEAT)
        d.targets.current(0)
        d.set_target_points()
        head = load_unit_forms(catalog)["DX01-U09A"]
        with patch("companion.dialogs.ask_emergency_escape", side_effect=[None, head]):
            d.record()
            self.assertEqual(self.actions, [])
            d.record()
        self.assertEqual(self.app.match.unit(2).card.number, head.number)
        self.assertEqual(self.app.match.total(0), 0)
        self.app.deployment.play_defeat.assert_not_called()
        d = self.open(UNIT_DEFEAT)
        d.targets.current(0)
        d.set_target_points()
        d.record()
        self.assertEqual(self.app.match.total(0), 9)
        self.assertEqual(self.app.match.unit(2).card.number, "DX01-U09")
        self.app.deployment.play_defeat.assert_called_once()

    def test_reason_switch_to_defeat_clears_allied_selection(self):
        d = self.open(GARRISON_RESCUE)
        d.reason.set(UNIT_DEFEAT)
        d.update_reason()
        self.assertEqual([u.player for u, _ in d.target_options], [1])
        self.assertIsNone(d.selected_target()[0])
        self.assertTrue(d.record_button.instate(['disabled']))
        d.targets.current(0)
        d.set_target_points()
        vp = self.app.match.unit(3).card.vp
        d.record()
        self.assertEqual(self.app.match.total(0), vp)
        self.assertFalse(self.app.match.unit(3).deployed)
        self.assertEqual(self.app.match.unit(3).hp, self.app.match.unit(3).card.hp)
        self.assertEqual(len(self.actions), 1)

if __name__ == '__main__':
    unittest.main()
