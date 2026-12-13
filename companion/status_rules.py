"""Status automation, based on Core Rulebook v1.2 (2026-11-06), pp. 28-29, 35, 37-38.

Shields resolve last: Fracture tests adjusted combat damage before Shields.
Disarm is explicitly resolved after other After Attack Roll abilities. Its token
is saved immediately after the mandatory reroll; applying damage is a separate edit.
"""
import tkinter as tk
from tkinter import ttk
from . import dice_dialog
from .attacks import critical_bonus, die_result
from .dialogs import Dialog, ask_emergency_escape
from .match import GARRISON
from .match import combat_damage, preview_damage, whole_number, UPGRADE_LABELS
from .touch_actions import TouchBody, TouchDiceTray, Stepper



def disarm_hits(values, accuracy, card_number=None):
    accuracy = whole_number(accuracy, 'Accuracy modifier', -99, 99)
    return tuple(i for i, value in enumerate(values) if die_result(value, accuracy, card_number) != 'miss')


def consume_disarm(match, attacker_id):
    match.consume_disarm(attacker_id)


def resolve_combat_attack(match, attacker_id, target_id, hits, *, timeline_cost=0, modifier=0, note='', weapon_bonus=0, escape_form=None, destroy=''):
    try:
        target = match.attack_target(target_id)
    except StopIteration:
        raise ValueError('Choose an attacker and target from this match.') from None
    result = preview_damage(target, hits, modifier, weapon_bonus, destroy)
    defeated = match.resolve_attack(attacker_id, target_id, hits, timeline_cost=timeline_cost, modifier=modifier, note=note, weapon_bonus=weapon_bonus, escape_form=escape_form, destroy=destroy)
    return defeated, result


