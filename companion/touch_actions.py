"""Touch layouts for unit actions and dice, preserving shared game workflows."""
import tkinter as tk
from tkinter import ttk
from . import dialogs, dice_dialog, overlay
from .attacks import MAX_DICE
from .match import GARRISON
from .theme import AMBER, PANEL, families
from .touch_service import choice_style
from .touch_scores import TouchLineup, TouchScoreDialog


def touch_styles(root):
    heading, mono = families(root)
    style = ttk.Style(root)
    choice = choice_style(root)
    for name in ('TouchActionChoice.TRadiobutton', 'TouchScoreUnit.TRadiobutton'):
        style.layout(name, style.layout(choice))
        style.configure(name, font=(heading, -16, 'bold'), foreground='#F2EDE0', padding=8,
                        anchor='center', width=0, wraplength=180)
        style.map(name, foreground=[('selected', '#FFB762')])
    style.configure('TouchScore.PanelMuted.TLabel', font=(heading, -15))
    style.configure('TouchAction.Panel.FieldLabel.TLabel', font=(mono, -13))
    style.configure('TouchAction.TEntry', font=(mono, -22), padding=(8, 8))
    style.configure('TouchBayStep.TButton', font=(mono, -24, 'bold'), padding=0)
    for kind in ('Primary', 'Quiet'):
        style.configure(f'TouchBay.{kind}.TButton', font=(heading, -16, 'bold'), padding=(12, 6))
        style.configure(f'TouchTray.{kind}.TButton', font=(heading, -16, 'bold'), padding=(14, 12), width=14)


class Stepper(ttk.Frame):
    """48px tap controls retain direct text entry and existing range validation."""
    def __init__(self, parent, variable, minimum, maximum, *, quick=False):
        super().__init__(parent, style='PanelFill.TFrame')
        self.variable, self.minimum, self.maximum = variable, minimum, maximum
        self.buttons = []
        for delta in ((-5, -1) if quick else (-1,)):
            self.add_button(delta)
        self.entry = ttk.Entry(self, textvariable=variable, width=5, justify='center',
                               font=(families(parent)[1], -22, 'bold'), style='TouchAction.TEntry')
        self.entry.pack(side='left', fill='y', padx=6)
        dialogs.touch_keyboard(self.entry, 'Enter Number', numeric=True)
        for delta in ((1, 5) if quick else (1,)):
            self.add_button(delta)
        self.trace = variable.trace_add('write', self.refresh)
        self.bind('<Destroy>', self.cleanup)
        self.refresh()

    def add_button(self, delta):
        box = ttk.Frame(self, style='PanelFill.TFrame', width=54, height=48)
        box.pack(side='left', padx=3)
        box.pack_propagate(False)
        button = ttk.Button(box, text=f'{delta:+d}', style='TouchBayStep.TButton', command=lambda: self.adjust(delta))
        button.pack(fill='both', expand=True)
        self.buttons.append((delta, button))

    def adjust(self, delta):
        try:
            value = int(self.variable.get().strip() or '0')
        except ValueError:
            self.entry.focus_set()
            self.entry.selection_range(0, 'end')
            return
        self.variable.set(str(max(self.minimum, min(self.maximum, value+delta))))

    def refresh(self, *_args):
        try:
            value = int(self.variable.get())
        except ValueError:
            value = None
        for delta, button in self.buttons:
            available = value is None or (value > self.minimum if delta < 0 else value < self.maximum)
            button.state(['!disabled'] if available else ['disabled'])

    def cleanup(self, event):
        if event.widget is self:
            self.variable.trace_remove('write', self.trace)


class TouchBody:
    buttons = dialogs.Dialog.buttons
    reveal_focus = TouchScoreDialog.reveal_focus

    def touch_body(self, title, *, height=560, width=900):
        shell = ttk.Frame(self.body, style='Panel.TFrame', padding=10)
        shell.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(shell, background=PANEL, highlightthickness=0, width=width, height=height)
        scroll = ttk.Scrollbar(shell, command=self.canvas.yview)
        scroll.pack(side='right', fill='y')
        self.canvas.pack(fill='both', expand=True)
        self.canvas.configure(yscrollcommand=scroll.set)
        panel = ttk.Frame(self.canvas, style='PanelFill.TFrame', padding=8)
        mount = self.canvas.create_window(0, 0, anchor='nw', window=panel)
        self.canvas.bind('<Configure>', lambda e: self.canvas.itemconfigure(mount, width=e.width))
        panel.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.window.bind('<MouseWheel>', lambda e: self.canvas.yview_scroll(-int(e.delta/120), 'units'))
        self.window.bind('<FocusIn>', self.reveal_focus, add='+')
        return panel


