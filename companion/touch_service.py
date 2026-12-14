"""Touch controls for the Service Bay workflow."""
import math
import tkinter as tk
from tkinter import ttk

from . import dialogs
from .theme import (AMBER, BORDER, DISABLED, DISABLED_WELL, FOCUS, INK,
                             KEY_FACE, PANEL, button_surface_layout, families,
                             surface_element)


def destination_positions(match, unit, phase, round_number):
    """Only occupied allied slots plus the destination's new last slot are valid."""
    tokens = match.tokens(unit.player, phase, round_number)
    others = [token for token in tokens if token.id != unit.id]
    last = len(others) + 1
    current = next((index + 1 for index, token in enumerate(tokens) if token.id == unit.id), last)
    display_count = max(5, sum(token.player == unit.player for token in match.units))
    return tuple(range(1, display_count + 1)), tuple(range(1, last + 1)), current


def choice_style(root):
    style = ttk.Style(root)
    name = 'TouchChoice.TRadiobutton'
    element = name + '.face'
    if element not in style.element_names():
        surface_element(root, style, element, KEY_FACE, '#788681', radius=4, depth=1,
                        states=(
                            (('disabled',), DISABLED_WELL, BORDER, 0),
                            (('selected', 'focus'), '#60452E', FOCUS, 0),
                            (('selected',), '#60452E', AMBER, 0),
                            (('focus',), KEY_FACE, FOCUS, 1),
                            (('active',), '#475557', '#A5B2AD', 1),
                        ))
        button_surface_layout(style, name, element)
    _, mono = families(root)
    style.configure(name, font=(mono, -18, 'bold'), foreground=INK, background=PANEL,
                    padding=2, width=0, anchor='center')
    style.map(name, background=[], foreground=[('disabled', DISABLED), ('selected', AMBER)])
    return name


class ChoiceRow(ttk.Frame):
    def __init__(self, parent, dialog, variable, values, *, enabled=None, extend=None, bay=False, padded=False, stretch=False):
        super().__init__(parent, style='PanelFill.TFrame', width=1, height=44)
        self.dialog, self.variable, self.extend = dialog, variable, extend
        self.bay, self.padded = bay, padded
        self.stretch = bay or stretch
        self.options = ()
        self.buttons, self.boxes = [], []
        self.allowed = set()
        self.columns = None
        self.grid_propagate(False)
        self.bind('<Configure>', self.arrange)
        self.set_values(values, enabled=enabled)

    def set_values(self, values, *, enabled=None):
        values = tuple(str(value) for value in values)
        self.allowed = set(str(value) for value in (enabled if enabled is not None else values))
        if values != self.options:
            for button in self.buttons:
                if button in self.dialog.inputs:
                    self.dialog.inputs.remove(button)
            for box in self.boxes:
                box.destroy()
            self.buttons, self.boxes, self.options = [], [], values
            for value in values:
                box = ttk.Frame(self, style='PanelFill.TFrame', width=44, height=44)
                box.pack_propagate(False)
                button = ttk.Radiobutton(box, text=value.zfill(2) if self.padded else value, value=value, variable=self.variable,
                                         style='Bay.TRadiobutton' if self.bay else choice_style(self.dialog.app.root))
                button.pack(fill='both', expand=True)
                self.boxes.append(box)
                self.buttons.append(button)
                self.dialog.inputs.append(button)
            if self.extend is not None:
                box = ttk.Frame(self, style='PanelFill.TFrame', width=44, height=44)
                box.pack_propagate(False)
                button = ttk.Button(box, text='+', style='Bay.TButton', command=self.extend)
                button.pack(fill='both', expand=True)
                self.boxes.append(box)
                self.buttons.append(button)
                self.dialog.inputs.append(button)
            if self.columns and self.stretch:
                for index in range(self.columns):
                    self.columnconfigure(index, weight=0, uniform='')
            self.columns = None
        self.refresh_enabled()
        self.arrange()

    def refresh_enabled(self):
        for index, button in enumerate(self.buttons):
            available = index >= len(self.options) or self.options[index] in self.allowed
            button.state(['!disabled'] if available and not self.dialog.read_only else ['disabled'])

    def state(self, statespec=None):
        result = super().state(statespec)
        if statespec and 'disabled' in statespec:
            for button in self.buttons:
                button.state(['disabled'])
        elif statespec and '!disabled' in statespec:
            self.refresh_enabled()
        return result

    def focus_set(self):
        for value, button in zip(self.options, self.buttons):
            if value == self.variable.get():
                button.focus_set()
                return
        super().focus_set()

    def arrange(self, _event=None):
        width = self.winfo_width()
        columns = min(len(self.boxes), max(1, (width + 4) // 48)) if width > 1 else min(10, len(self.boxes))
        if columns == self.columns:
            return
        if self.stretch:
            for index in range(max(columns, self.columns or 0)):
                self.columnconfigure(index, weight=int(index < columns), uniform='choices' if index < columns else '')
        self.columns = columns
        for index, box in enumerate(self.boxes):
            box.grid(sticky="ew", row=index // columns, column=index % columns, padx=(0, 4),
                     pady=(0, 4 if index + columns < len(self.boxes) else 0))
        self.configure(height=math.ceil(len(self.boxes) / columns) * 48 - 4)


class TouchUnitDialog(dialogs.UnitDialog):
    def __init__(self, app, unit):
        heading, _ = families(app.root)
        ttk.Style(app.root).configure('TouchBay.Quiet.TButton', font=(heading, -16, 'bold'), padding=(12, 6))
        super().__init__(app, unit)

    def buttons(self, text, command):
        buttons = []
        for title, action, kind in ((text, command, 'Primary'), ('Cancel', self.cancel, 'Quiet')):
            box = ttk.Frame(self.footer, style='RailFill.TFrame', width=152, height=48)
            box.pack(side='right', padx=(8, 0))
            box.pack_propagate(False)
            button = ttk.Button(box, text=title, style=f'TouchBay.{kind}.TButton', command=action)
            button.pack(fill='both', expand=True)
            buttons.append(button)
        return buttons[0]
