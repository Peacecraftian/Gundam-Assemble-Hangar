"""Match-aware Tactics controls. The library still owns card browsing and animation."""
import tkinter as tk
from textwrap import wrap
from tkinter import ttk
from functools import lru_cache

from PIL import Image, ImageOps, ImageTk

from .artwork import hazard_mark, sortie_art, unit_preview_art
from .card_panel import PLATE, WELL, eligibility_bezel, install_card_styles, player_plate
from .decks import access, change_deck, deck_view
from .tactics_art import fan_art
from .theme import AMBER, BORDER, CELL, ENAMEL, ENAMEL_INK, FOCUS, INK, MUTED, PANEL, READY, SCORE_FAMILY


@lru_cache(maxsize=96)
def thumbnail(filename, height):
    art = fan_art(filename)
    if art is not None:
        return ImageOps.contain(art, (height, height), Image.Resampling.LANCZOS)


def eligibility_card(filename, size):
    art = sortie_art(filename)
    if art is None:
        art = unit_preview_art(filename)
    if art is not None:
        return eligibility_bezel(ImageOps.contain(art, (size[0]-6, size[1]-6), Image.Resampling.LANCZOS))


class DeckPanel:
    def __init__(self, screen, app):
        self.screen, self.app, self.canvas = screen, app, screen.canvas
        self.side, self.zone, self.reveal = 0, 'hand', False
        self.offset, self.capacity = 0, 9
        self.only = tk.BooleanVar(self.canvas, True)
        self.selected = ''
        self.heading = screen.heading_font
        self.mono = screen.body_font
        self.eligible = self.pool()
        install_card_styles(app.root, self.mono)
        style = ttk.Style(self.canvas)
        for key, size in [('Deck.TButton', 15), ('Deck.Card.Service.TButton', 17),
                          ('Deck.Card.Compact.TButton', 15), ('Slot.TButton', 15)]:
            style.configure(key, font=(self.heading, -size, 'bold'), padding=3, width=0)
        style.configure('Slot.TButton', anchor='w', padding=(2, 0))
        style.configure('Small.Slot.TButton', anchor='w', padding=(2, 0), font=('Segoe UI', -12, 'bold'))
        self.left = ttk.Frame(self.canvas, style='CardPlate.TFrame', padding=11)
        self.right = ttk.Frame(self.canvas, style='Panel.TFrame', padding=9)
        self.wings = [self.canvas.create_window(0, 0, anchor='nw', window=w) for w in (self.left, self.right)]
        self.mark = ImageTk.PhotoImage(hazard_mark(), master=self.canvas)
        self.players = []
        self.title_strip(self.left, 'Squad access')
        for side in range(2):
            control = tk.Canvas(self.left, width=1, height=50, background=PLATE,
                                takefocus=True, highlightthickness=2, highlightcolor=FOCUS)
            control.pack(fill='x', pady=(4, 0))
            control.bind('<Configure>', lambda e, i=side: self.plate(i))
            for event in ('<ButtonRelease-1>', '<Return>', '<space>'):
                control.bind(event, lambda e, i=side: self.switch(i))
            self.players.append(control)
        self.filters = ttk.Frame(self.left, style='CardFill.TFrame')
        self.filters.pack(fill='x', pady=7)
        self.primary = ttk.Button(self.left, command=self.submit_primary, style='Deck.Card.Service.TButton')
        self.secondary = ttk.Button(self.left, text='Attach', style='Deck.TButton',
                                    command=lambda: self.apply('attach'))
        self.info = tk.Canvas(self.left, height=1, width=1, highlightthickness=1,
                              highlightbackground='#645848', background=WELL)
        self.info.pack(fill='both', expand=True, pady=(0, 6))
        self.info.bind('<Configure>', self.paint_access)
        self.title, self.counter = self.title_strip(self.right, 'Deck')
        self.bottom = ttk.Frame(self.right, style='PanelFill.TFrame')
        self.bottom.pack(side='bottom', fill='x', pady=(6, 0))
        self.status = tk.Label(self.bottom, bg=PANEL, fg=INK, font=(self.heading, -14, 'bold'))
        self.status.pack(fill='x')
        self.footer = ttk.Button(self.bottom, style='Deck.TButton', command=self.submit_footer)
        self.footer.pack(fill='x', ipady=6)
        self.tabs = ttk.Frame(self.right, style='PanelFill.TFrame')
        self.pager = ttk.Frame(self.right, style='PanelFill.TFrame')
        self.slots = ttk.Frame(self.right, style='PanelFill.TFrame')
        self.slots.pack(fill='both', expand=True, pady=(5, 0))
        self.slots.bind('<Configure>', self.resize_slots)
        self.rows_key = None
        self.refresh()

    def title_strip(self, parent, text):
        bar = ttk.Frame(parent, style='Rail.TFrame', padding=(8, 4))
        bar.pack(fill='x')
        count = tk.Label(bar, bg=ENAMEL, fg=ENAMEL_INK, font=(self.heading, -15, 'bold'), padx=8)
        if parent == self.right:
            count.pack(side='right')
        else:
            ttk.Label(bar, text='/////', style='RailMeta.TLabel').pack(side='right')
        label = ttk.Label(bar, text=text, style='Rail.TLabel', font=(self.heading, -19, 'bold'))
        label.pack(side='left')
        return label, count

    def pool(self):
        return {n for n in self.screen.cards if access(self.app.match, self.side, n)[0]}

    def library(self):
        return tuple(n for n in self.screen.cards if not self.only.get() or n in self.eligible)

    def layout(self, width, height):
        edge = max(140, min(205, round(height*.20)))
        outer = max(420, width-2*edge)
        self.preview_width = min(round(outer*.405), round((height-99)*.715)+28)
        wing = (outer-self.preview_width)//2 - 10
        self.compact = height < 665 or wing < 300
        ttk.Style(self.canvas).configure('Slot.TButton', font=(self.heading, -12 if wing < 260 else -14, 'bold'))
        top = 73
        for item, x in zip(self.wings, (edge, width-edge-wing)):
            self.canvas.coords(item, x, top)
            self.canvas.itemconfigure(item, width=wing, height=max(100, height-top-6))
        for control in self.players:
            control.configure(height=40 if self.compact else 56)
        self.canvas.delete('desk')
        box = self.canvas.create_rectangle
        box(edge, 2, width-edge, 62, fill='#2D3537', outline='#64706E', tags='desk')
        box(edge+2, 4, width-edge-2, 60, fill='#2D3537', outline='#171C1E', tags='desk')
        x = (width-self.preview_width)//2
        for pad, color, edge_color in ((0, PLATE, '#968475'), (3, PLATE, '#62564B'), (11, '#100F0E', '#5E554B')):
            box(x+pad, top+pad, width-x-pad, height-6-pad, fill=color, outline=edge_color, tags='desk')
        for dx in (1, -1):
            for dy in (1, -1):
                cx = x+18 if dx>0 else width-x-18
                cy = top+18 if dy>0 else height-24
                self.canvas.create_line(cx+dx*15, cy, cx, cy, cx, cy+dy*15, fill=AMBER, width=2, tags='desk')
        self.canvas.tag_lower('desk', self.screen.title)
        self.canvas.itemconfigure(self.screen.title, text='Tactics', anchor='w', font=(self.heading, -26, 'bold'))
        self.canvas.coords(self.screen.title, edge+18, 32)
        self.canvas.itemconfigure(self.screen.hint, text='NAME / ID' if self.compact else 'CARD NAME / NUMBER', anchor='e')
        self.canvas.coords(self.screen.hint, width-edge-14, 32)
        bar = min(610, outer-280)
        for item, y in ((self.screen.search_window, 5), (self.screen.result_window, 64)):
            self.canvas.coords(item, width/2, y)
            self.canvas.itemconfigure(item, width=bar)
        self.canvas.coords(self.screen.message, width/2, (height+top)/2)
        self.canvas.itemconfigure(self.screen.message, width=self.preview_width-50)
        self.rows_key = None
        self.refresh()

    def plate(self, side):
        c = self.players[side]
        w, h = c.winfo_width()-4, c.winfo_height()-4
        if w < 30 or h < 24:
            return
        c.delete('all')
        c.configure(highlightbackground=AMBER if self.side == side else PLATE)
        c.photo = ImageTk.PhotoImage(player_plate(w, h, side), master=c)
        c.create_image(2, 2, anchor='nw', image=c.photo)
        c.create_text(16, h/2+2, text=f'P{side+1}', font=(self.mono, -14, 'bold'), fill=INK, anchor='w')
        max_chars = max(10, (w-62)//8)
        name = self.app.match.players[side]
        if len(name) > max_chars:
            name = name[:max_chars-1]+'…'
        c.create_text(46, h/2+2, text=name, font=(self.heading, -14 if w<245 else -17, 'bold'), fill=INK, anchor='w')
        if self.app.match.decks[side].locked:
            c.create_text(w-18, h/2+2, text='✓', fill=READY, font=('Segoe UI', -17, 'bold'))

    def paint_access(self, _event=None):
        c, view = self.info, self.view
        w, h = c.winfo_width(), c.winfo_height()
        c.delete('all')
        c.photo = None
        if min(w, h) < 18:
            return
        match = view['eligible']
        name = view['unit']
        title = ('✓  Eligible' if match else 'Unavailable') if self.selected else 'Card access'
        detail = view['requirement'] or ('Select a card from either fan' if not self.selected else self.selected)
        if h < 85:
            c.create_text(10, h/2, anchor='w', text=title+' · '+detail, width=w-18,
                          font=(self.heading, -13), fill=READY if match else INK)
            return
        compact = bool(view['image']) and h < 205
        color = READY if match else AMBER
        if compact:
            rows = ((title+' · '+view['reason'], 12, color), (name, 14, INK), (detail, 12, INK))
        else:
            rows = ((title, 17, color), (view['reason'], 13, MUTED), (name, 15, INK), (detail, 13, INK))

        # Measure from the bottom so wrapped unit names leave the card unobstructed.
        y = h - 7
        for value, size, ink in reversed(rows):
            if value:
                line = c.create_text(10, y, text=value, font=(self.heading, -size, 'bold'),
                                     anchor='sw', fill=ink, width=w-18)
                y = c.bbox(line)[1] - (1 if compact else 4)
        if view['image'] and y > 36 and w > 42:
            art = eligibility_card(view['image'], (w-18, y-12))
            if art:
                c.photo = ImageTk.PhotoImage(art, master=c)
                c.create_image(w//2, y//2, image=c.photo)
        elif not view['image'] and y > 92:
            c.create_text(12, 18, text='DRAW SEQUENCE', anchor='nw', font=(self.mono, -13, 'bold'), fill=MUTED)
            c.create_text(12, 43, text='3 at setup\n3 each new phase', anchor='nw', font=(self.heading, -16, 'bold'), fill=INK)

    def switch(self, side):
        if side == self.side:
            return
        self.side, self.zone, self.reveal, self.offset = side, 'hand', False, 0
        self.eligible = self.pool()
        self.only.set(True)
        self.screen.reset_library()

    def filter(self, only):
        self.only.set(only)
        self.screen.reset_library()

    def change_zone(self, zone):
        self.zone, self.offset, self.reveal = zone, 0, False
        self.screen.reset_library()

    def toggle_hand(self):
        self.reveal = not self.reveal
        self.screen.reset_library()

    def submit_primary(self):
        self.apply(self.view['primary_action'])

    def submit_footer(self):
        self.apply(self.view['footer_action'])

    def apply(self, action, number=None):
        if not action:
            return
        target = number or self.selected
        def refresh():
            if action in ('draw', 'extra', 'lock', 'unlock'):
                self.zone, self.reveal, self.offset = 'hand', False, 0
                self.screen.reset_library()
            elif action in ('play', 'attach', 'detach'):
                self.screen.reset_library()
            else:
                if action == 'add':
                    self.offset = (len(self.app.match.decks[self.side].cards)-1)//self.capacity*self.capacity
                self.refresh()
        self.app.edit(lambda match: change_deck(match, self.side, action, target), self.app.root, refresh=refresh)

    def segments(self, frame, choices):
        for widget in frame.winfo_children():
            widget.destroy()
        for i, (label, active, command) in enumerate(choices):
            frame.columnconfigure(i, weight=1, uniform='segment')
            key = ttk.Button(frame, text=label, command=command,
                             style='Deck.Card.Compact.TButton' if active else 'Deck.TButton')
            key.grid(row=0, column=i, sticky='nsew', padx=1, ipady=5)

    def refresh(self, number=None):
        if number is not None:
            self.selected = number
        v = self.view = deck_view(self.app.match, self.side, self.selected, self.zone, self.reveal)
        self.title.configure(text=v['heading'])
        self.counter.configure(text=v['counter'])
        self.status.configure(text=v['status'] if self.app.match.winner is None else 'Match complete')
        self.footer.configure(text=v['footer'], style='Deck.Card.Service.TButton' if v['footer_action'] in ('draw', 'lock') else 'Deck.TButton',
                              state='normal' if v['footer_action'] else 'disabled')
        self.primary.pack_forget()
        self.secondary.pack_forget()
        if v['primary']:
            self.primary.configure(text=v['primary'], image=self.mark if v['primary_action']=='add' else '',
                                   compound='left', state='normal' if v['primary_action'] else 'disabled')
            self.primary.pack(side='bottom', fill='x', ipady=7, before=self.info)
        if v['secondary'] and v['primary_action']:
            self.secondary.pack(side='bottom', fill='x', ipady=5, pady=3, before=self.info)
        self.segments(self.filters, [('Eligible', self.only.get(), lambda: self.filter(True)),
                                     ('All cards', not self.only.get(), lambda: self.filter(False))])
        if v['started']:
            self.tabs.pack(before=self.slots, fill='x', pady=(4, 0))
            self.segments(self.tabs, [(text, self.zone==zone, lambda z=zone: self.change_zone(z))
                                      for text, zone in [('Hand','hand'), ('Active','attached'), ('Used','discard')]])
        else:
            self.tabs.pack_forget()
        for side in (0, 1):
            self.plate(side)
        self.paint_access()
        self.render_rows()

    def resize_slots(self, event):
        self.render_rows()

    def page(self, direction):
        self.offset += direction*self.capacity
        self.render_rows()

    def render_rows(self):
        v = self.view
        rows = v['rows']
        total = len(rows) if v['locked'] else v['limit']
        space = self.slots.winfo_height() - (48 if v['alternate'] else 0)
        self.capacity = max(1, min(9, space//46))
        paged = total > self.capacity
        self.offset = min(max(0, self.offset), max(0, (total-1)//self.capacity*self.capacity))
        key = (tuple(rows), self.offset, self.capacity, v['locked'], self.zone, v['alternate'], self.selected,
               self.slots.winfo_width(), self.slots.winfo_height())
        if key == self.rows_key:
            return
        self.rows_key = key
        for frame in (self.slots, self.pager):
            for child in frame.winfo_children():
                child.destroy()
        if paged:
            self.pager.pack(side='bottom', fill='x', before=self.slots)
            for direction, label in ((-1, '↑'), (1, '↓')):
                enabled = self.offset > 0 if direction == -1 else self.offset+self.capacity < total
                ttk.Button(self.pager, text=label, command=lambda d=direction: self.page(d), style='Deck.TButton',
                           state='normal' if enabled else 'disabled').pack(side='left', fill='x', expand=True, ipady=5)
        else:
            self.pager.pack_forget()
        if v['alternate']:
            ttk.Button(self.slots, text=v['alternate'], command=self.toggle_hand, style='Deck.TButton').pack(fill='x', ipady=6)
        if v['locked'] and not rows:
            text = ('Draw your opening hand' if not v['started'] else
                    'Hand concealed' if not self.reveal and self.zone=='hand' else 'No cards here')
            tk.Label(self.slots, text=text, bg=CELL, fg=MUTED, font=(self.heading,-15)).pack(fill='both', expand=True)
        width = self.slots.winfo_width()
        wide = width >= 330
        end = min(total, self.offset+self.capacity)
        # Keep a complete front inside the button, including on a partially filled page.
        row_height = space // max(1, end-self.offset)
        # Reserve space for the index and label before enlarging a 5:7 card.
        thumb_height = min(128, max(56, (width-180)*7//5), max(28, row_height-16))
        for i in range(self.offset, end):
            number = rows[i] if i < len(rows) else ''
            line = tk.Frame(self.slots, height=42, bg=CELL, highlightthickness=1,
                            highlightbackground=AMBER if number and self.selected==number else BORDER)
            line.pack(fill='both', expand=True, pady=2)
            line.pack_propagate(False)
            tk.Label(line, text=f'{i+1:02d}', bg=ENAMEL, fg=ENAMEL_INK, font=(SCORE_FAMILY,-14),
                     padx=4).pack(side='left', padx=4)
            if not v['locked'] and self.app.match.winner is None:
                key = ttk.Button(line, text='−' if number else '+', style='Deck.TButton', width=3,
                                 command=lambda n=number: self.apply('remove', n) if n else self.apply('add'))
                if not number and v['primary_action']!='add':
                    key.state(['disabled'])
                key.pack(side='right', fill='y')
            if number:
                card = self.screen.cards.get(number)
                if card is None:
                    continue
                art = thumbnail(card.image, thumb_height) if wide or v['locked'] else None
                room = width - 52 - (42 if not v['locked'] else 0)
                if art:
                    room -= art.width + 4
                name = '\n'.join(wrap(card.name, width=max(11, room//8), max_lines=2, placeholder='…'))
                style = 'Small.Slot.TButton' if '\n' in name or room < 148 else 'Slot.TButton'
                key = ttk.Button(line, text=name, style=style, command=lambda n=number: self.screen.pick(n))
                if art:
                    key.photo = ImageTk.PhotoImage(art, master=key)
                    key.configure(image=key.photo, compound='left')
                key.pack(side='left', fill='both', expand=True)