class StatusDiceTray(TouchDiceTray):
    def __init__(self, parent, *args, **kwargs):
        attacker = kwargs.get('attacker')
        self.disarmed_attack = attacker is not None and 'Disarm' in attacker.statuses
        app = kwargs.get('app')
        declaration = app.match.pending_attack if app and attacker else None
        self.group = declaration if declaration and declaration.get('targets') else None
        if declaration:
            self.disarmed_attack = declaration['disarmed']
        self.disarm_stage = ('resolved' if declaration and declaration['finalized'] else
                             'pending' if self.disarmed_attack else 'none')
        self.destroy_key = tk.StringVar(parent, '')
        self.upgrade_row = None
        self.upgrade_choices = {}
        self.status_notice = None
        self.reflexes_button = None
        super().__init__(parent, *args, **kwargs)
        if declaration and declaration['values'] is not None:
            self.window.after_cancel(self.job)
            self.job = None
            self.values = tuple(declaration['values'])
            self.show_results()
        if self.attacker is not None:
            self.notice_box = ttk.Frame(self.body, style='Panel.TFrame', padding=(10, 6))
            self.notice_box.pack(fill='x', pady=(0, 6), before=self.canvas)
            self.status_notice = ttk.Label(self.notice_box, style='TouchScore.PanelMuted.TLabel', wraplength=1000)
            if declaration and (app.match.offers_newtype_reflexes() or declaration.get('reflexes_used')):
                self.reflexes_button = ttk.Button(self.notice_box, style='TouchTray.Primary.TButton',
                                                  width=27, command=self.use_reflexes)
                self.reflexes_button.pack(side='right', padx=(8, 0))
                self.status_notice.configure(wraplength=650)
            self.status_notice.pack(side='left', fill='x', expand=True)
            def revise_labels(widget):
                for child in widget.winfo_children():
                    if isinstance(child, ttk.Label) and 'Resolve critical effects, Fracture' in str(child.cget('text')):
                        child.configure(text='Resolve other abilities at the table; Fracture and Shields are calculated automatically.')
                    revise_labels(child)
            revise_labels(self.body)
            if self.app:
                self.refresh_upgrades()
            self.refresh_notice()

    def refresh_upgrades(self):
        choices = self.app.match.destroy_choices()
        if choices != self.upgrade_choices:
            self.upgrade_choices = choices
            self.destroy_key.set('')
            if self.upgrade_row is not None:
                self.upgrade_row.destroy()
                self.upgrade_row = None
            if choices:
                row = self.upgrade_row = ttk.Frame(self.body, style='Panel.TFrame', padding=6)
                row.pack(fill='x', before=self.canvas, pady=(0, 6))
                ttk.Label(row, text='Destroy one upgrade', style='TouchScore.PanelMuted.TLabel').pack(side='left', padx=8)
                for key, label in choices.items():
                    ttk.Radiobutton(row, text=label, value=key, variable=self.destroy_key,
                                    style='TouchActionChoice.TRadiobutton', command=self.update_results).pack(
                                        side='left', expand=True, fill='x', padx=3, ipady=5)
        if self.upgrade_row is not None:
            locked = self.state != 'results' or self.disarm_stage in ('rolling', 'saving')
            for child in self.upgrade_row.winfo_children():
                child.state(['disabled'] if locked else ['!disabled'])

    def refresh_notice(self):
        if self.status_notice is None:
            return
        if self.disarm_stage == 'pending':
            text = ('DISARM · Critical effects blocked for this attack. Finish other After Attack Roll abilities, '
                    'then tap Resolve Disarm to reroll every hit.')
        elif self.disarm_stage == 'rolling':
            text = 'DISARM · Rerolling all hits once. Misses stay unchanged; critical effects remain blocked.'
        elif self.disarm_stage == 'saving':
            text = 'DISARM · Reroll complete. Save Disarm to remove the status before applying damage.'
        elif self.disarm_stage == 'resolved':
            text = 'DISARM RESOLVED · Status removed. Critical effects remain blocked; attack dice are finalized.'
        elif self.target is not None and 'Fracture' in self.target.statuses:
            text = 'FRACTURE · 3+ combat damage before Shields adds 3 damage and consumes the status when applied.'
        else:
            text = ('TL paid · Attack reopens the saved roll. Undo takes back the declaration. '
                    'Resolve other weapon effects at the table.')
        if self.reflexes_button is not None:
            attack = self.app.match.pending_attack or {}
            used = attack.get('reflexes_used')
            ready = (not used and self.state == 'results' and self.disarm_stage in ('none', 'pending')
                     and not self.stale and self.revision == self.app.revision
                     and self.app.match.offers_newtype_reflexes())
            if ready:
                text = 'Select two dice to set to critical. ' + text
            label = 'Newtype Reflexes · Used' if used else 'Newtype Reflexes · 1 Energy'
            self.reflexes_button.configure(text=label)
            self.reflexes_button.state(['!disabled'] if ready and len(self.selected) == 2 else ['disabled'])
        if self.app and self.app.revision == self.revision and self.state == 'results':
            effect = self.app.match.attack_effect()
            note = effect.notice(self.target) if self.target and not self.group else ''
            removed = (self.app.match.pending_attack or {}).get('destroyed_upgrade')
            if removed:
                note = f'{UPGRADE_LABELS[removed]} destroyed'
            elif effect.destroy and not self.upgrade_choices:
                note = 'No upgrade to destroy'
            if note:
                text = note + '  ·  ' + text
        self.status_notice.configure(text=text)

    def use_reflexes(self):
        if (self.reflexes_button is None or self.reflexes_button.instate(['disabled'])
                or self.state != 'results' or self.disarm_stage not in ('none', 'pending')
                or self.stale or self.revision != self.app.revision):
            return
        indices = sorted(self.selected)
        if not self.app.edit(lambda m: m.use_newtype_reflexes(indices, self.accuracy.get()), self.window):
            return
        self.revision = self.app.revision
        self.attacker = self.app.match.unit(self.attacker.id)
        self.values = tuple(self.app.match.pending_attack['values'])
        self.selected.clear()
        self.update_results()

    def accuracy_controls(self):
        def find(widget):
            for child in widget.winfo_children():
                if isinstance(child, Stepper) and child.variable is self.accuracy:
                    yield child
                yield from find(child)
        return list(find(self.controls))

    def update_results(self, *_args):
        # Clear a now-ineligible Shield choice before recalculating damage on a reroll.
        if self.status_notice is not None and self.app and self.app.revision == self.revision:
            self.refresh_upgrades()
        super().update_results(*_args)
        if self.state != 'results':
            return
        if self.disarmed_attack:
            # 9 and 10 are still automatic hits; only their critical effects are
            # suppressed, even after the Disarm token is removed.
            for item in self.canvas.find_withtag('result'):
                if self.canvas.type(item) == 'text':
                    text = self.canvas.itemcget(item, 'text')
                    if ' critical ' in text:
                        label = ' critical roll (effects blocked) ' if text.startswith('1 critical ') else ' critical rolls (effects blocked) '
                        self.canvas.itemconfigure(item, text=text.replace(' critical ', label))
            if self.disarm_stage in ('rolling', 'saving', 'resolved'):
                self.reroll_button.state(['disabled'])
                self.status.configure(text='Dice finalized.' if self.disarm_stage == 'resolved' else 'Resolving Disarm…')
                for stepper in self.accuracy_controls():
                    stepper.entry.state(['readonly'])
                    for _, button in stepper.buttons:
                        button.state(['disabled'])
            if self.app is not None and self.app.revision != self.revision:
                self.reroll_button.state(['disabled'])
        self.refresh_notice()

    def toggle_die(self):
        if self.disarm_stage not in ('rolling', 'saving', 'resolved'):
            super().toggle_die()

    def hover_die(self, event):
        if self.disarm_stage in ('rolling', 'saving', 'resolved'):
            self.canvas.configure(cursor='')
        else:
            super().hover_die(event)

    def reroll(self):
        if self.disarm_stage in ('rolling', 'saving', 'resolved'):
            return
        if self.app is not None and self.app.revision != self.revision:
            self.stale = True
            self.update_results()
            return
        super().reroll()

    def weapon_bonus(self):
        return critical_bonus(self.attacker.card.number, self.weapon, self.values, self.disarmed_attack)

    def update_damage(self, hits):
        try:
            modifier = whole_number(self.damage_modifier.get(), 'Damage modifier', -99, 99)
            result = preview_damage(self.target, hits, modifier, self.weapon_bonus(), self.destroy_key.get())
        except ValueError as error:
            self.damage_summary.configure(text=str(error))
            return
        if self.app.revision != self.revision or self.stale:
            self.damage_summary.configure(text='The match changed. Close this roll and start a new attack.')
            return
        if self.group:
            ready = self.disarm_stage in ('none', 'resolved')
            title = 'Review Targets' if ready else ('Save Disarm' if self.disarm_stage == 'saving' else 'Resolve Disarm')
            self.apply_button.configure(text=title)
            self.damage_summary.configure(text='Review terrain Accuracy and damage separately for each target.' if ready
                                          else 'Disarm rerolls dice that hit any selected enemy once.')
            if not self.applying and not self.applied and self.disarm_stage != 'rolling':
                self.apply_button.state(['!disabled'])
            return
        defeated = result.damage > 0 and result.damage >= self.target.hp
        outcome = (self.target.defeat_summary if defeated and self.target is not GARRISON
                   else f'HP {self.target.hp} → {max(0, self.target.hp-result.damage)}')
        if self.target is GARRISON:
            outcome = '+2 VP · Remove Garrison' if defeated else 'Garrison remains'
        bonus = f' +{self.weapon_bonus()} critical' if self.weapon_bonus() else ''
        fracture = ' +3 Fracture' if result.fracture_bonus else ''
        provisional = 'Before Disarm: ' if self.disarm_stage in ('pending', 'rolling') else ''
        self.damage_summary.configure(text=f'{provisional}{hits} hits {modifier:+d} modifier{bonus}{fracture}'
            f' − {result.blocked} Shields = {result.damage} damage · {outcome}')
        title = {'pending': 'Resolve Disarm', 'rolling': 'Resolving…', 'saving': 'Save Disarm'}.get(self.disarm_stage, 'Apply Damage')
        self.apply_button.configure(text=title)
        if self.app.match.destroy_choices() and not self.destroy_key.get():
            self.damage_summary.configure(text='Choose an upgrade to preview damage. A destroyed Shield cannot block this attack.')
        elif not self.applying and not self.applied and self.disarm_stage != 'rolling':
            self.apply_button.state(['!disabled'])

    def start(self):
        if self.reflexes_button is not None:
            self.reflexes_button.state(['disabled'])
        super().start()
        if self.upgrade_row is not None:
            self.refresh_upgrades()

    def begin_disarm(self):
        if self.disarm_stage != 'pending' or self.state != 'results':
            return
        try:
            indices = disarm_hits(self.values, self.accuracy.get(), self.attacker.card.number)
            if self.group:
                # A die shared across targets is rerolled once if it hits any of them.
                best = int(self.accuracy.get()) + max(self.group['terrain'])
                indices = tuple(i for i, v in enumerate(self.values)
                                if die_result(v, best, self.attacker.card.number) != 'miss')
        except ValueError as error:
            self.error(str(error))
            return
        self.selected = set(indices)
        self.disarm_stage = 'rolling' if indices else 'saving'
        self.refresh_notice()
        if indices:
            self.reroll_indices = indices
            self.start()
        else:
            # No successful dice means there is nothing to reroll; this attack
            # still exhausts the next-attack status at the resolution checkpoint.
            self.finish_disarm()

    def reveal(self, rolled):
        mandatory = self.disarm_stage == 'rolling'
        super().reveal(rolled)
        if mandatory:
            self.disarm_stage = 'saving'
            self.finish_disarm()
        elif self.app and self.attacker and self.app.match.pending_attack:
            if self.app.revision == self.revision and self.app.edit(
                    lambda m: m.save_attack_roll(self.values, self.accuracy.get()), self.window):
                self.revision = self.app.revision
            else:
                self.stale = True
            self.update_results()

    def finish_disarm(self):
        if self.app.revision != self.revision:
            self.stale = True
            self.update_results()
            return
        def consume(match):
            if match.pending_attack:
                match.save_attack_roll(self.values, self.accuracy.get(), resolve_disarm=True,
                                       destroy=self.destroy_key.get())
            else:
                consume_disarm(match, self.attacker.id)
        if self.app.edit(consume, self.window):
            self.revision = self.app.revision
            self.attacker = self.app.match.unit(self.attacker.id)
            self.target = self.app.match.attack_target(self.target.id)
            self.disarm_stage = 'resolved'
            self.destroy_key.set('')
            self.app.announce('●  Saved · Disarm resolved; critical effects blocked for this attack')
        self.update_results()

    def failed(self, error):
        if self.disarm_stage == 'rolling':
            self.disarm_stage = 'pending'
        super().failed(error)
        self.refresh_notice()

    def apply_damage(self):
        if self.state != 'results' or self.applying or self.applied or self.target is None:
            return
        if self.app.revision != self.revision or self.stale:
            self.stale = True
            self.update_results()
            return
        if self.app.match.destroy_choices() and not self.destroy_key.get():
            self.error('Select the upgrade to destroy.')
            return
        if self.disarm_stage == 'pending':
            self.begin_disarm()
            return
        if self.disarm_stage == 'saving':
            self.finish_disarm()
            return
        if self.disarm_stage == 'rolling':
            return
        try:
            hits = len(disarm_hits(self.values, self.accuracy.get(), self.attacker.card.number))
            modifier = whole_number(self.damage_modifier.get(), 'Damage modifier', -99, 99)
        except ValueError as error:
            self.error(str(error))
            return
        if self.group:
            TargetReview(self)
            return
        escape = False
        if self.target is not GARRISON and self.target.can_escape:
            damage = preview_damage(self.target, hits, modifier, self.weapon_bonus(), self.destroy_key.get()).damage
            if damage > 0 and damage >= self.target.hp:
                escape = ask_emergency_escape(self.window, self.app, self.target)
                if escape is None:
                    return
        self.applying = True
        self.apply_button.state(['disabled'])
        outcome = []
        if not self.app.edit(lambda match: outcome.append(resolve_combat_attack(match,
                self.attacker.id, self.target.id, hits, timeline_cost=self.weapon.timeline, modifier=modifier,
                note=f'{self.attacker.label} / {self.weapon.name}', weapon_bonus=self.weapon_bonus(),
                escape_form=escape or None, destroy=self.destroy_key.get())), self.window):
            self.applying = False
            if self.window.winfo_exists():
                self.update_results()
            return
        self.applied = True
        self.cancel()
        defeated, result = outcome[0]
        if escape:
            self.app.announce('●  Emergency Escape · Zeong Head · −1 Energy · No VP awarded')
        elif defeated and self.target is GARRISON:
            self.app.announce('●  Saved · Enemy Garrison defeated · +2 VP')
            self.app.deployment.play_garrison(rescue=False, side=self.attacker.player, points=2)
        elif defeated:
            effect = 'Vengeful Echo · Zeong returned to Reserve' if self.target.is_zeong_head else f'{self.target.label} defeated'
            self.app.announce(f'●  Saved · {effect} · +{self.target.card.vp} VP')
            self.app.deployment.play_defeat()
        else:
            self.app.announce(f'●  Saved · {self.target.label} · {result.damage} HP damage'
                              + (' · Fracture consumed' if result.fracture_bonus else ''))


