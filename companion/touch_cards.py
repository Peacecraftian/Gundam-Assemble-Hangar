"""Touch-friendly card detail and Hangar readouts."""
import tkinter as tk
from tkinter import font, ttk

from .artwork import fitted_card, hazard_mark, status_art, tint_token, token_art, upgrade_art
from .attack_overlay import AttackOverlay
from .board import CardPreview, Hangar, RemoteWeaponReadout, fit_text
from .card_panel import TRACK, WELL, card_shadow, install_card_styles
from .match import cycle_upgrade, toggle_condition
from .remote_overlay import RemoteWeaponOverlay, contains
from .theme import AMBER, ENERGY_YELLOW, INK, MUTED, app_cursor, families

UPGRADES = ('strength', 'speed', 'shields')
CONDITIONS = ('Disarm', 'Slow', 'Fracture')
HP_PINK = '#FF6494'
ENERGY_PIPS = 5
PIP_WIDTH = 18
PIP_GAP = 2


def draw_meter_pips(canvas, x, y, pitch, count, proportion, color, background, tags):
    """Shared pip geometry; HP and Energy shrink together when space is tight."""
    gap = min(PIP_GAP, pitch / 4)
    for index in range(count):
        left = x + index * pitch
        right = left + pitch - gap
        canvas.create_rectangle(left, y - 4, right, y + 4, fill=background, width=0, tags=tags)
        filled = min(1, max(0, proportion * count - index))
        if filled:
            canvas.create_rectangle(left, y - 4, left + (right - left) * filled, y + 4,
                                    fill=color, width=0, tags=tags)



def condition_key(status, active, size):
    icon = status_art(status, True, size)
    return icon if active else tint_token(icon, ("#211A16", "#B49E80"))


