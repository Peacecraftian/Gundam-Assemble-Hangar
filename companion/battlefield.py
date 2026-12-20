import math
import sqlite3
import tkinter as tk
from collections import Counter, deque
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, font, ttk

from .dialogs import messagebox
from uuid import uuid4

from PIL import Image, ImageDraw

from . import battlefield_panel as panel
from .artwork import hazard_mark, map_token_art, objective_art, published_token_art, scenario_token_art, token_puff_art
from .battlefield_stars import draw_ground_stars
from .dialogs import overflow_scrollbar
from .scenarios import (
    DEFAULT_PALETTE, HEX_COLUMN_LENGTHS, HEX_KEYS, MISSION_FIELDS, NEW_SCENARIO, NUMBERED_TOKENS, PALETTES, SPECIAL_TERRAIN,
    SPECIAL_TERRAIN_RULES, TERRAIN, TOKENS, hex_label, locator_entries, move_objective, objective_locations, with_objective_scores,
    read_scenario_file, scenario_choices, set_scenario_token, write_scenario_file,
)
from .storage import LOCAL_SCENARIO_PREFIX, UNDO_LIMIT, SaveConflict
from .theme import AMBER, BORDER, CELL, FOCUS, INK, PANEL, SCORE_FAMILY, app_cursor, families


SCENARIO_FILE_TYPES = (("Scenario JSON", "*.json"),)
HEX_DIVIDER = "#030710"
HEX_SELECTION = "#FFFFE4"
PLACEMENT_SCALES = (.84, .67, .85, 1.17, 1.07, .97, 1)


def terrain_swatch(color):
    swatch = Image.new("RGBA", (34, 30))
    ImageDraw.Draw(swatch).polygon(((1, 15), (9, 1), (25, 1), (33, 15), (25, 29), (9, 29)),
                                   fill=color, outline=HEX_DIVIDER)
    return swatch


@dataclass
class TerrainStroke:
    clear: bool
    change: tuple[str, str | None]
    point: tuple[int, int]
    before: dict