class TargetReview(TouchBody, Dialog):
    """One preview per enemy. Only Apply All commits the shared roll."""
    def __init__(self, tray):
        super().__init__(tray.window, 'Review Targets')
        self.tray = tray
        self.app = tray.app
        self.terrain, self.modifiers, self.labels = [], [], []
        panel = self.touch_body('Review Targets', height=380, width=850)
        ttk.Label(panel, text=f"{tray.weapon.name}   ·   TL paid {tray.weapon.timeline}   ·   Shared Accuracy {int(tray.accuracy.get()):+d}",
                  style='TouchScore.PanelMuted.TLabel').pack(anchor='w', pady=(0, 8))
        for uid, offset in zip(tray.group['targets'], tray.group['terrain']):
            target = self.app.match.attack_target(uid)
            frame = ttk.Frame(panel, style='Panel.TFrame', padding=10)
            frame.pack(fill='x', pady=4)
            ttk.Label(frame, text=target.label, style='TouchAction.Panel.FieldLabel.TLabel').pack(anchor='w')
            line = ttk.Frame(frame, style='PanelFill.TFrame')
            line.pack(fill='x', pady=6)
            for label, variables, value in [('Terrain ACC', self.terrain, offset), ('Damage', self.modifiers, 0)]:
                variable = tk.StringVar(self.window, str(value))
                variables.append(variable)
                ttk.Label(line, text=label, style='TouchScore.PanelMuted.TLabel').pack(side='left', padx=6)
                if variables is self.terrain and tray.disarmed_attack:
                    ttk.Label(line, text=f'{value:+d} (locked)', style='TouchScore.PanelMuted.TLabel').pack(side='left')
                else:
                    Stepper(line, variable, -99, 99).pack(side='left', padx=(0, 20))
            label = ttk.Label(frame, style='TouchScore.PanelMuted.TLabel', wraplength=740)
            label.pack(anchor='w')
            self.labels.append(label)
        self.confirm = self.buttons('Apply All', self.apply)
        for variable in self.terrain + self.modifiers:
            variable.trace_add('write', self.refresh)
        self.refresh()
        self.show((920, min(770, 255 + 155 * len(self.labels))))

    def inputs(self):
        return (self.tray.weapon, self.tray.accuracy.get(), [v.get() for v in self.terrain],
                [v.get() for v in self.modifiers])

    def refresh(self, *_):
        try:
            if self.tray.revision != self.app.revision:
                raise ValueError("Match changed. Reopen the attack.")
            rows = self.app.match.preview_targets(*self.inputs())
        except ValueError as error:
            for label in self.labels:
                label.configure(text=str(error))
            self.confirm.state(['disabled'])
            return None
        for label, row in zip(self.labels, rows):
            label.configure(text=row.summary)
        self.confirm.state(['!disabled'])
        return rows

    def apply(self):
        rows = self.refresh()
        if not rows:
            return
        escape = False
        for row in rows:
            if row.can_escape:
                escape = ask_emergency_escape(self.window, self.app, self.app.match.unit(row.target_id))
                if escape is None:
                    return
        args = self.inputs()
        if not self.app.edit(lambda m: m.resolve_targets(*args, escape_form=escape or None), self.window):
            return
        self.tray.applied = True
        self.cancel()
        self.tray.cancel()
        defeats = [row for row in rows if row.lethal and not (row.can_escape and escape)]
        message = f'●  {len(rows)} targets resolved · {len(defeats)} defeated'
        self.app.announce(message + (' · Emergency Escape' if escape else ''))
        if any(row.target_id for row in defeats):
            self.app.deployment.play_defeat()
        elif defeats:
            self.app.deployment.play_garrison(rescue=False, side=self.tray.attacker.player, points=2)