class TouchCardPreview(CardPreview):
    def __init__(self, parent, app):
        heading, mono = families(parent)
        install_card_styles(app.root, mono)
        ttk.Frame.__init__(self, parent, style='CardPlate.TFrame', padding=(12, 6))
        self.app = app
        self.face = font.Font(root=self, family=heading, size=13, weight='bold')
        self.meta = font.Font(root=self, family=mono, size=-11)
        self.count_face = font.Font(root=self, family=mono, size=-16)
        self.header_mode = None
        self.icon_size = None
        self.card_box = None
        self.photo = None
        self.clicked_remote = False
        self.hint_text = ''
        self.header = ttk.Frame(self, style='CardFill.TFrame')
        self.header.pack(fill='x', pady=(0, 5))
        self.header.columnconfigure(1, weight=1)
        self.title = ttk.Label(self.header, style='Card.Preview.TLabel', width=1)
        self.title.grid(row=0, column=0, sticky='ew', padx=(0, 6))
        self.controls = ttk.Frame(self.header, style='CardFill.TFrame')
        self.header_buttons = {}
        self.header_icons = {}
        self.photos = {}
        step_style = "Step.Card.Compact.TButton"
        compact_style = "Card.Compact.TButton"
        for index, key in enumerate(('hp', 'energy')):
            group = ttk.Frame(self.controls, style='CardFill.TFrame')
            group.pack(side='left', padx=(0 if index == 0 else 10, 0))
            for sign, delta in (('−', -1), ('+', 1)):
                if delta == 1:
                    icon = app.photos.get(token_art, key, 27)
                    self.photos[key] = icon
                    label = ttk.Label(group, image=icon, style='CardFill.TLabel')
                    label.pack(side='left', padx=3)
                    self.header_icons[key] = label
                box = ttk.Frame(group, width=30, height=30, style='CardFill.TFrame')
                box.pack(side='left')
                box.pack_propagate(False)
                button = ttk.Button(box, text=sign, style=step_style,
                                    command=lambda key=key, delta=delta: app.adjust_unit_counter(key, delta))
                button.pack(fill='both', expand=True)
                self.header_buttons[key, delta] = button
                self.bind_hint(button, f'{"HP" if key == "hp" else "Energy"} {sign}1')
        self.hazard = app.photos.get(hazard_mark)
        self.open_button = ttk.Button(self.header, text='Service Bay', style='Header.Card.Service.TButton',
                                      image=self.hazard, compound='left', command=app.open_unit)
        self.open_button.grid(row=0, column=2, sticky='e', padx=(8, 0))
        self.header.bind('<Configure>', self.layout_header)

        footer = ttk.Frame(self, style='CardTrack.TFrame', padding=(5, 3))
        footer.pack(side='bottom', fill='x', pady=(4, 0))
        ttk.Button(footer, text='View Card', style=compact_style, command=app.view_card).pack(side='right')
        self.attack_button = ttk.Button(footer, text='Attack', style=compact_style, command=app.open_attack)
        self.ability_button = ttk.Button(footer, text='Ability', style=compact_style, command=self.ability_damage)
        self.meters = tk.Canvas(footer, background=TRACK, width=1, height=22, highlightthickness=0)
        self.meters.pack(side='left', fill='x', expand=True, padx=(0, 5))
        self.meters.bind('<Configure>', self.draw_meters)
        squad_cards = {unit.card.number for unit in app.match.units}
        self.remote_slot = ttk.Frame(self, style='CardFill.TFrame')
        self.remote_readouts = [RemoteWeaponReadout(self.remote_slot, app, weapon, card_panel=True)
                                for weapon in app.remote_weapons.values() if weapon.parent in squad_cards]
        if self.remote_readouts:
            # Place the contextual controls in a permanent row so showing or
            # hiding a remote system cannot renegotiate the Timeline height.
            self.remote_slot.pack(side='bottom', fill='x', pady=(3, 0))
        self.well = ttk.Frame(self, style='CardWell.TFrame', padding=2)
        self.well.pack(fill='both', expand=True)
        self.well.columnconfigure(1, weight=1)
        self.well.rowconfigure(0, weight=1)
        self.left = tk.Frame(self.well, background=WELL, width=62)
        self.left.grid(row=0, column=0, sticky='ns', padx=(4, 0))
        self.left.grid_propagate(False)
        self.right = tk.Frame(self.well, background=WELL, width=62)
        self.right.grid(row=0, column=2, sticky='ns', padx=(0, 4))
        self.right.grid_propagate(False)
        self.upgrade_buttons, self.counts, self.status_buttons = {}, {}, {}
        for rail in (self.left, self.right):
            rail.columnconfigure(0, weight=1)
            for row in range(3):
                rail.rowconfigure(row, weight=1, uniform='icons')
        for row, key in enumerate(UPGRADES):
            group = tk.Frame(self.left, background=WELL)
            group.grid(row=row, column=0)
            button = self.icon_button(group, lambda key=key: self.acquire(key))
            button.pack()
            self.upgrade_buttons[key] = button
            count = tk.Label(group, text='0', font=self.count_face, foreground=INK, background='#403C37',
                             width=3, borderwidth=1, relief='solid', pady=0)
            count.pack(pady=(1, 0))
            self.counts[key] = count
            self.bind_hint(button, f'{key.title()} · tap to add · 8 → 0')
        for row, status in enumerate(CONDITIONS):
            button = self.icon_button(self.right, lambda status=status: self.toggle(status))
            button.grid(row=row, column=0)
            self.status_buttons[status] = button
            self.bind_hint(button, f'{status} · tap to toggle')
        self.canvas = tk.Canvas(self.well, background=WELL, highlightthickness=0, width=1, height=1)
        self.canvas.grid(row=0, column=1, sticky='nsew')
        self.remote = RemoteWeaponOverlay(self.canvas, app)
        self.attack = AttackOverlay()
        self.canvas.bind('<Configure>', self.draw)
        self.canvas.bind('<Button-1>', self.adjust)
        self.canvas.bind('<Double-Button-1>', self.open_card)
        self.canvas.bind('<Motion>', self.hover)
        self.canvas.bind('<Leave>', self.clear_hover)
        self.bind('<Configure>', self.layout_space)
        self.layout_space()
        self.draw()

    def layout_space(self, _event=None):
        # Reserve usable icon targets on a 768px desktop, with a compact
        # fallback for the legacy minimum window size.
        minimum = 160 if self.app.root.winfo_height() >= 680 else 0
        detail_height = 250 if minimum else 170
        if self.app.view.grid_rowconfigure(3, 'minsize') != detail_height:
            self.well.rowconfigure(0, minsize=minimum)
            # At minimum height keep the card visible even with the RWS row.
            self.app.view.rowconfigure(2, minsize=215 if minimum else 178)
            self.app.view.rowconfigure(3, minsize=detail_height)

    def icon_button(self, parent, command):
        return tk.Button(parent, command=command, background=WELL, activebackground=WELL,
                         foreground=INK, borderwidth=0, relief='flat', padx=2, pady=2,
                         highlightthickness=1, highlightbackground=WELL, highlightcolor=AMBER,
                         cursor=app_cursor(self, 'hand2'), takefocus=True)

    def bind_hint(self, widget, text):
        widget.bind('<Enter>', lambda _event: self.set_hint(text), add='+')
        widget.bind('<FocusIn>', lambda _event: self.set_hint(text), add='+')
        widget.bind('<Leave>', self.clear_hover, add='+')
        widget.bind('<FocusOut>', self.clear_hover, add='+')

    def set_hint(self, text):
        self.hint_text = text
        self.draw_meters()

    def layout_header(self, _event=None):
        width = self.header.winfo_width()
        mode = 'full' if width >= 600 else 'compact'
        if mode != self.header_mode:
            self.header_mode = mode
            self.controls.grid(row=0, column=1)
            self.open_button.configure(image=self.hazard if mode == 'full' else '')
            for key, label in self.header_icons.items():
                icon = self.app.photos.get(token_art, key, 27 if mode == 'full' else 20)
                self.photos[key] = icon
                label.configure(image=icon)
        occupied = self.open_button.winfo_reqwidth() + self.controls.winfo_reqwidth() + 20
        title_width = max(1, min(220, width - occupied))
        self.header.columnconfigure(0, minsize=title_width + 6)
        unit = self.app.selected_unit()
        active = self.app.match.active_id == unit.id
        label = "ACTIVE · " + unit.label if active else unit.label
        self.title.configure(text=fit_text(label, title_width, self.face), foreground=AMBER if active else INK)

    def refresh_ability(self):
        repeat = self.app.match.repeat_weapon(self.app.selected_id)
        self.attack_button.configure(text='Repeat' if repeat else 'Attack')
        self.ability_button.state(['disabled'] if self.app.match.pending_attack else ['!disabled'])

    def ability_damage(self):
        from .ability_dialog import AbilityDialog
        AbilityDialog(self.app)

    def acquire(self, key):
        unit_id = self.app.selected_id
        self.app.edit(lambda draft: cycle_upgrade(draft, unit_id, key), self.app.root)

    def toggle(self, status):
        unit_id = self.app.selected_id
        self.app.edit(lambda draft: toggle_condition(draft, unit_id, status), self.app.root)

    def draw(self, _event=None):
        unit = self.app.selected_unit()
        live = self.app.match.winner is None and not unit.disabled
        self.open_button.state(['disabled'] if unit.disabled else ['!disabled'])
        self.layout_header()
        for (key, delta), button in self.header_buttons.items():
            value = getattr(unit, key)
            allowed = live and (value > 0 if delta < 0 else key != 'hp' or value < unit.card.hp)
            button.state(['!disabled'] if allowed else ['disabled'])
        height = self.canvas.winfo_height()
        compact = height < 200
        self.count_face.configure(size=-10 if compact else -16)
        inline = height < 128
        count_height = 0 if inline else 14 if compact else 22
        size = min(48, max(42 if self.app.root.winfo_height() >= 680 else 10,
                           (height - 6) // 3 - count_height - 7))
        # Leave four pixels of the curved recess exposed at each outer edge.
        rail_width = size + (30 if inline else 12)
        self.left.configure(width=rail_width)
        self.right.configure(width=rail_width)
        for key, button in self.upgrade_buttons.items():
            button.pack_configure(side='left' if inline else 'top')
            self.counts[key].pack_configure(side='left' if inline else 'top')
            art_key = 'shield_active' if key == 'shields' else key
            photo = self.app.photos.get(upgrade_art, art_key, size)
            self.photos[key] = photo
            button.configure(image=photo, state='normal' if live else 'disabled')
            value = unit.shield_active + unit.shield_spent if key == 'shields' else getattr(unit, key)
            self.counts[key].configure(text=str(value))
        for status, button in self.status_buttons.items():
            active = status in unit.statuses
            photo = self.app.photos.get(condition_key, status, active, size)
            self.photos[status] = photo
            button.configure(image=photo, state='normal' if live and (unit.deployed or active) else 'disabled', relief='sunken' if active else 'flat')
        profiles = self.app.attack_profiles(unit)
        if profiles and not self.attack_button.winfo_manager():
            self.attack_button.pack(side='right', padx=(0, 4), before=self.meters)
        elif not profiles:
            self.attack_button.pack_forget()
        if profiles:
            self.refresh_ability()
            if not self.ability_button.winfo_manager():
                self.ability_button.pack(side='right', padx=(0, 4), before=self.meters)
        else:
            self.ability_button.pack_forget()
        if self.remote_readouts:
            # The responsive font can change the key height after initial layout.
            key_height = max(control.winfo_reqheight() for row in self.remote_readouts
                             for control in (row.deploy, row.damage, row.repair, row.status))
            if self.remote_slot.winfo_reqheight() != key_height + 6:
                self.remote_slot.configure(height=key_height + 6)
        for readout in self.remote_readouts:
            if readout.weapon.parent == unit.card.number:
                readout.update_state(unit, live)
                if not readout.winfo_manager():
                    readout.place(x=0, y=0, relwidth=1, relheight=1)
            else:
                readout.place_forget()
        self.draw_meters()
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        self.canvas.delete('all')
        self.card_box = None
        self.photo = None
        if width > 24 and height > 24:
            self.photo = self.app.photos.get(fitted_card, unit.card.image, (width - 12, height - 16))
            if self.photo is not None:
                left, top = (width - self.photo.width()) // 2, (height - self.photo.height()) // 2
                self.shadow = self.app.photos.get(card_shadow, self.photo.width(), self.photo.height())
                self.canvas.create_image(left - 6, top - 6, image=self.shadow, anchor='nw')
                self.canvas.create_image(left, top, image=self.photo, anchor='nw')
                self.card_box = left, top, left + self.photo.width(), top + self.photo.height()
            else:
                self.canvas.create_text(width / 2, height / 2, text='Card image unavailable', fill=MUTED)
        self.remote.place(unit.card.number, self.card_box, selection=unit.id)
        self.attack.place(profiles, self.card_box if self.remote.active is None else None)

    def draw_meters(self, _event=None):
        unit = self.app.selected_unit()
        canvas = self.meters
        canvas.delete('all')
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if self.hint_text:
            canvas.create_text(3, height / 2, text=fit_text(self.hint_text, max(10, width - 6), self.meta),
                               anchor='w', fill=INK, font=self.meta)
            return
        state_width = 76 if width >= 310 else 0
        texts = (f'{unit.hp}/{unit.card.hp}', str(unit.energy))
        number_widths = tuple(self.meta.measure(text) + 6 for text in texts)
        overhead = 2 * (23 + 8) + sum(number_widths)
        pitch = min(PIP_WIDTH + PIP_GAP, max(1, (width - state_width - overhead) / (10 + ENERGY_PIPS)))
        x = 0
        for index, (key, value, maximum, slots, color) in enumerate((
                ('hp', unit.hp, unit.card.hp, 10, HP_PINK),
                ('energy', unit.energy, ENERGY_PIPS, ENERGY_PIPS, ENERGY_YELLOW))):
            footer_icon = self.app.photos.get(token_art, key, 17)
            self.photos[key + '_footer'] = footer_icon
            canvas.create_image(x + 10, height / 2, image=footer_icon)
            bar_width = slots * pitch
            draw_meter_pips(canvas, x + 23, height / 2, pitch, slots,
                            min(1, value / maximum), color, '#625348', ('vitals', key))
            canvas.create_text(x + 23 + bar_width + 4, height / 2, text=texts[index],
                               anchor='w', fill=INK, font=self.meta)
            x += 23 + bar_width + number_widths[index] + 8
        if state_width:
            canvas.create_text(width - state_width + 5, height / 2, text=unit.deployment_label.upper(),
                               fill='#D3C1AD', font=self.meta, anchor='w')

    def hover(self, event):
        hint = self.remote.hover(event)
        profile = self.attack.target(event)
        if hint is not None or profile is not None:
            self.canvas.configure(cursor=app_cursor(self, 'hand2'))
            self.set_hint(hint if hint is not None else f'Roll {profile.name}')
        else:
            self.clear_hover()

    def clear_hover(self, _event=None):
        self.hint_text = ''
        if hasattr(self, 'canvas'):
            self.canvas.configure(cursor='')
            self.remote.clear_hover()
        if hasattr(self, 'meters'):
            self.draw_meters()

    def adjust(self, event):
        self.clicked_remote = self.remote.click(event)
        if self.clicked_remote:
            self.draw()
            return 'break'
        profile = self.attack.target(event)
        if profile is not None:
            self.app.open_attack(profile)
            return 'break'

    def open_card(self, event):
        if self.clicked_remote or self.attack.target(event) is not None:
            return 'break'
        if self.card_box is not None and contains(self.card_box, event.x, event.y):
            self.app.view_card()


# Keep the normal Hangar card layout, selection, deployment, and status badges.
# Preserve Hangar interactions while replacing its compact vital readout.
def hangar_vital_icon(key, deployed, size=16):
    from PIL import ImageEnhance
    image = token_art(key, size)
    return image if deployed else ImageEnhance.Brightness(image).enhance(.45)


class TouchHangar(Hangar):
    def __init__(self, parent, app, side):
        super().__init__(parent, app, side)
        _, mono = families(self)
        self.meter_face = font.Font(root=self, family=mono, size=-10)
        self.meter_icons = {(key, deployed, size): app.photos.get(hangar_vital_icon, key, deployed, size)
                            for key in ('hp', 'energy') for deployed in (False, True) for size in (12, 16)}

    def draw_summary(self, unit, left, right, y, selected, tag):
        canvas = self.canvas
        available = right - left
        # Preserve copy numbers so duplicate Mass Produced cards remain identifiable.
        slot = f'{unit.slot:02d}'
        canvas.create_text(left, y, text=slot, anchor='w', font=self.meter_face,
                           fill=INK if selected else MUTED, tags=(tag,))
        left += self.meter_face.measure(slot) + 5
        state = unit.deployment_label.upper() if available >= 210 else ('DIS' if unit.disabled else 'DEP' if unit.deployed else 'RSV')
        if available < 130:
            state = 'X' if unit.disabled else 'D' if unit.deployed else 'R'
        state_width = self.meter_face.measure(state) + 8
        canvas.create_text(right, y, text=state, anchor='e', font=self.meter_face,
                           fill=AMBER if unit.disabled else INK if unit.deployed else MUTED, tags=(tag,))
        content_width = max(2, right - left - state_width)
        icon_size = 16 if content_width >= 190 else 12
        overflow = f'+{unit.energy - ENERGY_PIPS}' if unit.energy > ENERGY_PIPS else ''
        if overflow and content_width < 160:
            overflow = '+'
        overflow_width = self.meter_face.measure(overflow) + 2 if overflow else 0
        overhead = 2 * (icon_size + 8) + overflow_width
        pitch = min(PIP_WIDTH + PIP_GAP, max(1, (content_width - overhead) / (8 + ENERGY_PIPS)))
        x = left
        for key, amount, maximum, segments, color in (
                ('hp', unit.hp, unit.card.hp, 8, HP_PINK if unit.deployed else '#773549'),
                ('energy', unit.energy, ENERGY_PIPS, ENERGY_PIPS, ENERGY_YELLOW if unit.deployed else '#80643F')):
            icon = self.meter_icons[key, unit.deployed, icon_size]
            canvas.create_image(x + icon_size / 2, y, image=icon, tags=(tag, key))
            bar_left = x + icon_size + 4
            draw_meter_pips(canvas, bar_left, y, pitch, segments,
                            min(1, max(0, amount / maximum)), color,
                            '#374043' if unit.deployed else '#292F30', (tag, key))
            x += icon_size + 8 + segments * pitch
            if key == 'energy' and overflow:
                canvas.create_text(x - 4, y, text=overflow, anchor='w', font=self.meter_face,
                                   fill=color, tags=(tag, key))
