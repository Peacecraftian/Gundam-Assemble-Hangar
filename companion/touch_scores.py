"""Touch-friendly scoring presentation with shared scoring transactions."""
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageDraw, ImageFont, ImageTk
from . import dialogs, overlay
from .match import GARRISON
from .artwork import objective_art, timeline_portrait
from .theme import AMBER, CELL, DISPLAY_FONT, PANEL, SIDES, families
from .touch_service import ChoiceRow, choice_style


def portrait_tile(master, unit, system):
    """Keep the check, painted slot and portrait on the same radio hit target."""
    size = (238, 94)
    if unit is GARRISON:
        art = Image.new('RGB', size, CELL)
        draw = ImageDraw.Draw(art)
        for x in (89, 110, 131):
            draw.rectangle((x, 27, x+17, 44), fill='#A29B8E')
        draw.rectangle((89, 43, 148, 69), fill='#A29B8E')
        draw.rectangle((112, 53, 125, 69), fill=CELL)
    else:
        source = timeline_portrait(system.image if system else unit.card.image, size, 0)
        art = source.convert('RGB') if source else Image.new('RGB', size, CELL)
        draw = ImageDraw.Draw(art)
        draw.rounded_rectangle((4, 4, 62, 29), radius=3, fill=SIDES[unit.player])
        draw.text((33, 16), f'P{unit.player+1}  {unit.slot:02d}', anchor='mm',
                  font=ImageFont.truetype(str(DISPLAY_FONT), 15), fill=CELL)
    draw.rounded_rectangle((207, 5, 232, 30), radius=4, fill=CELL, outline='#66706E')
    normal = ImageTk.PhotoImage(art, master=master)
    draw.rounded_rectangle((207, 5, 232, 30), radius=4, fill=AMBER)
    draw.line((213, 17, 218, 22, 227, 12), fill=CELL, width=3)
    return normal, ImageTk.PhotoImage(art, master=master)