class BattlefieldScreen:
    def __init__(self, parent, app):
        self.app = app
        self.draft_cells = None
        self.brush = None
        self.brushes = {}
        self.terrain_stroke = None
        self.placement_job = None
        self.placement_photos = ()
        self.undo_cells = deque(maxlen=UNDO_LIMIT)
        self.redo_cells = deque(maxlen=UNDO_LIMIT)
        panel.setup_styles(app.root)
        self.moving = None
        self.filter = None
        self.expanded = self.erasing = False
        self.locators = {}
        self.counts = {}
        self.frame = app.workspace.layer(parent)
        self.frame.grid(row=1, column=0, sticky="nsew", pady=(0, 4))
        self.frame.rowconfigure(0, weight=1)
        self.header = next(iter(parent.grid_slaves(row=0, column=0)), None)
        self.left = ttk.Frame(self.frame, style="CardPlate.TFrame", padding=12)
        self.left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.build_briefing(self.left)
        self.plot = ttk.Frame(self.frame, style="Rail.TFrame", padding=7)
        self.plot.grid(row=0, column=1, sticky="nsew")
        self.canvas = tk.Canvas(self.plot, background=panel.GLASS, takefocus=True, width=1, height=1,
                                highlightthickness=2, highlightbackground="#101615", highlightcolor=FOCUS)
        self.side_badges = [app.photos.get(objective_art, side, 26) for side in range(2)]
        for side in (0, 1):
            rail = panel.player_rail(self.plot, app.photos, side, self.side_badges[side])
            rail.pack(side="top" if side else "bottom", fill="x")
        self.canvas.pack(fill="both", expand=True, pady=5)
        self.objective_font = font.Font(root=self.canvas, family=families(app.root)[1], weight="bold")
        self.right = ttk.Frame(self.frame, style="Panel.TFrame", padding=9)
        self.right.grid(row=0, column=2, sticky="nsew", padx=(10, 0))
        self.build_palette(self.right)
        self.build_footer()
        self.layout_panels()
        self.selected = HEX_KEYS[0]
        self.canvas.bind("<Configure>", self.draw, add="+")
        self.canvas.bind("<FocusIn>", self.draw)
        self.canvas.bind("<FocusOut>", self.draw)
        self.canvas.bind("<Destroy>", self.stop_token_placement, add="+")
        for button, clear in ((1, False), (3, True)):
            self.canvas.bind(f"<Button-{button}>", lambda event, clear=clear: self.inspect(event, clear=clear))
            self.canvas.bind(f"<B{button}-Motion>", lambda event, clear=clear: self.drag_terrain(event, clear=clear))
            self.canvas.bind(f"<ButtonRelease-{button}>",
                             lambda event, clear=clear: self.end_terrain_stroke(event, clear=clear))
        self.canvas.bind("<Escape>", self.escape)
        self.canvas.bind("<space>", lambda _event: self.paint_selected())
        self.canvas.bind("<Delete>", lambda _event: self.paint_selected(clear=True))
        for key in ("Left", "Right", "Up", "Down"):
            self.canvas.bind(f"<{key}>", self.move)
        self.refresh_scenarios(app.battlefield_scenario)

    @property
    def editing(self):
        return self.draft_cells is not None

    def layout_panels(self):
        for column, weight in enumerate((24, 50, 26)):
            self.frame.columnconfigure(column, weight=(0 if self.expanded and column != 1 else weight),
                                       uniform="desk" if not self.expanded else "")
        if self.expanded:
            self.left.grid_remove()
            self.right.grid_remove()
        else:
            self.left.grid()
            self.right.grid()
        self.expand_button.configure(text="Restore Map" if self.expanded else "Expand Map")

    def escape(self, _event):
        if self.moving:
            self.arm_marker(self.moving)
            return "break"
        if self.expanded:
            self.toggle_expand()
            return "break"

    def toggle_expand(self):
        self.expanded = not self.expanded
        if self.header is not None:
            if self.expanded:
                self.header.grid_remove()
            else:
                self.header.grid()
        self.filter = None
        self.layout_panels()
        self.canvas.focus_set()
        self.draw()

    def build_briefing(self, left):
        heading, _ = families(left)
        self.brief_title = panel.heading(left, "01", "Mission Briefing", warm=True)
        self.brief_title.pack(fill="x", pady=(0, 8))
        self.choice = ttk.Combobox(left, state="readonly", width=12, style="Map.TCombobox",
                                   font=(heading, -17, "bold"))
        self.choice.pack(fill="x")
        self.choice.bind("<<ComboboxSelected>>", self.select)
        self.choice.bind("<Configure>", lambda e: self.choice.configure(font=(heading, -14 if e.width < 285 else -17, "bold")))
        self.link_notice = ttk.Label(left, text="The match’s scenario is unavailable.",
                                     style="Map.CardFill.TLabel", wraplength=195)
        self.briefing_frame = ttk.Frame(left, style="CardFill.TFrame")
        self.briefing_frame.pack(fill="both", expand=True)
        self.location = ttk.Label(self.briefing_frame, style="Map.CardFill.TLabel")
        self.location.pack(fill="x", pady=7)
        self.location.bind("<Configure>", lambda e: self.location.configure(wraplength=max(120, e.width-6)))
        tabs = ttk.Frame(self.briefing_frame, style="CardFill.TFrame", height=40)
        tabs.pack(fill="x")
        tabs.pack_propagate(False)
        self.tabs = {}
        for key in ("overview", "objectives"):
            btn = ttk.Button(tabs, text=key.title(), style="Tab.MapTarget.TButton",
                             command=lambda tab=key: self.show_tab(tab))
            self.tabs[key] = btn
            btn.pack(side="left", fill="both", expand=True, padx=1)
        self.locator = ttk.Frame(self.briefing_frame, style="CardFill.TFrame")
        self.locator.pack(side="bottom", fill="x")
        self.locator_area = None
        self.briefing_frame.bind("<Configure>", self.resize_locator, add="+")
        body = ttk.Frame(self.briefing_frame, style="CardWell.TFrame", padding=4)
        body.pack(fill="both", expand=True, pady=(2, 0))
        self.briefing = tk.Text(body, width=8, height=1, wrap="word", background="#201F1D", foreground=INK,
                                borderwidth=0, highlightthickness=0, font=("Segoe UI", -16), padx=8, pady=5,
                                spacing3=4)
        scroll = ttk.Scrollbar(body, orient="vertical", command=self.briefing.yview)
        scroll.pack(side="right", fill="y")
        self.briefing.configure(yscrollcommand=scroll.set)
        self.briefing.pack(fill="both", expand=True)
        self.edit_area = ttk.Frame(left, style="CardFill.TFrame")
        self.build_marker_editor(self.edit_area)
        self.editor = self.build_editor(self.edit_area)
        self.hud_terrain = None
        self.terrain_hud = ttk.Frame(left, style="CardWell.TFrame", padding=8)
        self.rule_button = ttk.Button(self.terrain_hud, style="Map.TButton", command=self.close_rules)
        self.rule_button.pack(fill="x")
        self.terrain_rule_text = tk.Label(self.terrain_hud, background=panel.GLASS, foreground=INK,
                                          justify="left", font=("Segoe UI", -14), anchor="w")
        self.terrain_rule_text.pack(fill="x")
        self.terrain_rule_text.bind("<Configure>", lambda e: self.terrain_rule_text.configure(wraplength=max(140, e.width-6)))

    def show_tab(self, tab):
        self.show_terrain_rules(None)
        for key, btn in self.tabs.items():
            btn.state(["selected" if key == tab else "!selected"])
        self.briefing.configure(state="normal")
        self.briefing.delete("1.0", "end")
        self.briefing.insert("end", self.scenario[tab])
        self.briefing.configure(state="disabled")
        self.briefing.yview_moveto(0)

    def resize_locator(self, _event=None):
        if self.locator_area is not None:
            # Show five touch rows when possible, leaving room for the briefing.
            available = self.briefing_frame.winfo_height() - 220
            self.locator_area.configure(height=min(226, max(100, available)))

    def build_locator(self):
        self.locator_area = None
        for child in self.locator.winfo_children():
            child.destroy()
        self.locators.clear()
        targets = locator_entries(self.scenario)
        if not targets:
            return
        ttk.Label(self.locator, text="OBJECTIVE LOCATOR", style="MapMeta.TLabel").pack(anchor="w", pady=(9, 3))
        parent = self.locator
        if len(targets) > 4:
            self.locator_area = ttk.Frame(self.locator, style="CardFill.TFrame")
            self.locator_area.pack(fill="x")
            self.locator_area.pack_propagate(False)
            self.resize_locator()
            parent = panel.scroll_list(self.locator_area)
        for number, key, vp in targets:
            token = self.scenario["cells"][key]["token"]
            label = "Objective" if token == "objective" else "Special"
            icon = self.app.photos.get(scenario_token_art, TOKENS[token][1], 27)
            btn = ttk.Button(parent, text=f"  {label} {number}", image=icon, compound="left",
                             style="MapTarget.TButton", command=lambda dest=key: self.locate(dest))
            btn.pack(fill="x", pady=(3, 0), ipady=4)
            readout = panel.badge(btn, "MapValue.TLabel")
            btn.photo = icon
            readout.configure(text=hex_label(key) if vp is None else f"{hex_label(key)}   {vp} VP")
            btn.bind("<Configure>", lambda e, n=number, b=btn, name=label: b.configure(
                text=f"  {name if e.width > 240 else name[:3]} {n}"))
            self.locators[key] = btn

    def locate(self, key):
        self.show_terrain_rules(None)
        self.filter = None
        self.selected = key
        self.draw()

    def close_rules(self):
        self.filter = None
        self.draw()
        self.show_terrain_rules(None)

    def show_terrain_rules(self, terrain):
        if terrain == self.hud_terrain:
            return
        self.hud_terrain = terrain
        self.terrain_hud.pack_forget()
        if not self.editing:
            self.locator.pack_forget()
        if terrain is None:
            if not self.editing:
                self.locator.pack(side="bottom", fill="x", before=self.briefing.master)
            return
        self.rule_button.configure(text=SPECIAL_TERRAIN[terrain][0]+"    ×")
        self.terrain_rule_text.configure(text=SPECIAL_TERRAIN_RULES[terrain]+"\nCore Rules v1.2 · p. 39")
        self.terrain_hud.pack(side="bottom", fill="x", pady=(6, 0),
                              before=self.edit_area if self.editing else self.briefing_frame)

    def build_footer(self):
        self.footer = ttk.Frame(self.frame, style="Rail.TFrame", padding=(9, 7))
        self.footer.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        self.notice = None
        self.hint = ttk.Label(self.footer, style="MapMeta.Rail.TLabel", anchor="center")
        self.actions = ttk.Frame(self.footer, style="RailFill.TFrame", height=50)
        self.actions.pack(fill="x")
        self.actions.pack_propagate(False)

        def key(text, command, style="MapAction.TButton"):
            return ttk.Button(self.actions, text=text, command=command, style=style)

        self.import_button = key("Import", self.import_scenario)
        self.export_button = key("Export", self.export_scenario)
        self.undo_button = key("Undo", lambda: self.apply_history(self.undo_cells, self.redo_cells))
        self.redo_button = key("Redo", lambda: self.apply_history(self.redo_cells, self.undo_cells))
        self.erase_button = key("Erase", self.toggle_erase)
        self.update_history_buttons()
        self.expand_button = key("Expand Map", self.toggle_expand)
        self.edit_button = key("Edit Mode", self.start_edit, "Map.Card.Service.TButton")
        self.save_button = key("Save", self.save_edit, "Map.Card.Service.TButton")
        self.hazard = self.app.photos.get(hazard_mark)
        for button in (self.edit_button, self.save_button):
            button.configure(compound="left", image=self.hazard)
        self.cancel_button = key("Cancel", self.cancel_edit)
        self.delete_button = key("Delete", self.delete_edit, "Map.Danger.TButton")
        self.instrument = ttk.Frame(self.actions, style="Recess.TFrame", padding=(8, 2))
        self.instrument.pack(fill="both", expand=True, padx=6)
        self.coords = ttk.Label(self.instrument, style="Well.TLabel", font=(SCORE_FAMILY, -22), foreground=AMBER)
        self.coords.pack(side="left", padx=(1, 10))
        self.readout = ttk.Label(self.instrument, style="Well.TLabel", compound="left", font=(families(self.frame)[0], -15))
        self.readout.pack(fill="both", expand=True)
        self.readout.bind("<Configure>", lambda e: self.readout.configure(wraplength=max(80, e.width-36),
                                                                          font=("Segoe UI", -12 if e.width < 345 else -15)))
        self.footer.bind("<Configure>", self.layout_footer)
        self.layout_footer()

    def layout_footer(self, _event=None):
        compact = self.footer.winfo_width() < 1260
        for button in self.actions.pack_slaves():
            if button != self.instrument:
                button.pack_forget()
        self.hint.pack_forget()
        left = [self.import_button, self.export_button]
        right = [self.edit_button, self.expand_button]
        if self.editing:
            left.extend((self.undo_button, self.redo_button, self.erase_button))
            right = [self.save_button, self.cancel_button]
            if self.can_delete():
                right.append(self.delete_button)
        if self.editing or self.notice:
            self.hint.pack(fill="x", before=self.actions, pady=(0, 4))
        for side, buttons in (("left", left), ("right", right)):
            for button in buttons:
                button.configure(width=(6 if compact else 8) if self.editing else (11 if compact else 15))
                button.pack(side=side, fill="y", padx=3, before=self.instrument)

    @property
    def cells(self):
        return self.draft_cells if self.editing else self.scenario["cells"]

    @property
    def palette_id(self):
        return self.palette_choice.get().lower()

    @property
    def view_palette(self):
        return self.app.battlefield_palettes.get(self.scenario["id"], self.scenario["palette"])

    def build_marker_editor(self, parent):
        tabs = ttk.Frame(parent, style="CardFill.TFrame", height=42)
        tabs.pack(fill="x", pady=(0, 6))
        tabs.pack_propagate(False)
        self.edit_tabs = {}
        for tab in ("Markers", "Mission"):
            btn = ttk.Button(tabs, text=tab, style="Tab.MapTarget.TButton",
                             command=lambda name=tab: self.edit_tab(name))
            btn.pack(side="left", expand=True, fill="both", padx=1)
            self.edit_tabs[tab] = btn
        self.markers = ttk.Frame(parent, style="CardFill.TFrame")
        self.marker_help = ttk.Label(self.markers, style="Map.CardFill.TLabel", justify="left")
        self.marker_help.pack(fill="x", pady=(4, 9))
        self.marker_help.bind("<Configure>", lambda e: self.marker_help.configure(wraplength=max(140, e.width-4)))
        self.marker_list = panel.scroll_list(self.markers)
        self.marker_rows = {}

    def edit_tab(self, name):
        self.moving = None
        self.show_terrain_rules(None)
        for tab, button in self.edit_tabs.items():
            button.state(["selected" if name == tab else "!selected"])
        self.markers.pack_forget()
        self.editor.pack_forget()
        body = self.markers if name == "Markers" else self.editor
        body.pack(fill="both", expand=True)
        self.refresh_markers()

    def refresh_markers(self):
        keys = [key for token in NUMBERED_TOKENS for _, key, _ in objective_locations({"cells": self.cells}, token)]
        if keys != list(self.marker_rows):
            for child in self.marker_list.winfo_children():
                child.destroy()
            self.marker_rows.clear()
            for key in keys:
                row = ttk.Frame(self.marker_list, style="CardFill.TFrame", height=54)
                row.pack(fill="x", pady=(0, 6))
                row.pack_propagate(False)
                move = ttk.Button(row, style="Move.MapTarget.TButton", compound="left",
                                  command=lambda k=key: self.arm_marker(k))
                move.bind("<Configure>", lambda e: panel.marker_caption(e.widget))
                minus, plus = [ttk.Button(row, text=label, width=4, style="Step.MapKey.TButton",
                                          command=lambda k=key, d=delta: self.adjust_vp(k, d))
                               for label, delta in (("−", -1), ("+", 1))]
                value = ttk.Label(row, width=5, anchor="center", justify="center", style="Marker.MapValue.TLabel")
                for control in (plus, value, minus):
                    control.pack(side="right", fill="y")
                move.pack(fill="both", expand=True, padx=(0, 4))
                self.marker_rows[key] = move, minus, value, plus
        if not keys:
            help_text = "Place an Objective or Special Objective token on the map to edit it here."
        elif self.moving:
            help_text = f"Moving {hex_label(self.moving)}. Tap an empty hex, or tap the marker again to cancel."
        else:
            help_text = "Tap a marker, then an empty hex to move it. Use − and + to set VP. Tap − at 0 to clear."
        self.marker_help.configure(text=help_text)
        self.brush_hint()
        for key, (move, minus, value, _) in self.marker_rows.items():
            cell = self.cells[key]
            points = cell.get("objective_vp")
            label = "Objective" if cell["token"] == "objective" else "Special"
            icon = self.app.photos.get(scenario_token_art, TOKENS[cell["token"]][1], 23)
            move.photo = icon
            move.marker = label, cell["objective_number"], hex_label(key)
            panel.marker_caption(move)
            move.state(["selected" if self.moving == key else "!selected"])
            value.configure(text=f"{points if points is not None else '—'}\nVP")
            minus.state(["disabled" if points is None else "!disabled"])

    def arm_marker(self, key):
        cancel = self.moving == key
        self.choose_brush(None)
        self.show_terrain_rules(None)
        self.selected = key
        self.moving = None if cancel else key
        self.refresh_markers()
        self.canvas.focus_set()
        self.draw()

    def adjust_vp(self, key, delta):
        self.finish_terrain_stroke()
        self.moving = None
        self.selected = key
        before = deepcopy(self.cells)
        cell = self.cells[key]
        points = cell.get("objective_vp", 0) + delta
        if points < 0:
            cell.pop("objective_vp", None)
        else:
            cell["objective_vp"] = points
        self.record_edit(before)
        self.draw()

    def place_marker(self, destination):
        before = deepcopy(self.cells)
        try:
            move_objective(self.cells, self.moving, destination)
        except ValueError as error:
            self.marker_help.configure(text=str(error))
            return
        self.moving = None
        self.selected = destination
        self.show_terrain_rules(None)
        self.record_edit(before)
        self.refresh_markers()
        self.draw()

    def build_editor(self, parent):
        editor = ttk.Frame(parent, style="PanelFill.TFrame")
        editor.columnconfigure(0, weight=1)
        self.fields = {}
        for index, (label, key) in enumerate(MISSION_FIELDS):
            row = 2 * index
            ttk.Label(editor, text=label, style="Panel.FieldLabel.TLabel").grid(
                row=row, column=0, columnspan=2, sticky="w", pady=(4, 2),
            )
            if key in ("name", "location"):
                field = ttk.Entry(editor, width=10, style="Map.TEntry")
                field.grid(row=row + 1, column=0, columnspan=2, sticky="ew")
            else:
                field = tk.Text(editor, width=10, height=1, wrap="word", undo=True, background=CELL,
                                foreground=INK, insertbackground=AMBER, borderwidth=0, highlightthickness=1,
                                highlightbackground=BORDER, highlightcolor=FOCUS,
                                font=("Segoe UI", 10), padx=6, pady=4)
                field.configure(cursor=app_cursor(field, "ibeam"))
                field.grid(row=row + 1, column=0, sticky="nsew")
                scrollbar = ttk.Scrollbar(editor, orient="vertical", command=field.yview)
                scrollbar.grid(row=row + 1, column=1, sticky="ns")
                field.configure(yscrollcommand=scrollbar.set)
                editor.rowconfigure(row + 1, weight=1)
            from .dialogs import touch_keyboard
            touch_keyboard(field, label, multiline=isinstance(field, tk.Text))
            self.fields[key] = field
        return editor

    def build_palette(self, parent):
        self.palette = tk.Canvas(parent, width=1, height=1, background=PANEL, highlightthickness=0)
        self.palette.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=self.palette.yview)
        self.palette.configure(yscrollcommand=lambda first, last: overflow_scrollbar(scrollbar, first, last))
        content = ttk.Frame(self.palette, style="PanelFill.TFrame")
        mount = self.palette.create_window(0, 0, window=content, anchor="nw")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(2, weight=1, minsize=62)
        content.rowconfigure(4, weight=2, minsize=92)
        content.rowconfigure(6, weight=4, minsize=184)
        strip = panel.heading(content, "02", "Terrain")
        strip.grid(row=0, column=0, sticky="ew")
        self.tools_label = ttk.Label(strip, style="SortieMeta.TLabel", text="MAP KEY")
        self.tools_label.pack(side="right")
        palette = ttk.Frame(content, style="PanelFill.TFrame")
        palette.grid(row=1, column=0, sticky="ew", pady=4)
        ttk.Label(palette, text="PALETTE", style="MapMeta.Panel.TLabel").pack(side="left", padx=5)
        self.palette_choice = ttk.Combobox(palette, state="readonly", width=6, style="Map.TCombobox",
                                           font=(families(parent)[0], -16), values=[name.title() for name in PALETTES])
        self.palette_choice.pack(side="left", fill="x", expand=True)
        self.palette_choice.bind("<<ComboboxSelected>>", self.choose_palette)
        for i, (layer, title, entries) in enumerate((
                ("terrain", "Terrain", TERRAIN), ("special_terrain", "Special Terrain", SPECIAL_TERRAIN),
                ("token", "Tokens", TOKENS))):
            if i:
                strip = panel.heading(content, f"{i+2:02d}", title)
                strip.grid(row=2*i+1, column=0, sticky="ew", pady=(4, 3))
                if layer == "token":
                    ttk.Label(strip, text="ON MAP", style="SortieMeta.TLabel").pack(side="right")
            group = ttk.Frame(content, style="PanelFill.TFrame")
            group.grid(row=2*i+2, column=0, sticky="nsew")
            columns = 2 if i else 3
            group.columnconfigure(tuple(range(columns)), weight=1, uniform="pad")
            for j, (key, entry) in enumerate(entries.items()):
                row, col = divmod(j, columns)
                group.rowconfigure(row, weight=1, uniform="pads")
                zone = ttk.Frame(group, style="PanelFill.TFrame", width=1, height=1)
                zone.grid(row=row, column=col, sticky="nsew", padx=3, pady=3)
                zone.pack_propagate(False)
                pair = layer, key
                button = ttk.Button(zone, compound="left" if i else "top",
                                    style="MapKey.TButton", command=lambda brush=pair: self.choose_brush(brush))
                button.title = label = entry[0] if i else entry
                button.configure(text=label)
                button.pack(fill="both", expand=True)
                if layer == "token":
                    self.counts[key] = panel.badge(button, "MapCount.TLabel")
                self.brushes[pair] = button
                button.bind("<FocusIn>", self.show_focused_brush)
                button.bind("<MouseWheel>", self.scroll_palette)

        def resize(event):
            height = max(event.height, content.winfo_reqheight())
            self.palette.itemconfigure(mount, width=event.width, height=height)
            self.palette.configure(scrollregion=(0, 0, event.width, height))
            compact = event.width < 337 or event.height < 620
            for (layer, key), button in self.brushes.items():
                label = button.title
                if layer == "terrain" and event.width < 247 and key == "ground":
                    label = "Ground"
                if layer != "terrain":
                    renderer = scenario_token_art if layer == "token" else published_token_art
                    entry = (TOKENS if layer == "token" else SPECIAL_TERRAIN)[key]
                    button.photo = self.app.photos.get(renderer, entry[1], 20 if event.width < 245 else 28)
                    button.configure(image=button.photo)
                if layer == "special_terrain" and event.width < 245 and key == "impassable_terrain":
                    label = "Impassable"
                if layer != "terrain" and (compact or len(label) > 10):
                    label = label.replace(" ", "\n", 1)
                button.configure(text=label, style=("Small." if compact else "") +
                                 ("Terrain." if layer == "terrain" else "")+"MapKey.TButton")

        self.palette.bind("<Configure>", resize)
        self.palette.bind("<MouseWheel>", self.scroll_palette)
        content.bind("<MouseWheel>", self.scroll_palette)

    def scroll_palette(self, event):
        self.palette.yview_scroll(-int(event.delta / 120), "units")
        return "break"

    def show_focused_brush(self, event):
        button = event.widget
        top = button.winfo_rooty() - self.palette.winfo_rooty()
        if top < 0 or top + button.winfo_height() > self.palette.winfo_height():
            self.palette.yview_moveto(self.palette.canvasy(top) / self.palette.bbox("all")[3])

    def show_palette(self, palette_id):
        self.palette_choice.set(palette_id.title())
        for key, color in PALETTES[palette_id].items():
            button = self.brushes["terrain", key]
            button.photo = self.app.photos.get(terrain_swatch, color)
            button.configure(image=button.photo)

    def choose_palette(self, _event):
        self.finish_terrain_stroke()
        if not self.editing:
            self.app.battlefield_palettes[self.scenario["id"]] = self.palette_id
        self.show_palette(self.palette_id)
        self.draw()

    def refresh_scenarios(self, selected_id):
        self.scenarios, labels = scenario_choices(self.app.store)
        positions = {scenario["id"]: index for index, (scenario, _) in enumerate(self.scenarios)}
        linked_id = self.app.match.scenario_id if self.app.match is not None else None
        if linked_id and linked_id not in positions:
            self.link_notice.pack(before=self.choice, anchor="w", padx=3, pady=(0, 5))
        else:
            self.link_notice.pack_forget()
        self.choice.configure(values=[*labels, NEW_SCENARIO])
        self.choice.current(positions.get(selected_id, positions.get(linked_id, 0)))
        self.select()

    def select(self, _event=None):
        index = self.choice.current()
        if index == len(self.scenarios):
            blank_fields = {field: "" for _, field in MISSION_FIELDS}
            self.scenario = dict(id=None, palette=DEFAULT_PALETTE,
                                 cells={key: {"terrain": "ground"} for key in HEX_KEYS}, **blank_fields)
            self.revision = 0
            self.selected = HEX_KEYS[0]
            self.show_palette(self.view_palette)
            self.start_edit()
            self.fields["name"].focus_set()
            return
        scenario, self.revision = self.scenarios[index]
        self.scenario = with_objective_scores(scenario)
        self.app.battlefield_scenario = self.scenario["id"]
        self.show_palette(self.view_palette)
        self.location.configure(text=self.scenario["location"])
        self.filter = None
        self.build_locator()
        self.show_tab("overview")
        self.selected = next(iter(self.locators), HEX_KEYS[0])
        self.draw()

    def start_edit(self):
        if self.expanded:
            self.toggle_expand()
        self.filter = None
        self.show_terrain_rules(None)
        self.draft_cells = deepcopy(self.scenario["cells"])
        for key, widget in self.fields.items():
            if isinstance(widget, tk.Text):
                widget.delete("1.0", "end")
                widget.insert("end", self.scenario[key])
                widget.edit_reset()
            else:
                widget.delete(0, "end")
                widget.insert(0, self.scenario[key])
                widget.xview_moveto(0)
        self.choice.state(["disabled"])
        self.choice.pack_forget()
        self.briefing_frame.pack_forget()
        self.edit_area.pack(fill="both", expand=True)
        self.edit_tab("Markers" if self.scenario["id"] else "Mission")
        self.palette.yview_moveto(0)
        self.layout_footer()
        self.choose_brush(None)
        self.canvas.focus_set()
        self.draw()

    def toggle_erase(self):
        self.finish_terrain_stroke()
        if self.moving:
            self.moving = None
            self.refresh_markers()
        self.erasing = not self.erasing
        self.erase_button.configure(style="Map.Card.Service.TButton" if self.erasing else "MapAction.TButton")
        self.brush_hint()

    def choose_brush(self, brush):
        if not self.editing:
            self.filter = None if self.filter == brush else brush
            if self.filter:
                layer, value = brush
                found = next((k for k, c in self.cells.items() if c.get(layer) == value), None)
                if found:
                    self.selected = found
                else:
                    self.filter = None
            terrain = brush[1] if brush[0] == "special_terrain" and (self.filter or not any(
                c.get("special_terrain") == brush[1] for c in self.cells.values())) else None
            self.show_terrain_rules(terrain)
            self.draw()
            return
        self.finish_terrain_stroke()
        if self.moving:
            self.moving = None
            self.refresh_markers()
        if self.erasing:
            self.toggle_erase()
        self.brush = brush
        self.brush_hint()
        self.refresh_keys()

    def brush_hint(self):
        layer = self.brush[0] if self.brush else "terrain"
        if self.moving:
            hint = f"Move {hex_label(self.moving)} to an empty hex. Press Esc to cancel."
        elif self.erasing:
            hint = "Tap to remove a token." if layer == "token" else "Drag to clear " + layer.replace("_", " ") + "."
        elif self.brush is None:
            hint = "Choose a brush. Right-drag to reset terrain."
        else:
            label = self.brushes[self.brush].title
            hint = label + ("  ·  Tap to place  ·  Right-click to remove" if layer == "token"
                            else "  ·  Drag to paint  ·  Right-drag to erase")
        self.hint.configure(text=hint)

    def refresh_keys(self):
        active = self.brush if self.editing else self.filter
        self.tools_label.configure(text="BRUSHES" if self.editing else "HIGHLIGHT" if active else "MAP KEY")
        for pair, button in self.brushes.items():
            button.state(["selected" if active == pair else "!selected"])
        counts = Counter(c.get("token") for c in self.cells.values())
        for key, badge in self.counts.items():
            badge.configure(text=f"{counts[key]:02d}")
        for key, button in self.locators.items():
            button.state(["selected" if key == self.selected else "!selected"])

    def mission_fields(self):
        return {key: widget.get("1.0", "end-1c") if isinstance(widget, tk.Text) else widget.get().strip()
                for key, widget in self.fields.items()}

    def can_leave(self):
        if not self.editing:
            return True
        changed = self.draft_cells != self.scenario["cells"] or self.palette_id != self.view_palette or any(
            self.scenario[key] != value for key, value in self.mission_fields().items()
        )
        return not changed or messagebox.askokcancel(
            "Discard scenario edits?", "Leave Edit Mode and discard the unsaved changes?",
            parent=self.frame, icon="warning", default="cancel",
        )

    def cancel_edit(self):
        if self.can_leave():
            self.end_edit(self.app.battlefield_scenario)

    def end_edit(self, selected_id):
        self.choose_brush(None)
        self.show_terrain_rules(None)
        self.stop_token_placement()
        self.draft_cells = None
        self.undo_cells.clear()
        self.redo_cells.clear()
        self.update_history_buttons()
        self.choice.state(["!disabled"])
        self.edit_area.pack_forget()
        self.choice.pack(fill="x")
        self.locator.pack(side="bottom", fill="x", before=self.briefing.master)
        self.briefing_frame.pack(fill="both", expand=True)
        self.palette.yview_moveto(0)
        self.layout_footer()
        self.refresh_scenarios(selected_id)
        self.edit_button.focus_set()

    def draft_scenario(self):
        fields = self.mission_fields()
        for label, key in MISSION_FIELDS:
            if not fields[key].strip():
                messagebox.showerror("Scenario needs more information", f"Enter the {label.lower()}.", parent=self.frame)
                self.edit_tab("Mission")
                self.fields[key].focus_set()
                return None
        scenario_id = self.scenario["id"] if self.revision else f"{LOCAL_SCENARIO_PREFIX}{uuid4().hex}"
        return dict(id=scenario_id, palette=self.palette_id, cells=self.draft_cells, **fields)

    def save_edit(self):
        scenario = self.draft_scenario()
        if scenario is None:
            return
        try:
            self.app.store.save_scenario(scenario, self.revision)
        except (sqlite3.Error, SaveConflict) as error:
            messagebox.showerror("Could not save scenario", str(error), parent=self.frame)
            return
        self.app.battlefield_palettes.pop(scenario["id"], None)
        self.end_edit(scenario["id"])

    def file_notice(self, message):
        if self.notice:
            self.footer.after_cancel(self.notice)
        self.hint.configure(text=message)

        def dismiss():
            self.notice = None
            if self.editing:
                self.brush_hint()
            else:
                self.hint.pack_forget()

        self.notice = self.footer.after(3500, dismiss)
        self.layout_footer()

    def import_scenario(self):
        filename = filedialog.askopenfilename(title="Import scenario", parent=self.frame, filetypes=SCENARIO_FILE_TYPES)
        if not filename:
            return
        try:
            scenario = read_scenario_file(Path(filename))
        except (OSError, ValueError, RecursionError) as error:
            messagebox.showerror("Could not import scenario", str(error), parent=self.frame)
            return
        if not self.can_leave():
            return
        scenario_id = f"{LOCAL_SCENARIO_PREFIX}{uuid4().hex}"
        scenario["id"] = scenario_id
        try:
            self.app.store.save_scenario(scenario, 0)
        except (sqlite3.Error, ValueError) as error:
            messagebox.showerror("Could not import scenario", str(error), parent=self.frame)
            return
        if self.editing:
            self.end_edit(scenario_id)
        else:
            self.refresh_scenarios(scenario_id)
        self.file_notice(f'Imported {scenario["name"]}.')

    def export_scenario(self):
        scenario = self.draft_scenario() if self.editing else dict(self.scenario, palette=self.palette_id)
        if scenario is None:
            return
        filename = filedialog.asksaveasfilename(
            title="Export scenario", parent=self.frame, defaultextension=".json",
            initialfile="scenario.json", filetypes=SCENARIO_FILE_TYPES,
        )
        if not filename:
            return
        try:
            write_scenario_file(Path(filename), scenario)
        except (OSError, ValueError) as error:
            messagebox.showerror("Could not export scenario", str(error), parent=self.frame)
            return
        self.file_notice(f"Exported {Path(filename).name}.")

    def can_delete(self):
        return self.editing and self.revision > 0 and self.scenario["id"].startswith(LOCAL_SCENARIO_PREFIX)

    def delete_edit(self):
        if not self.can_delete():
            return
        if not messagebox.askyesno(
            "Delete local scenario?", f'Delete “{self.scenario["name"]}” permanently?',
            parent=self.frame, icon="warning", default="no",
        ):
            return
        try:
            self.app.store.delete_scenario(self.scenario["id"], self.revision)
        except (sqlite3.Error, ValueError) as error:
            messagebox.showerror("Could not delete scenario", str(error), parent=self.frame)
            return
        self.app.battlefield_palettes.pop(self.scenario["id"], None)
        self.end_edit(None)

    def move(self, event):
        self.filter = None
        step = -1 if event.keysym in ("Left", "Up") else 1
        row, column = map(int, self.selected.split("-"))
        if event.keysym in ("Up", "Down"):
            row += step
        else:
            column = max(1, min(len(HEX_COLUMN_LENGTHS), column + step))
        row = max(1, min(HEX_COLUMN_LENGTHS[column - 1], row))
        self.selected = f"{row:02}-{column:02}"
        self.draw(inspect_cell=True)
        return "break"

    def hex_at(self, x, y):
        items = self.canvas.find_overlapping(x, y, x, y)
        for item in reversed(items):
            tags = self.canvas.gettags(item)
            if "hex" in tags:
                return tags[0]
        return None

    def brush_change(self, clear):
        if not clear and not self.erasing:
            return self.brush
        layer = self.brush[0] if self.brush else "terrain"
        return layer, "ground" if layer == "terrain" else None

    def paint_cell(self, key, change):
        layer, value = change
        if layer == "token":
            return set_scenario_token(self.draft_cells, key, value)
        cell = self.draft_cells[key]
        if cell.get(layer) == value:
            return False
        if value is None:
            del cell[layer]
        else:
            cell[layer] = value
        return True

    def inspect(self, event, *, clear=False):
        if clear and not self.editing:
            return
        self.canvas.focus_set()
        self.finish_terrain_stroke()
        if self.moving:
            key = self.hex_at(event.x, event.y)
            if key:
                self.place_marker(self.moving if clear else key)
            return
        change = self.brush_change(clear)
        if self.editing and change is not None and change[0] != "token":
            self.terrain_stroke = TerrainStroke(clear, change, (event.x, event.y), deepcopy(self.draft_cells))
        key = self.hex_at(event.x, event.y)
        if key is not None:
            self.filter = None
            self.selected = key
            self.paint_selected(clear=clear, part_of_stroke=self.terrain_stroke is not None)

    def drag_terrain(self, event, *, clear):
        stroke = self.terrain_stroke
        if stroke is None or stroke.clear != clear:
            return
        start_x, start_y = stroke.point
        stroke.point = event.x, event.y
        dx, dy = event.x - start_x, event.y - start_y
        # Sample between events so a quick swipe paints the intervening hexes.
        steps = max(1, math.ceil(math.hypot(dx, dy) / 4))
        previous_selection = self.selected
        changed = False
        for step in range(1, steps + 1):
            fraction = step / steps
            key = self.hex_at(start_x + dx * fraction, start_y + dy * fraction)
            if key is None:
                continue
            self.selected = key
            if self.paint_cell(key, stroke.change):
                changed = True
        if changed or self.selected != previous_selection:
            self.draw(inspect_cell=True)

    def end_terrain_stroke(self, event, *, clear):
        if self.terrain_stroke is not None and self.terrain_stroke.clear == clear:
            self.drag_terrain(event, clear=clear)
            self.finish_terrain_stroke()

    def finish_terrain_stroke(self):
        if self.terrain_stroke is not None:
            before = self.terrain_stroke.before
            self.terrain_stroke = None
            self.record_edit(before)

    def update_history_buttons(self):
        if self.editing:
            self.moving = None
            self.refresh_markers()
        self.undo_button.state(["!disabled" if self.undo_cells else "disabled"])
        self.redo_button.state(["!disabled" if self.redo_cells else "disabled"])

    def record_edit(self, before):
        if before != self.draft_cells:
            self.undo_cells.append(before)
            self.redo_cells.clear()
            self.update_history_buttons()

    def apply_history(self, source, target):
        self.finish_terrain_stroke()
        if source:
            self.stop_token_placement()
            target.append(self.draft_cells)
            self.draft_cells = source.pop()
            self.update_history_buttons()
            self.draw(inspect_cell=True)

    def paint_selected(self, *, clear=False, part_of_stroke=False):
        if self.moving:
            self.place_marker(self.moving if clear else self.selected)
            return "break"
        change = self.brush_change(clear)
        placed_token = None
        if self.editing and change is not None:
            if not part_of_stroke:
                self.finish_terrain_stroke()
                before = deepcopy(self.draft_cells)
            try:
                changed = self.paint_cell(self.selected, change)
            except ValueError as error:
                self.hint.configure(text=str(error))
            else:
                if not part_of_stroke:
                    self.record_edit(before)
                if changed and change[0] == "token":
                    if change[1] in NUMBERED_TOKENS:
                        self.edit_tab("Markers")
                    self.brush_hint()
                    self.stop_token_placement()
                    placed_token = change[1]
        self.draw(inspect_cell=True)
        if placed_token is not None:
            self.placement_job = self.canvas.after_idle(self.animate_token_placement, self.selected, placed_token)
        return "break"

    def stop_token_placement(self, _event=None):
        if self.placement_job is not None:
            self.canvas.after_cancel(self.placement_job)
            self.placement_job = None
        self.placement_photos = ()

    def animate_token_placement(self, key, token, frame=0):
        self.placement_job = None
        canvas = self.canvas
        canvas.delete("token-puff")
        if not self.editing or self.cells[key].get("token") != token:
            self.placement_photos = ()
            return
        item = next((item for item in canvas.find_withtag(key) if "hex-token" in canvas.gettags(item)), None)
        if item is None:
            self.placement_photos = ()
            return
        if frame == len(PLACEMENT_SCALES) - 1:
            canvas.itemconfigure(item, image=self.map_photos[token])
            self.placement_photos = ()
            return

        size = self.map_token_size
        scaled = round(size * PLACEMENT_SCALES[frame])
        image = self.app.photos.get(map_token_art, TOKENS[token][1], scaled)
        puff = self.app.photos.get(token_puff_art, size, frame / (len(PLACEMENT_SCALES) - 1))
        self.placement_photos = (image, puff)
        canvas.itemconfigure(item, image=image)
        x, y = canvas.coords(item)
        dust = canvas.create_image(x, y + size * .10, image=puff, tags=("token-puff", "battlefield"))
        canvas.tag_lower(dust, item)
        self.placement_job = canvas.after(30, self.animate_token_placement, key, token, frame + 1)

    def draw_objective_number(self, key, number, x, y, icon_size):
        label = str(number)
        x += icon_size * .27
        y += icon_size * .18
        half_width = (self.objective_font.measure(label) + 4) / 2
        half_height = (self.objective_font.metrics("linespace") + 1) / 2
        tags = (key, "hex-objective-number", "battlefield")
        self.canvas.create_rectangle(x - half_width, y - half_height, x + half_width, y + half_height,
                                     fill=CELL, outline=BORDER, tags=tags)
        self.canvas.create_text(x, y, text=label, fill=AMBER, font=self.objective_font, tags=tags)

    def draw(self, event=None, *, inspect_cell=False):
        if event is not None and event.type == tk.EventType.Configure:
            self.finish_terrain_stroke()
        canvas = self.canvas
        canvas.delete("battlefield")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 100 or height < 100:
            return
        top, bottom = 25, height-25
        map_height = bottom-top
        width_in_radii = 2 + 1.5 * (len(HEX_COLUMN_LENGTHS) - 1)
        height_in_radii = max(HEX_COLUMN_LENGTHS) * math.sqrt(3)
        radius = max(1, min((width - 84) / width_in_radii, map_height / height_in_radii))
        # The reference uses a 4px stroke on a hex with a 40px radius.
        divider_width = max(2, round(radius / 10))
        step = math.sqrt(3) * radius
        ox = (width - width_in_radii * radius) / 2 + radius
        oy = (top + bottom - height_in_radii * radius) / 2 + step / 2
        panel.graduations(canvas, ox, oy, radius, step, HEX_COLUMN_LENGTHS, self.selected)
        vertices = ((radius, 0), (radius / 2, step / 2), (-radius / 2, step / 2),
                    (-radius, 0), (-radius / 2, -step / 2), (radius / 2, -step / 2))
        icon_size = max(12, round(radius * 1.27 / 2) * 2)
        self.map_token_size = icon_size
        objective_size = -max(8, round(icon_size * .46))
        if self.objective_font.cget("size") != objective_size:
            self.objective_font.configure(size=objective_size)
        self.map_photos = {key: self.app.photos.get(map_token_art, artwork, icon_size)
                           for key, (_, artwork) in TOKENS.items()}
        decals = {cell["special_terrain"] for cell in self.cells.values() if cell.get("special_terrain")}
        decal_size = max(1, round(radius * 2))
        self.decal_photos = {key: self.app.photos.get(published_token_art, SPECIAL_TERRAIN[key][1], decal_size)
                             for key in decals}
        colors = PALETTES[self.palette_id]
        if self.filter:
            self.shade = self.app.photos.get(panel.shade, round(2*radius), round(step))
        for key, cell in self.cells.items():
            row, col = (int(part) for part in key.split("-"))
            x = ox + (col - 1) * 1.5 * radius
            y = oy + (row - 1 + (.5 if col % 2 == 0 else 0)) * step
            points = [value for dx, dy in vertices for value in (x + dx, y + dy)]
            canvas.create_polygon(points, fill=colors[cell["terrain"]], tags=(key, "hex", "battlefield"))
            draw_ground_stars(canvas, self.palette_id, cell["terrain"], key, x, y, radius)
            decal = self.decal_photos.get(cell.get("special_terrain"))
            if decal is not None:
                canvas.create_image(x, y, image=decal, tags=(key, "hex-decal", "battlefield"))
            if self.filter and cell.get(self.filter[0]) != self.filter[1]:
                canvas.create_image(x, y, image=self.shade, tags=("shade", "battlefield"))
            selected = key == self.selected
            canvas.create_polygon(
                points, fill="", outline=HEX_SELECTION if selected else HEX_DIVIDER, joinstyle="round",
                width=divider_width + 1 if selected else divider_width,
                tags=("battlefield", "hex-selection" if selected else "hex-divider"),
            )
            if cell.get("token"):
                canvas.create_image(x, y, image=self.map_photos[cell["token"]],
                                    tags=(key, "hex-token", "battlefield"))
                if cell["token"] in NUMBERED_TOKENS:
                    self.draw_objective_number(key, cell["objective_number"], x, y, icon_size)
        # Decals cover elevation fills. Grid lines, selection and gameplay tokens sit above them.
        for layer in ("hex-decal", "hex-divider", "hex-token", "hex-objective-number", "shade", "hex-selection"):
            canvas.tag_raise(layer)
        cell = self.cells[self.selected]
        if inspect_cell:
            self.show_terrain_rules(cell.get("special_terrain"))
        token = TOKENS[cell["token"]][0] if cell.get("token") else "No token"
        if cell.get("token") in NUMBERED_TOKENS:
            token += f" {cell['objective_number']}"
            if "objective_vp" in cell:
                token += f" · {cell['objective_vp']} VP"
        self.detail_photo = (self.app.photos.get(scenario_token_art, TOKENS[cell["token"]][1], 28)
                             if cell.get("token") else None)
        self.coords.configure(text=hex_label(self.selected))
        details = [TERRAIN[cell["terrain"]]]
        if cell.get("special_terrain"):
            details.append(SPECIAL_TERRAIN[cell["special_terrain"]][0])
        details.append(token)
        self.readout.configure(text="  ·  ".join(details), image=self.detail_photo or "")
        self.refresh_keys()