class TouchTimelineAction(TouchBody, dialogs.TimelineActionDialog):
    def __init__(self, app, player, action):
        dialogs.Dialog.__init__(self, app.root, action)
        touch_styles(app.root)
        self.app = app
        hint, apply, result = self.ACTIONS[action]
        units = [unit for unit in app.match.units if unit.player == player and unit.operational]
        panel = self.touch_body(action, height=330)
        self.header.set_player(player, app.match.players[player])
        overlay.section(panel, 1, 'Choose acting unit')
        self.choice = TouchLineup(panel, app)
        self.choice.set_options([(unit, None) for unit in units])
        self.choice.pack(fill='x', pady=(0, 14))
        dialogs.preselect_unit(self.choice, units, app.match.preferred_actor(player, app.selected_id))
        ttk.Label(panel, text=hint if units else 'This player has no deployed units.',
                  style='TouchScore.PanelMuted.TLabel', wraplength=850).pack(fill='x')

        def record():
            index = self.choice.current()
            if index >= 0:
                unit = units[index]
                if app.edit(lambda draft: apply(draft, unit.id), self.window):
                    app.announce(f'●  Saved · {unit.label} {result}')
                    self.window.destroy()
                    if action == 'Energize':
                        app.deployment.play_energize(side=unit.player)
                    elif action == 'Dash':
                        app.deployment.play_dash(side=unit.player)
        self.confirm = self.buttons(action, record)
        ttk.Label(self.footer, text=f'{len(units)} deployed', style='OverlaySummary.TLabel').pack(side='left', padx=10)
        if self.choice.current() < 0:
            self.confirm.state(['disabled'])
        self.choice.bind('<<UnitSelected>>', lambda e: self.confirm.state(['!disabled']))
        self.initial_focus = self.choice if units else None
        self.show((980, 500))


class AttackLineup(TouchLineup):
    """The selected weapon controls how many portrait buttons can stay lit."""
    def __init__(self, parent, app, actor):
        super().__init__(parent, app)
        self.actor = actor
        self.saturated = bool(actor and app.match.command_used(actor.id, "Saturated Fire"))
        self.selected = []
        self.limit = 1
        self.on_change = None
        self.flags = []
        self.terrain = {}
        self.offsets = ttk.Frame(self, style='PanelFill.TFrame')
        self.offsets.pack(fill='x')

    def set_options(self, options):
        super().set_options(options)
        for index, button in enumerate(self.buttons):
            flag = tk.IntVar(self, 0)
            self.flags.append(flag)
            button.configure(variable=flag, value=1)
            self.terrain[index] = tk.StringVar(self, '0')

    def set_weapon(self, weapon):
        self.limit = weapon.target_limit
        if self.limit == 2 and not self.actor.energy and not self.saturated:
            self.limit = 1
        self.selected = self.selected[:self.limit]
        self.refresh_selection()

    def current(self, index=None):
        if index is None:
            return self.index
        self.selected = [index] if 0 <= index < len(self.options) else []
        self.refresh_selection()

    def choose(self, index):
        if not 0 <= index < len(self.options):
            return 'break'
        if self.limit == 1:
            self.selected = [index]
        elif index in self.selected:
            self.selected.remove(index)
        elif len(self.selected) < self.limit:
            self.selected.append(index)
        self.refresh_selection()
        return 'break'

    def refresh_selection(self):
        self.index = self.selected[0] if self.selected else -1
        for i, flag in enumerate(self.flags):
            flag.set(int(i in self.selected))
            full = self.limit > 1 and len(self.selected) >= self.limit and i not in self.selected
            self.buttons[i].state(['disabled'] if full else ['!disabled'])
        if self.limit == 1:
            super().current(self.index)
        else:
            text = f"{len(self.selected)} selected · Tap a portrait again to remove it."
            if self.actor is not None and self.limit == 2 and len(self.selected) == 2:
                text = "2 selected · Saturated Fire active." if self.saturated else "2 selected · Saturated Fire will spend 1 Energy."
            self.detail.configure(text=text)
        for child in self.offsets.winfo_children():
            child.destroy()
        if self.actor is not None and len(self.selected) > 1 and 'Disarm' in self.actor.statuses:
            for i in self.selected:
                line = ttk.Frame(self.offsets, style='PanelFill.TFrame')
                line.pack(fill='x', pady=2)
                ttk.Label(line, text=f'{self.options[i][0].label} · Terrain Accuracy',
                          style='TouchScore.PanelMuted.TLabel').pack(side='left')
                Stepper(line, self.terrain[i], -99, 99).pack(side='right')
        if self.on_change:
            self.on_change()