class TouchLineup(ttk.Frame):
    """Wrapping portrait buttons, including duplicate slots and deployed RWS."""
    def __init__(self, parent, app):
        super().__init__(parent, style='PanelFill.TFrame')
        self.app, self.options, self.index = app, [], -1
        self.value = tk.IntVar(self, -1)
        self.tiles = ttk.Frame(self, style='PanelFill.TFrame')
        self.tiles.pack(fill='x')
        self.detail = ttk.Label(self, style='TouchScore.PanelMuted.TLabel', wraplength=850)
        self.detail.pack(fill='x', pady=(6, 0))
        self.buttons, self.photos = [], []
        self.bind('<Configure>', self.arrange)
        self.bind('<Left>', lambda e: self.choose(max(0, self.index - 1)))
        self.bind('<Right>', lambda e: self.choose(min(len(self.options)-1, self.index + 1)))

    def set_options(self, options):
        self.options = list(options)
        for child in self.tiles.winfo_children():
            child.destroy()
        self.buttons, self.photos = [], []
        for index, (unit, system) in enumerate(self.options):
            normal, checked = portrait_tile(self, unit, system)
            self.photos.extend((normal, checked))
            if unit is GARRISON:
                caption = 'Enemy Garrison\n1 HP · 2 VP'
            elif system:
                caption = f'{system.name}\nRWS · HP {unit.remote_weapon_hp[system.number]}'
            else:
                caption = f'{unit.card.name}\nHP {unit.hp}/{unit.card.hp}   ·   Energy {unit.energy}'
            button = ttk.Radiobutton(self.tiles, image=(normal, 'selected', checked), compound='top',
                text=caption,
                variable=self.value, value=index, style='TouchScoreUnit.TRadiobutton',
                command=lambda i=index: self.choose(i))
            button.bind('<Left>', lambda e: self.choose(max(0, self.index-1)))
            button.bind('<Right>', lambda e: self.choose(min(len(self.options)-1, self.index+1)))
            self.buttons.append(button)
        self.current(-1)
        self.arrange()

    def arrange(self, _event=None):
        columns = 3 if self.winfo_width() >= 800 else 2 if self.winfo_width() >= 500 else 1
        for col in range(3):
            self.tiles.columnconfigure(col, weight=1 if col < columns else 0, uniform='targets' if col < columns else '')
        for i, button in enumerate(self.buttons):
            button.grid(row=i//columns, column=i%columns, sticky='nsew', padx=4, pady=4)
        self.detail.configure(wraplength=max(250, self.winfo_width()-8))

    def current(self, index=None):
        if index is None:
            return self.index
        self.index = index if 0 <= index < len(self.options) else -1
        self.value.set(self.index)
        if self.index >= 0:
            unit, system = self.options[self.index]
            if unit is GARRISON:
                self.detail.configure(text='Choose the enemy Garrison on the tabletop.')
                return
            hp = unit.remote_weapon_hp[system.number] if system else unit.hp
            self.detail.configure(text=f'{unit.label} · {system.name if system else unit.card.number} · HP {hp}'
                                  + ('' if system else f' · Shields {unit.shield_active}'))
        else:
            self.detail.configure(text='Tap a unit to select it.' if self.options else 'No eligible deployed units.')

    def choose(self, index):
        if 0 <= index < len(self.options):
            self.current(index)
            self.event_generate('<<UnitSelected>>')
        return 'break'

    def focus_set(self):
        if self.buttons:
            self.buttons[max(0, self.index)].focus_set()


class TouchScoreDialog(dialogs.ScoreDialog):
    def __init__(self, app, player, *, reason=dialogs.UNIT_DEFEAT):
        dialogs.Dialog.__init__(self, app.root, 'Record Victory Points')
        self.app, self.player = app, player
        self.inputs, self.read_only = [], app.match.winner is not None
        self.deployed_units = [[u for u in app.match.units if u.operational and u.player == side] for side in range(2)]
        self.target_options, self.remote_choices = [], []
        self.phase = tk.StringVar(self.window, str(app.match.phase))
        self.points, self.note = tk.StringVar(self.window), tk.StringVar(self.window)
        self.reason = tk.StringVar(self.window, reason)
        self.objective_photo = app.photos.get(objective_art, player)
        heading, mono = families(app.root)
        style = ttk.Style(app.root)
        choice = choice_style(app.root)
        for name, size in [('TouchScoreReason.TRadiobutton', 15), ('TouchScoreUnit.TRadiobutton', 16)]:
            style.layout(name, style.layout(choice))
            style.configure(name, font=(heading, -size, 'bold'), foreground='#F2EDE0', padding=8,
                            anchor='center', width=0, wraplength=170 if 'Reason' in name else 180)
            style.map(name, foreground=[('selected', '#FFB762')])
        style.configure('TouchScore.PanelMuted.TLabel', font=(heading, -15))
        style.configure('TouchScore.Panel.FieldLabel.TLabel', font=(mono, -13))
        style.configure('TouchScore.TEntry', font=(mono, -22), padding=(10, 10))
        style.configure('TouchScore.Panel.TCheckbutton', font=(heading, -16), padding=(12, 14))
        style.configure('TouchBayStep.TButton', font=(mono, -26, 'bold'), padding=0)
        for kind in ('Primary', 'Quiet'):
            style.configure(f'TouchBay.{kind}.TButton', font=(heading, -16, 'bold'), padding=(12, 6))

        self.header.set_player(player, app.match.players[player])
        shell = ttk.Frame(self.body, style='Panel.TFrame', padding=10)
        shell.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(shell, background=PANEL, highlightthickness=0, width=900, height=400)
        scroll = ttk.Scrollbar(shell, command=self.canvas.yview)
        scroll.pack(side='right', fill='y')
        self.canvas.pack(fill='both', expand=True)
        self.canvas.configure(yscrollcommand=scroll.set)
        panel = ttk.Frame(self.canvas, style='PanelFill.TFrame', padding=6)
        mount = self.canvas.create_window(0, 0, anchor='nw', window=panel)
        self.canvas.bind('<Configure>', lambda e: self.canvas.itemconfigure(mount, width=e.width))
        panel.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.window.bind('<MouseWheel>', lambda e: self.canvas.yview_scroll(-int(e.delta/120), 'units'))
        self.window.bind('<FocusIn>', self.reveal_focus, add='+')
        self.reason_label = overlay.section(panel, 1, 'Scoring action')
        reasons = ttk.Frame(panel, style='PanelFill.TFrame')
        reasons.pack(fill='x', pady=(0, 12))
        reasons.columnconfigure(tuple(range(5)), weight=1, uniform='reason')
        for col, (key, label) in enumerate(self.REASON_LABELS.items()):
            box = ttk.Frame(reasons, style='PanelFill.TFrame', height=48, width=1)
            box.grid(row=0, column=col, sticky='ew', padx=3)
            box.pack_propagate(False)
            ttk.Radiobutton(box, text='Adjust VP' if key == self.ADJUST_VP else label,
                variable=self.reason, value=key, style='TouchScoreReason.TRadiobutton', command=self.update_reason).pack(fill='both', expand=True)
        fields = ttk.Frame(panel, style='PanelFill.TFrame')
        fields.pack(fill='x')
        fields.columnconfigure(0, weight=1)
        self.target_label = ttk.Label(fields, style='OverlayHeading.TLabel')
        self.target_label.grid(row=0, column=0, sticky='w')
        self.targets = TouchLineup(fields, app)
        self.targets.grid(row=1, column=0, sticky='ew', pady=(0, 4))
        self.maneuver = tk.BooleanVar(self.window, False)
        self.maneuver_button = ttk.Checkbutton(fields, variable=self.maneuver, command=self.preview,
            text='Rescue Maneuver · 1 Energy · TL 0 · Check Range 3 and line of sight',
            style='TouchScore.Panel.TCheckbutton')
        self.maneuver_button.grid(row=3, column=0, sticky='ew', pady=(0, 6), ipady=5)
        self.unpaid_tl = tk.StringVar(self.window, '0')
        self.remote_defeat = ttk.Frame(fields, style='PanelFill.TFrame')
        self.remote_defeat.grid(row=2, column=0, sticky='ew')
        split = ttk.Frame(panel, style='PanelFill.TFrame')
        split.pack(fill='x', pady=(4, 10))
        split.columnconfigure((0, 1), weight=1, uniform='score')
        left = ttk.Frame(split, style='Panel.TFrame', padding=10)
        left.grid(row=0, column=0, sticky='nsew', padx=(0, 5))
        right = ttk.Frame(split, style='Panel.TFrame', padding=10)
        right.grid(row=0, column=1, sticky='nsew', padx=(5, 0))
        overlay.section(left, 2, 'Scoring phase')
        ChoiceRow(left, self, self.phase, range(1, app.match.phases+1), stretch=True).pack(fill='x')
        self.cost_row = ttk.Frame(left, style='PanelFill.TFrame')
        ttk.Label(self.cost_row, text='Unpaid TL\n0 if already paid', style='TouchScore.PanelMuted.TLabel').pack(side='left')
        from .touch_actions import Stepper
        Stepper(self.cost_row, self.unpaid_tl, 0, 99).pack(side='right')
        self.points_label = overlay.section(right, 3, 'Score preview')
        projection = ttk.Frame(right, style='PanelFill.TFrame')
        projection.pack(expand=True)
        for col, label in ((0, 'CURRENT'), (2, 'NEW TOTAL')):
            ttk.Label(projection, text=label, style='TouchScore.Panel.FieldLabel.TLabel').grid(row=0, column=col)
        current = tk.Label(projection, background=PANEL, borderwidth=0)
        current.grid(row=1, column=0)
        self.total = app.match.total(player)
        overlay.score(current, self.total, player)
        self.delta = tk.Label(projection, font=(heading, -17, 'bold'), fg=AMBER, bg=PANEL)
        self.delta.grid(row=1, column=1, padx=10)
        self.projected = tk.Label(projection, background=PANEL, borderwidth=0)
        self.projected.grid(row=1, column=2)
        self.amount = amount = ttk.Frame(left, style='PanelFill.TFrame')
        for column, delta in ((0, -5), (1, -1), (3, 1), (4, 5)):
            box = ttk.Frame(amount, style='PanelFill.TFrame', width=55, height=52)
            box.grid(row=0, column=column, padx=4)
            box.pack_propagate(False)
            button = ttk.Button(box, text=f'{delta:+d}', style='TouchBayStep.TButton', command=lambda d=delta: self.adjust_points(d))
            button.pack(fill='both', expand=True)
        self.points_field = ttk.Entry(amount, textvariable=self.points, width=6, justify='center', style='TouchScore.TEntry', font=(mono, -24, 'bold'))
        self.points_field.grid(row=0, column=2, sticky='ns', padx=8)
        dialogs.touch_keyboard(self.points_field, 'Victory Points', numeric=True)
        ttk.Label(panel, text='NOTE (OPTIONAL)', style='TouchScore.Panel.FieldLabel.TLabel').pack(anchor='w', pady=(0, 6))
        notes = ttk.Entry(panel, textvariable=self.note, style='TouchScore.TEntry', font=(heading, -18))
        notes.pack(fill='x')
        dialogs.touch_keyboard(notes, 'Scoring Note')
        self.hint = ttk.Label(panel, style='TouchScore.PanelMuted.TLabel', wraplength=850)
        self.hint.pack(fill='x', pady=(4, 0))
        self.targets.bind('<<UnitSelected>>', self.set_target_points)
        self.record_button = self.buttons('Record VP', self.record)
        self.reward_button = ttk.Button(self.footer, style='Overlay.TButton', command=lambda: self.record(reward=True))
        self.summary = ttk.Label(self.footer, style='OverlaySummary.TLabel', wraplength=505)
        self.summary.pack(side='left', padx=10)
        for field in (self.points, self.phase, self.unpaid_tl):
            field.trace_add('write', self.preview)
        self.update_reason()
        self.show((980, self.preferred_height()))

    def preferred_height(self):
        return 870 if self.selected_reason() in self.UNIT_ACTIONS else 640

    def preview(self, *_):
        try:
            points = int(self.points.get())
        except ValueError:
            points = None
        unit, system = self.selected_target()
        if self.reason.get() in self.UNIT_ACTIONS and unit is None:
            points = None
        delta = f'{points:+d} VP' if points is not None else '—'
        self.delta.configure(text=f'{delta}\n→' if len(delta) < 11 else '→')
        overlay.score(self.projected, self.total + points if points is not None else '--', self.player)
        action = self.REASON_LABELS[self.reason.get()]
        if unit:
            action = system.name if system else unit.card.name
        info = f'Phase {self.phase.get()}'
        if self.reason.get() == dialogs.GARRISON_DEFEAT:
            info += f'   ·   {self.unpaid_tl.get()} TL unpaid'
        if self.reason.get() == dialogs.GARRISON_RESCUE and unit:
            self.record_button.configure(text='Record Maneuver' if self.maneuver.get() else 'Record Rescue')
            if self.maneuver.get():
                info = '1 Energy · TL 0'
                self.hint.configure(text='Rescue an allied Garrison within Range 3 and line of sight. No Timeline cost.')
            else:
                info += ' · 2 TL'
                self.hint.configure(text='Rescue an adjacent allied Garrison for 2 TL.')
        self.summary.configure(text=f'{action}   ·   {info}   ·   {delta}')

    def record(self, *, reward=False):
        super().record(reward=reward, maneuver=self.maneuver.get())

    def selected_reason(self):
        return self.reason.get()

    def update_reason(self, _event=None):
        super().update_reason()
        reason = self.selected_reason()
        if reason == dialogs.GARRISON_DEFEAT:
            self.cost_row.pack(fill='x', pady=(10, 0))
        else:
            self.cost_row.pack_forget()
        editable = reason not in self.UNIT_ACTIONS
        self.points_label.configure(text='Score preview')
        if editable:
            self.amount.pack(pady=(12, 0))
            self.points.set('0')
        else:
            self.amount.pack_forget()
        title = 'Record Victory Points' if editable else self.REASON_LABELS[reason]
        self.header.title = 'Garrison Defeat' if reason == dialogs.GARRISON_DEFEAT else title
        self.header.draw()
        self.window.title(title)
        if self.window.winfo_viewable():
            from .window_placement import monitor_bounds
            bounds = monitor_bounds(self.app.root)
            limit = bounds[3]-bounds[1]-80 if bounds else self.window.winfo_screenheight()-80
            height = min(self.preferred_height(), limit)
            top = self.window.winfo_y() + (self.window.winfo_height()-height)//2
            top = min(max(bounds[1] if bounds else 0, top), (bounds[1] if bounds else 0)+limit-height+10)
            self.window.geometry(f'{self.window.winfo_width()}x{height}+{self.window.winfo_x()}+{top}')
            self.canvas.yview_moveto(0)

    def adjust_points(self, delta):
        if self.selected_reason() in self.UNIT_ACTIONS:
            return
        try:
            value = int(self.points.get().strip() or '0')
        except ValueError:
            self.error('Enter a whole number of Victory Points.')
            return
        self.points.set(str(value + delta))

    def set_target_points(self, _event=None):
        # Original calculation includes selected deployed Remote Weapon Systems.
        super().set_target_points(_event)
        unit, _ = self.selected_target()
        reward = (self.app.match.rescue_reward(unit.id)
                  if unit and self.selected_reason() == dialogs.GARRISON_RESCUE else "")
        if unit and self.selected_reason() == dialogs.GARRISON_RESCUE and self.app.match.can_rescue_maneuver(unit.id):
            self.maneuver_button.grid()
        else:
            self.maneuver.set(False)
            self.maneuver_button.grid_remove()
        self.preview()
        if reward:
            self.reward_button.configure(text=reward)
            self.reward_button.pack(side='right', before=self.summary, padx=(8, 0), ipadx=6, ipady=3)
        else:
            self.reward_button.pack_forget()
        for child in self.remote_defeat.winfo_children():
            child.configure(style='TouchScore.Panel.TCheckbutton')

    def reveal_focus(self, event):
        widget = event.widget
        # Ancestor FocusIn events must not scroll the entire content panel.
        if widget is not self.window.focus_get() or widget is self.window or not str(widget).startswith(str(self.canvas)+'.'):
            return
        self.window.update_idletasks()
        top = widget.winfo_rooty() - self.canvas.winfo_rooty() + self.canvas.canvasy(0)
        bottom = top + widget.winfo_height()
        region = self.canvas.bbox('all')
        if not region:
            return
        visible = self.canvas.canvasy(0)
        if top < visible:
            self.canvas.yview_moveto(max(0, top-8)/max(1, region[3]))
        elif bottom > visible + self.canvas.winfo_height():
            self.canvas.yview_moveto(max(0, bottom-self.canvas.winfo_height()+8)/max(1, region[3]))
