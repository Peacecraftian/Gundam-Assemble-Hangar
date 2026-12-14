"""Shared Graphite Bridge hardware for modal windows."""
import tkinter as tk
from tkinter import font, ttk

from PIL import ImageTk

from .artwork import hazard_mark
from .card_panel import install_keycaps, player_plate
from .theme import (BORDER, CELL, ENAMEL, ENAMEL_INK, INK, PANEL, RAIL,
                    SCORE_FAMILY, SIDES, families)
from .vp_display import vp_display


class Header(tk.Canvas):
    def __init__(self, window, title, cancel):
        super().__init__(window, height=64, width=360, background=ENAMEL, highlightthickness=0)
        self.title, self.player = title, None
        heading, mono = families(window)
        self.face = font.Font(window, family=heading, size=-24, weight='bold')
        self.small = font.Font(window, family=heading, size=-16, weight='bold')
        self.mono = mono
        style = ttk.Style(window)
        install_keycaps(window._root())
        for name in ('Overlay.Card.Service.TButton', 'Overlay.TButton', 'Overlay.Danger.TButton'):
            style.configure(name, font=(heading, -16, 'bold'), padding=(16, 8), width=0, background=RAIL)
        style.configure('Close.Overlay.TButton', font=('Segoe UI', -21), padding=0, background=ENAMEL)
        style.configure('OverlayIndex.TLabel', font=(SCORE_FAMILY, -16), padding=(6, 1),
                        background=ENAMEL, foreground=ENAMEL_INK)
        style.configure('OverlayHeading.TLabel', font=(heading, -17, 'bold'), background=PANEL, foreground=INK)
        style.configure('OverlaySummary.TLabel', font=(heading, -15, 'bold'), background=RAIL, foreground=INK)
        self.close = ttk.Button(self, text='×', command=cancel, style='Close.Overlay.TButton')
        self.close.place(relx=1, x=-10, y=10, anchor='ne', width=44, height=44)
        self.bind('<Configure>', self.draw)
        self.bind('<Button-1>', self.start_drag)
        self.bind('<B1-Motion>', self.drag)

    def start_drag(self, event):
        self.offset = event.x_root-self.master.winfo_x(), event.y_root-self.master.winfo_y()

    def drag(self, event):
        self.master.geometry(f'+{event.x_root-self.offset[0]}+{event.y_root-self.offset[1]}')

    def set_player(self, side, name):
        self.player = side, name
        self.draw()

    def draw(self, _event=None):
        w = self.winfo_width()
        if w < 100:
            return
        self.delete('all')
        for y, color in ((0, '#FFF9EC'), (1, '#F8F2E3'), (61, '#CABFAE'), (62, '#A39B8D'), (63, '#706B62')):
            self.create_line(0, y, w, y, fill=color)
        ink = ENAMEL_INK
        self.create_rectangle(12, 12, 52, 52, outline='#877F70', width=2)
        if any(word in self.title for word in ('Victory', 'Score', 'Goal', 'Finish')):
            self.create_line(24, 22, 40, 22, 38, 33, 32, 37, 26, 33, 24, 22, fill=ink, width=2)
            self.create_line(24, 25, 20, 25, 22, 31, 27, 32, fill=ink, width=2)
            self.create_line(40, 25, 44, 25, 42, 31, 37, 32, fill=ink, width=2)
            self.create_line(32, 36, 32, 42, fill=ink, width=2)
            self.create_line(25, 42, 39, 42, fill=ink, width=2)
        elif any(word in self.title for word in ('Attack', 'Defeat', 'Target', 'Unit', 'Roll')):
            self.create_oval(22, 22, 42, 42, outline=ink, width=2)
            for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                self.create_line(32+dx*6, 32+dy*6, 32+dx*14, 32+dy*14, fill=ink, width=2)
            self.create_oval(30, 30, 34, 34, fill=ink, outline='')
        else:
            for x, y in ((24, 29), (32, 37), (40, 26)):
                self.create_line(x, 21, x, 43, fill=ink, width=2)
                self.create_rectangle(x-3, y-2, x+3, y+2, fill=ink)
        right = w-66
        if self.player and w >= 475:
            side, name = self.player
            width = min(255, w//3)
            left = right-width
            self.plate = ImageTk.PhotoImage(player_plate(width, 46, side), master=self)
            self.create_image(left, 9, image=self.plate, anchor='nw')
            self.create_text(left+28, 32, text=f'P{side+1}', font=(self.mono, -14, 'bold'), fill=SIDES[side])
            self.create_line(left+48, 19, left+48, 45, fill=BORDER)
            self.create_text(left+60, 32, text=self.fit(name, self.small, width-76), fill=INK, anchor='w', font=self.small)
            right = left-12
        face = self.face if self.face.measure(self.title) < right-68 else self.small
        self.create_text(66, 32, anchor='w', text=self.fit(self.title, face, right-68), font=face, fill=ink)

    @staticmethod
    def fit(text, face, width):
        if face.measure(text) <= width:
            return text
        while text and face.measure(text+'…') > width:
            text = text[:-1]
        return text+'…'


def action(parent, label, command, *, primary=False, danger=False):
    style = 'Overlay.Danger.TButton' if danger else 'Overlay.Card.Service.TButton' if primary else 'Overlay.TButton'
    button = ttk.Button(parent, text=label, command=command, style=style)
    if primary and not danger:
        button.mark = ImageTk.PhotoImage(hazard_mark(), master=parent)
        button.configure(image=button.mark, compound='left')
    button.pack(side='right', padx=(8, 0), ipadx=6, ipady=3)
    return button


def section(parent, number, title):
    strip = ttk.Frame(parent, style='PanelFill.TFrame')
    strip.pack(fill='x', pady=(0, 7))
    ttk.Label(strip, text=f'{number:02d}', style='OverlayIndex.TLabel').pack(side='left', padx=(0, 9))
    label = ttk.Label(strip, text=title, style='OverlayHeading.TLabel', compound='left')
    label.pack(side='left')
    vents = tk.Canvas(strip, width=68, height=20, highlightthickness=0, background=PANEL)
    vents.pack(side='right', padx=4)
    for x in range(2, 64, 10):
        vents.create_line(x+1, 17, x+7, 4, fill=BORDER, width=4)
        vents.create_line(x, 16, x+6, 3, fill=CELL, width=4)
    ttk.Separator(strip).pack(fill='x', expand=True, padx=12, pady=10)
    return label


def score(label, value, side):
    image = vp_display(str(value).zfill(2), 122, 76, side)
    label.photo = ImageTk.PhotoImage(image, master=label)
    label.configure(image=label.photo)


def totals(parent, match):
    row = ttk.Frame(parent, style='PanelFill.TFrame')
    row.pack(fill='x', pady=(0, 10))
    for side, name in enumerate(match.players):
        well = ttk.Frame(row, style=f'Hangar{side}.TFrame', padding=10)
        well.pack(side='left', fill='x', expand=True, padx=3)
        display = tk.Label(well, borderwidth=0, background=CELL)
        display.pack(side='right')
        score(display, match.total(side), side)
        ttk.Label(well, text=f'P{side+1}  ·  VP', style=f'SideMeta{side}.TLabel').pack(anchor='w')
        ttk.Label(well, text=name, wraplength=180, style=f'Side{side}.TLabel').pack(anchor='w')