class TouchDicePrompt(TouchBody, dice_dialog.DicePrompt):
    def __init__(self, parent, *, unit=None, profiles=(), selected=None, app=None):
        dialogs.Dialog.__init__(self, parent, 'Attack Roll' if unit else 'Roll D10s')
        touch_styles(parent._root())
        self.unit, self.profiles, self.app = unit, profiles, app
        self.revision = app.revision if app is not None else None
        self.targets = []
        self.strength = tk.StringVar(self.window, '0' if unit else '1')
        self.accuracy = tk.StringVar(self.window, str((selected or profiles[0]).accuracy if profiles else 0))
        self.pool = tk.StringVar(self.window)
        self.challenges = {}
        self.challenge_ids = None
        self.use_status = tk.BooleanVar(self.window, False)
        self.status_target = None
        self.status_command = app.match.status_command(unit.id) if unit and app else None
        self.weapon_index = tk.IntVar(self.window, profiles.index(selected) if selected else 0)
        panel = self.touch_body('Attack Roll' if unit else 'Roll D10s', height=560 if unit else 220, width=900 if unit else 560)
        modifiers = panel
        if unit:
            if app is not None:
                self.header.set_player(unit.player, app.match.players[unit.player])
            deck = ttk.Frame(panel, style='PanelFill.TFrame')
            deck.pack(fill='x', pady=(0, 12))
            deck.columnconfigure((0, 1), weight=1, uniform='roll')
            loadout = ttk.Frame(deck, style='Panel.TFrame', padding=10)
            modifiers = ttk.Frame(deck, style='Panel.TFrame', padding=10)
            loadout.grid(row=0, column=0, sticky='nsew', padx=(0, 4))
            modifiers.grid(row=0, column=1, sticky='nsew', padx=(4, 0))

            def arrange(event):
                narrow = event.width < 850
                loadout.grid_configure(columnspan=2 if narrow else 1)
                modifiers.grid_configure(row=int(narrow), column=int(not narrow), columnspan=2 if narrow else 1)

            deck.bind('<Configure>', arrange)
            overlay.section(loadout, 1, f'{unit.label}   ·   Weapon')
            weapons = ttk.Frame(loadout, style='PanelFill.TFrame')
            weapons.pack(fill='x', pady=(6, 10))
            weapons.columnconfigure((0, 1), weight=1, uniform='weapons')
            for index, profile in enumerate(profiles):
                box = ttk.Frame(weapons, style='PanelFill.TFrame', height=56, width=1)
                box.grid(row=index//2, column=index%2, sticky='ew', padx=4, pady=3)
                box.pack_propagate(False)
                weapon_button = ttk.Radiobutton(box, text=profile.name, variable=self.weapon_index, value=index,
                    style='TouchActionChoice.TRadiobutton', command=self.update_pool)
                weapon_button.pack(fill='both', expand=True)
                if index == 0:
                    self.initial_focus = weapon_button
            self.printed = ttk.Label(loadout, wraplength=395, style='TouchScore.PanelMuted.TLabel')
            self.printed.pack(anchor='w', pady=(0, 12))
            self.modifier_controls(loadout, style='TouchActionChoice.TRadiobutton',
                                   label='TouchScore.PanelMuted.TLabel').pack(fill='x')
            for line, prompt, _ in self.conditions:
                for widget in line.winfo_children():
                    widget.pack_forget()
                prompt.configure(wraplength=380)
                prompt.pack(fill='x', pady=(0, 5))
                for option in line.winfo_children()[1:]:
                    option.pack(side='left', expand=True, fill='x', padx=3, ipady=5)
            if self.status_command:
                ttk.Style(self.window).configure('Command.TCheckbutton', font=(families(self.window)[0], -15, 'bold'),
                                                  background=PANEL, foreground=AMBER, padding=6)
                self.status_button = ttk.Checkbutton(loadout, text=self.status_command.name + " · 1 Energy",
                    variable=self.use_status, command=self.update_pool, style='Command.TCheckbutton')
                self.status_button.pack(fill='x', pady=5)
                ttk.Label(loadout, text=self.status_command.effect, wraplength=360,
                          style='TouchScore.PanelMuted.TLabel').pack(anchor='w')
            self.upgrades = tk.StringVar(self.window, str(unit.strength))
        overlay.section(modifiers, 2 if unit else 1, 'Modifiers' if unit else 'Dice pool')
        fields = ttk.Frame(modifiers, style='PanelFill.TFrame')
        fields.pack(fill='x', pady=(0, 12))
        fields.columnconfigure(0, weight=1)
        self.steppers = {}
        rows = [('STRENGTH UPGRADES', self.upgrades, 0, max(MAX_DICE, unit.strength)),
                ('OTHER STRENGTH MODIFIER', self.strength, -MAX_DICE, MAX_DICE),
                ('ACCURACY MODIFIER', self.accuracy, -99, 99)] if unit else [('NUMBER OF DICE', self.strength, 1, MAX_DICE)]
        for row, (label, variable, minimum, maximum) in enumerate(rows):
            ttk.Label(fields, text=label, wraplength=158, style='TouchAction.Panel.FieldLabel.TLabel').grid(row=row, column=0, sticky='w', padx=(0, 12), pady=6)
            stepper = Stepper(fields, variable, minimum, maximum, quick=not unit)
            stepper.grid(row=row, column=1, sticky='e', pady=6)
            self.steppers[label] = stepper
        if unit:
            self.upgrades.trace_add('write', self.update_pool)
            self.target_hint = ttk.Label(panel, text='',
                      style='TouchScore.PanelMuted.TLabel', wraplength=850)
            self.target_hint.pack(fill='x', pady=(0, 12))
        if unit and app is not None:
            self.targets = [target for target in app.match.units if target.operational and target.player != unit.player]
            overlay.section(panel, 3, 'Choose targets')
            self.targets.append(GARRISON)
            self.target_choice = AttackLineup(panel, app, unit)
            self.target_choice.set_options([(target, None) for target in self.targets])
            self.target_choice.pack(fill='x', pady=(6, 10))
            if len(self.targets) <= 2:
                self.target_choice.current(0)
            self.challenge_panel = ttk.Frame(panel, style='PanelFill.TFrame')
            self.challenge_panel.pack(fill='x')
            self.target_choice.on_change = self.update_pool
            ttk.Label(panel, text='Undo restores the whole attack, including Timeline and Energy costs.',
                      style='TouchScore.PanelMuted.TLabel', wraplength=850).pack(fill='x')
        self.initial_focus = self.initial_focus or next(iter(self.steppers.values())).entry
        self.roll_button = self.buttons('Declare & Roll' if unit else 'Roll Dice', self.roll)
        self.add_entrenched_button()
        self.extra_button = ttk.Button(self.footer, style='Overlay.TButton', command=lambda: self.roll(extra=True))
        self.pool_label = ttk.Label(self.footer, textvariable=self.pool, style='OverlaySummary.TLabel', wraplength=430)
        self.pool_label.pack(side='left', padx=10)
        if unit and app is not None and not self.targets:
            self.roll_button.state(['disabled'])
        self.window.bind('<Return>', lambda e: self.roll())
        self.strength.trace_add('write', self.update_pool)
        if unit:
            self.weapon_index.trace_add('write', self.weapon_changed)
            self.weapon_changed()
        else:
            self.update_pool()
        self.show((1000, 940 if len(self.targets) > 3 else 820) if unit else (650, 400))

    def weapon_changed(self, *_):
        super().weapon_changed()
        if self.app is not None:
            self.target_choice.set_weapon(self.attack())

    def options(self, *, entrenched=False):
        options = super().options(entrenched=entrenched)
        if self.challenges:
            options["challenges"] = list(self.challenges.items())
        if self.use_status.get():
            options['use_status'] = True
        return options

    def refresh_challenges(self):
        ids, _ = self.selected_targets()
        if self.challenge_ids == ids:
            return
        self.challenge_ids = ids
        self.challenges.clear()
        for child in self.challenge_panel.winfo_children():
            child.destroy()
        choices = self.app.match.challenge_choices(self.unit.id, ids)
        if not choices:
            return
        ttk.Label(self.challenge_panel, style="TouchScore.PanelMuted.TLabel", wraplength=800,
                  text="Challenge · Choose a legal swap within Range 2 and sight. Check terrain for the new defender.").pack(anchor="w")
        self.swap_buttons = {}
        for ally, gm, label in choices:
            flag = tk.BooleanVar(self.window)
            self.swap_buttons[ally, gm] = flag
            ttk.Checkbutton(self.challenge_panel, text=label, variable=flag, style="Command.TCheckbutton",
                            command=lambda a=ally, g=gm: self.toggle_swap(a, g)).pack(fill="x", ipady=4)

    def toggle_swap(self, ally, gm):
        self.challenges = {a: g for a, g in self.challenges.items() if a != ally and g != gm}
        if self.swap_buttons[ally, gm].get():
            self.challenges[ally] = gm
        for (a, g), flag in self.swap_buttons.items():
            flag.set(self.challenges.get(a) == g)
        self.update_pool()

    def update_pool(self, *_):
        if self.unit and self.app and self.revision == self.app.revision:
            self.refresh_challenges()
        if self.status_command:
            index = self.target_choice.current()
            target = self.targets[index] if index >= 0 else None
            if target is not self.status_target:
                self.use_status.set(False)
                self.status_target = target
            valid = (target is not None and target is not GARRISON and self.unit.energy
                     and self.status_command.status not in target.statuses)
            self.status_button.state(['!disabled'] if valid else ['disabled'])
        super().update_pool()
        if not self.unit:
            return
        weapon = self.attack()
        extra = self.app.match.extra_attack(self.unit.id, weapon.name) if self.app else ""
        if not weapon.objective_check:
            self.roll_button.configure(text=f'Roll · TL {weapon.timeline}' if extra else 'Declare & Roll')
        if extra:
            self.extra_button.configure(text=extra)
            self.extra_button.pack(side='right', before=self.pool_label, padx=(8, 0), ipadx=6, ipady=3)
        else:
            self.extra_button.pack_forget()
        hint = weapon.targeting_hint
        if (self.long_range or self.spend.get()) and weapon.energy_option == "long_range":
            hint = "Long Range Assault · Choose one enemy within Range 7. Ignore line of sight."
        if weapon.target_mode == "saturated" and self.app and self.app.match.command_used(self.unit.id, "Saturated Fire"):
            hint = "Saturated Fire active · Include a second enemy within Range 3."
        elif weapon.target_mode == "saturated" and not self.unit.energy:
            hint = "Saturated Fire unavailable · A second target requires 1 Energy."
        self.target_hint.configure(text=hint)

    def selected_targets(self):
        lineup = self.target_choice
        ids = [self.targets[i].id for i in lineup.selected]
        offsets = [lineup.terrain[i].get() for i in lineup.selected] if len(ids) > 1 else None
        return ids, offsets

    def create_tray(self, *args, **kwargs):
        from .status_rules import StatusDiceTray
        return StatusDiceTray(*args, **kwargs)

    def attack(self):
        return self.profiles[self.weapon_index.get()] if self.unit else None


class TouchDiceTray(dice_dialog.DiceTray):
    def __init__(self, parent, *args, **kwargs):
        touch_styles(parent._root())
        super().__init__(parent, *args, **kwargs)
        for button, kind in ((self.close_button, 'Quiet'), (self.reroll_button, 'Primary'), (self.apply_button, 'Primary')):
            if button is not None:
                button.configure(style=f'TouchTray.{kind}.TButton')
        def replace_spinners(widget):
            for child in widget.winfo_children():
                if isinstance(child, ttk.Spinbox):
                    variable = self.accuracy if str(child.cget('textvariable')) == str(self.accuracy) else self.damage_modifier
                    info = child.pack_info()
                    child.destroy()
                    Stepper(widget, variable, -99, 99).pack(**info)
                else:
                    replace_spinners(child)
        replace_spinners(self.body)
        replace_spinners(self.controls)
