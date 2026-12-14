import sys
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from companion.artwork import PhotoCache
from companion.catalog import load_catalog
from companion.attacks import load_attacks, MAX_DICE
from companion.match import Match
from companion.theme import setup_theme
from companion.touch_actions import TouchTimelineAction, TouchDicePrompt, TouchDiceTray, Stepper

class TouchActionTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root=tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"Native Tk display unavailable: {error}")
        self.root.withdraw()
        setup_theme(self.root)
        self.catalog=load_catalog()
        match=Match.new(['Blue','Red'], '', 2, [['PA01-U01','PA01-U02'],['ST01-U04']],self.catalog)
        match.unit(2).deployed=match.unit(3).deployed=True
        self.app=SimpleNamespace(root=self.root,match=match,selected_id=2,revision=1,
            photos=PhotoCache(self.root),deployment=Mock(),announce=Mock())
        self.actions=[]
        def edit(action,parent):
            draft=Match.from_json(self.app.match.to_json())
            action(draft)
            self.actions.append(self.app.match.to_json())
            self.app.match=draft
            return True
        self.app.edit=edit
        self.show=patch('companion.dialogs.Dialog.show')
        self.show.start()

    def tearDown(self):
        self.show.stop()
        self.root.destroy()

    def attack_prompt(self):
        unit=self.app.match.unit(2)
        profiles=load_attacks(self.catalog)[unit.card.number]
        return TouchDicePrompt(self.root,unit=unit,profiles=profiles,app=self.app)

    def test_active_default_and_optional_status_reset_when_switching_target(self):
        m = Match.new(["Blue","Red"], "", 2, [["ST01-U05","ST01-U01"],["EX01-U02","ST01-U03"]], self.catalog)
        for u in m.units:
            m.deploy_unit(u.id)
        self.app.match = m
        m.unit(1).energy = 1
        m.toggle_activation(1)
        for action in ("Dash","Energize"):
            form = TouchTimelineAction(self.app, 0, action)
            self.assertEqual(form.choice.current(), 0)
            form.cancel()
        d = TouchDicePrompt(self.root, unit=m.unit(1), profiles=load_attacks(self.catalog)["ST01-U05"], app=self.app)
        d.target_choice.choose(0)
        d.status_button.invoke()
        self.assertEqual(d.dice_count(), 5)
        d.target_choice.choose(1)
        self.assertFalse(d.use_status.get())
        self.assertEqual(d.dice_count(), 3)
        d.target_choice.choose(2)
        self.assertTrue(d.status_button.instate(["disabled"]))
        d.cancel()
        self.assertEqual(m.unit(1).energy, 1)
        self.assertFalse(m.unit(3).statuses)

    def test_multi_target_portraits_toggle_and_switching_weapons_limits_selection(self):
        m = Match.new(["Blue", "Red"], "", 2, [["DX01-U03"], ["DX01-U08", "ST01-U05"]], self.catalog)
        for unit in m.units:
            m.deploy_unit(unit.id)
        self.app.match = m
        d = TouchDicePrompt(self.root, unit=m.unit(1), profiles=load_attacks(self.catalog)["DX01-U03"], app=self.app)
        first, second, garrison = d.target_choice.buttons
        first.invoke()
        second.invoke()
        self.assertTrue(first.instate(["selected"]) and second.instate(["selected"]))
        second.invoke()
        self.assertFalse(second.instate(["selected"]))
        garrison.invoke()
        d.weapon_index.set(1)
        self.assertEqual(d.selected_targets()[0], [2])
        d.weapon_index.set(0)
        second.invoke()
        d.error = Mock()
        with patch.object(d, "create_tray") as create:
            self.assertFalse(d.conditions[0][0].winfo_manager())
            self.assertIn("3 D10", d.roll_button.cget("text"))
            self.assertIn("5 D10", d.entrenched_button.cget("text"))
            self.assertEqual(self.actions, [])
            d.entrenched_button.invoke()
            d.error.assert_not_called()
            create.assert_called_once()
        self.assertEqual(self.app.match.pending_attack["targets"], [2, 3])
        self.assertEqual(self.app.match.unit(1).round, 5)

    def dx_prompt(self, card, energy=1):
        m = Match.new(["Blue", "Red"], "", 2, [[card], ["DX01-U02", "DX01-U09"]], self.catalog)
        for unit in m.units:
            m.deploy_unit(unit.id)
        m.unit(1).energy = energy
        self.app.match = m
        return TouchDicePrompt(self.root, unit=m.unit(1), profiles=load_attacks(self.catalog)[card], app=self.app)

    def test_target_switching_updates_bonus_without_changing_other_modifiers(self):
        d = self.dx_prompt("DX01-U01")
        d.weapon_index.set(1)
        d.upgrades.set("2")
        d.strength.set("-1")
        for index, count in ((0, 8), (1, 11), (2, 8), (1, 11)):
            d.target_choice.buttons[index].invoke()
            self.assertIn(f"{count} D10", d.pool.get())
        d.weapon_index.set(0)
        self.assertEqual(d.dice_count(), 5)
        d.weapon_index.set(1)
        with patch.object(d, "create_tray") as create:
            d.roll()
        self.assertEqual(create.call_args.args[2], 11)
        self.assertEqual(self.app.match.pending_attack["count"], 11)

    def test_gm_accuracy_preserves_manual_modifier_on_weapon_switch(self):
        d = self.dx_prompt("DX01-U04")
        self.assertEqual(d.accuracy.get(), "1")
        d.accuracy.set("-1")
        d.weapon_index.set(1)
        self.assertEqual(d.accuracy.get(), "-2")
        d.weapon_index.set(0)
        self.assertEqual(d.accuracy.get(), "-1")
        d.cancel()

    def test_guntank_roll_buttons_update_cost_and_count_without_extra_prompt(self):
        for near in (True, False):
            d = self.dx_prompt("DX01-U03")
            d.target_choice.buttons[0].invoke()
            d.weapon_index.set(1)
            d.conditions[1][2].invoke()
            d.strength.set("1")
            self.assertIn("8 D10", d.roll_button.cget("text"))
            self.assertIn("10 D10", d.entrenched_button.cget("text"))
            with patch.object(d, "create_tray") as create:
                (d.entrenched_button if near else d.roll_button).invoke()
                self.assertEqual(create.call_args.args[2], 10 if near else 8)
            self.assertEqual(self.app.match.unit(1).energy, 0)

    def test_paid_options_are_weapon_specific_and_cancel_is_free(self):
        d = self.dx_prompt("DX01-U03")
        d.weapon_index.set(1)
        d.conditions[1][2].invoke()
        self.assertEqual(d.dice_count(entrenched=True), 9)
        self.assertIn("Range 7", d.pool.get())
        d.weapon_index.set(0)
        self.assertFalse(d.spend.get())
        self.assertEqual(d.dice_count(entrenched=True), 5)
        d.cancel()
        self.assertEqual(self.app.match.unit(1).energy, 1)
        self.assertFalse(self.actions)
        d = self.dx_prompt("DX01-U09", energy=0)
        d.weapon_index.set(1)
        self.assertTrue(d.conditions[1][2].instate(["disabled"]))
        d.cancel()

    def test_challenge_changes_pool_target_and_response_shortcut(self):
        from companion.ability_dialog import choose_response
        m = Match.new(["Blue","Red"],"",2,[["DX01-U01"],["DX01-U09","DX01-U04","DX01-U08"]],self.catalog)
        for unit in m.units:
            m.deploy_unit(unit.id)
        m.unit(4).energy = 1
        m.toggle_activation(1)
        self.app.match = m
        self.app.remote_weapons = {}
        d = TouchDicePrompt(self.root, unit=m.unit(1), profiles=load_attacks(self.catalog)["DX01-U01"], app=self.app)
        d.weapon_index.set(1)
        d.target_choice.buttons[0].invoke()
        self.assertEqual(d.dice_count(), 10)
        d.challenge_panel.winfo_children()[1].invoke()
        self.assertEqual(d.dice_count(), 7)
        with patch.object(d, "create_tray") as create:
            d.roll()
            self.assertEqual(create.call_args.kwargs["target"].id, 3)
        m = self.app.match
        m.save_attack_roll([1]*7, 0)
        m.resolve_attack(1, 3, 0)
        response = choose_response(self.app)
        self.assertEqual(response.keys, ["1"])
        self.assertEqual(response.targets.current(), 0)
        response.near.set(0)
        response.update_preview()
        response.confirm.invoke()
        self.assertEqual(self.app.match.unit(4).energy, 0)
        self.assertEqual(self.app.match.active_id, 1)

    def test_minelayer_and_both_response_buttons(self):
        from companion.ability_dialog import AbilityDialog, choose_response

        def buttons(widget):
            for child in widget.winfo_children():
                if child.winfo_class() == "TButton":
                    yield child
                yield from buttons(child)

        m = Match.new(["Blue","Red"],"",2,[["DX01-U10","DX01-U11"],["DX01-U04","DX01-U08"]],self.catalog)
        for u in m.units:
            m.deploy_unit(u.id)
            u.energy = 1
        m.toggle_activation(1)
        self.app.match = m
        self.app.selected_unit = lambda: self.app.match.unit(1)
        self.app.remote_weapons = {}
        for text, supply in (("Place 2", 4), ("Return 1", 5)):
            d = AbilityDialog(self.app)
            next(b for b in buttons(d.window) if text in b.cget("text")).invoke()
            self.assertEqual(self.app.match.unit(1).mine_supply, supply)
        m = self.app.match
        gun = load_attacks(self.catalog)["DX01-U10"][0]
        m.declare_attack(1, 3, gun, 1, 0)
        m.save_attack_roll([1], 0)
        m.resolve_attack(1, 3, 0)
        choose_response(self.app)
        names = [b.cget("text") for b in buttons(self.root)]
        self.assertTrue(any("Artillery Support" in name for name in names))
        self.assertTrue(any("Tri-Star Assault" in name for name in names))

    def test_repair_portraits_preview_switch_cancel_and_save(self):
        from companion.ability_dialog import AbilityDialog
        from companion.match import GARRISON_RESCUE
        m = Match.new(["Blue", "Red"], "", 2, [["DX01-U05", "DX01-U04", "DX01-U04"], ["DX01-U02"]], self.catalog)
        for unit in m.units:
            m.deploy_unit(unit.id)
        m.unit(1).energy = 1
        m.unit(2).hp, m.unit(3).hp = 5, 9
        self.app.match = m
        self.app.selected_unit = lambda: m.unit(1)
        self.app.remote_weapons = {}
        d = AbilityDialog(self.app)
        self.assertTrue(d.confirm.instate(["disabled"]))
        self.assertIn("Rescue", d.preview.cget("text"))
        d.cancel()
        m.record_garrison(2, 1, GARRISON_RESCUE)
        d = AbilityDialog(self.app)
        self.assertEqual(d.keys, ["2", "3"])
        d.name.set("Other ability")
        d.rebuild()
        self.assertEqual(d.confirm.cget("text"), "Apply Damage")
        d.name.set("Emergency Repairs")
        d.rebuild()
        self.assertEqual(d.confirm.cget("text"), "Apply Repair")
        self.assertTrue(d.confirm.instate(["disabled"]))
        d.targets.buttons[1].invoke()
        self.assertIn("HP 9 → 10", d.preview.cget("text"))
        self.assertEqual(self.actions, [])
        d.confirm.invoke()
        self.assertEqual([u.hp for u in self.app.match.units[1:3]], [5, 10])
        self.assertEqual(self.app.match.unit(1).energy, 0)
        self.assertEqual(len(self.actions), 1)

    def test_ability_damage_prompt_switches_dealer_and_preserves_fracture(self):
        from companion.ability_dialog import AbilityDialog
        m = Match.new(["Blue", "Red"], "", 2, [["DX01-U12", "DX01-U09", "ST01-U04"], ["DX01-U06"]], self.catalog)
        for unit in m.units:
            m.deploy_unit(unit.id)
        m.unit(1).energy = 1
        m.unit(4).statuses = ["Fracture"]
        self.app.match = m
        self.app.selected_unit = lambda: m.unit(1)
        self.app.remote_weapons = {}
        d = AbilityDialog(self.app)
        d.dealer.buttons[1].invoke()
        self.root.update()
        self.assertTrue(d.confirm.instate(["disabled"]))
        d.range_row.winfo_children()[-1].invoke()
        self.assertIn("3 damage", d.preview.cget("text"))
        d.dealer.buttons[0].invoke()
        self.root.update()
        self.assertEqual(d.near.get(), -1)
        self.assertIn("3 damage", d.preview.cget("text"))
        d.confirm.invoke()
        self.assertEqual(self.app.match.unit(4).hp, 27)
        self.assertEqual(self.app.match.unit(4).statuses, ["Fracture"])
        self.assertEqual(self.app.match.unit(1).energy, 0)
        self.assertEqual(len(self.actions), 1)

    def test_dash_and_energize_preserve_transaction_and_preselection(self):
        for action in ('Dash','Energize'):
            d=TouchTimelineAction(self.app,0,action)
            self.assertEqual(d.choice.options[d.choice.current()][0].id,2)
            before=self.app.match.unit(2).round
            d.confirm.invoke()
            self.assertEqual(self.app.match.unit(2).round,before+2)
        self.assertEqual(self.app.match.unit(2).energy,1)
        self.assertEqual(len(self.actions),2)
        self.app.deployment.play_dash.assert_called_once_with(side=0)
        self.app.deployment.play_energize.assert_called_once_with(side=0)

    def test_empty_lineup_cannot_confirm_and_cancel_does_not_edit(self):
        self.app.match.unit(2).deployed=False
        d=TouchTimelineAction(self.app,0,'Dash')
        self.assertTrue(d.confirm.instate(['disabled']))
        d.cancel()
        self.assertEqual(self.actions,[])

    def test_attack_uses_upgrades_modifiers_and_target_in_existing_roll(self):
        self.app.match.unit(2).strength=2
        d=self.attack_prompt()
        printed=d.attack().strength
        self.assertEqual(d.upgrades.get(),'2')
        d.steppers['OTHER STRENGTH MODIFIER'].adjust(-1)
        d.steppers['ACCURACY MODIFIER'].adjust(1)
        self.assertEqual(d.dice_count(),printed+1)
        with patch('companion.touch_actions.TouchDicePrompt.create_tray') as tray:
            d.roll()
        self.assertEqual(tray.call_args.args[2:4],(printed+1,1))
        self.assertEqual(tray.call_args.kwargs['target'].id,3)
        self.assertEqual(tray.call_args.kwargs['revision'],1)

    def test_stale_revision_blocks_attack_and_garrison_remains_available_without_units(self):
        d=self.attack_prompt()
        d.error=Mock()
        self.app.revision=2
        with patch('companion.touch_actions.TouchDicePrompt.create_tray') as tray:
            d.roll()
            tray.assert_not_called()
        d.error.assert_called_once()
        d.cancel()
        self.app.match.unit(3).deployed=False
        d=self.attack_prompt()
        self.assertEqual(d.targets[d.target_choice.current()].label, 'Enemy Garrison')
        self.assertFalse(d.roll_button.instate(['disabled']))

    def test_free_roll_stepper_limits_and_invalid_text_still_validated(self):
        d=TouchDicePrompt(self.root)
        step=d.steppers['NUMBER OF DICE']
        step.adjust(-5)
        self.assertEqual(d.dice_count(),1)
        d.strength.set(str(MAX_DICE))
        step.adjust(5)
        self.assertEqual(d.dice_count(),MAX_DICE)
        d.strength.set('not a number')
        d.error=Mock()
        with patch('companion.touch_actions.TouchDicePrompt.create_tray') as tray:
            d.roll()
            tray.assert_not_called()
        d.error.assert_called_once()

    def test_result_tray_keeps_reroll_selection_and_touch_modifiers(self):
        unit=self.app.match.unit(2)
        with patch.object(TouchDiceTray,'start'):
            tray=TouchDiceTray(self.root,'Attack',3,0,0,app=self.app,attacker=unit,
                               target=self.app.match.unit(3),weapon=load_attacks(self.catalog)[unit.card.number][0],revision=1)
            self.root.update_idletasks()
            tray.reveal((1,5,9))
            tray.selected={0}
            tray.update_results()
            before=tray.values
            tray.reroll()
            self.assertEqual(tray.reroll_indices,(0,))
            self.assertEqual(tray.values,before)
            self.assertIn('TouchTray',tray.apply_button.cget('style'))
            self.assertEqual(tray.damage_modifier.get(),'0')
            tray.cancel()

if __name__=='__main__':
    unittest.main()
