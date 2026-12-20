import sqlite3
import tkinter as tk
from copy import deepcopy
from functools import partial
from tkinter import font, ttk

from .artwork import PhotoCache, decal_art, objective_art, round_arrow_art
from .attacks import load_attacks
from .board import Timeline, fit_text
from .card_panel import PLATE, install_card_styles
from .touch_cards import TouchCardPreview as CardPreview, TouchHangar as Hangar
from .battlefield import BattlefieldScreen
from .catalog import ROUNDS, load_remote_weapons, load_tactics, load_unit_forms
from Video.playback import DeploymentOverlay
from .dialogs import (
    Dialog, SetupScreen, messagebox, show_card, show_finish, show_history,
    table,
)
from .touch_actions import TouchDicePrompt as DicePrompt, TouchTimelineAction as TimelineActionDialog
from .touch_service import TouchUnitDialog as UnitDialog
from .touch_scores import TouchScoreDialog as ScoreDialog
from .touch_scores_panel import PlayerScorePanel
from .match import GARRISON_DEFEAT, GARRISON_RESCUE, UNIT_DEFEAT
from .scenarios import load_scenarios
from .storage import SaveConflict
from .tactics import TacticsScreen
from .theme import (
    AMBER, FooterButton,
    BATTLEFIELD, CELL, DANGER, DISABLED, INK, HANGARS, MATCH_CONSOLE, MISSION_SORTIE, MUTED, PRODUCT, READY, TACTICS, app_cursor, draw_phase_led,
    families, leave_fullscreen, nameplate, panel_heading, setup_theme,
)
from .workspace import Workspace


MATCH_SECTION_GAP = 11
FULL_PHASE_BANK = 5


def shortened(text, limit):
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def score_text(points):
    return f"{points:02d}"


class Companion:
    def __init__(self, root, catalog, store):
        self.root = root
        self.deployment = DeploymentOverlay(root, self.card_screen_bounds)
        self.photos = PhotoCache(root)
        self.catalog = catalog
        self.attacks = load_attacks(catalog)
        self.remote_weapons = load_remote_weapons(catalog)
        self.unit_forms = load_unit_forms(catalog)
        self.tactics = load_tactics()
        self.official_titles = {s["id"]: s["name"] for s in load_scenarios()}
        self.store = store
        self.match, self.revision = store.load()
        self.battlefield_scenario = self.match.scenario_id if self.match is not None else None
        self.battlefield_palettes = {}
        self.view = None
        self.active_workspace = MATCH_CONSOLE if self.match is not None else MISSION_SORTIE
        self.setup_return = None
        self.tactics_screen = None
        self.battlefield_screen = None
        self.selected_id = None
        self.feedback = tk.StringVar(master=root, value="●  Local autosave")
        self.feedback_style = "Saved.TLabel"
        self.feedback_label = None
        root.title(PRODUCT)
        setup_theme(root)
        self.workspace = Workspace(root)
        screen_width, screen_height = root.winfo_screenwidth(), root.winfo_screenheight()
        width = min(1700, screen_width - 54)
        height = min(930, screen_height - 90)
        x = (screen_width - width) // 2
        y = (screen_height - height - 76) // 2
        root.geometry(f"{width}x{height}+{x}+{y}")
        root.minsize(min(1020, width), min(595, height))
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<Escape>", self.escape)
        self.render()

    def close(self):
        if self.battlefield_screen is not None and not self.battlefield_screen.can_leave():
            return
        self.deployment.stop()
        self.store.close()
        self.root.destroy()

    def render(self):
        self.tactics_screen = None
        self.battlefield_screen = None
        if self.view is None:
            self.view = self.workspace.layer(self.root)
            self.view.pack(fill="both", expand=True, padx=15, pady=(10, 8))
            self.view.columnconfigure(0, weight=1)
        else:
            for child in self.view.winfo_children():
                child.destroy()
        self.view.rowconfigure((1, 2, 3), weight=0, minsize=0)
        navigation = {MISSION_SORTIE: self.open_setup, TACTICS: lambda: self.switch_workspace(TACTICS)}
        navigation[BATTLEFIELD] = lambda: self.switch_workspace(BATTLEFIELD)
        if self.match is not None:
            navigation[MATCH_CONSOLE] = lambda: self.switch_workspace(MATCH_CONSOLE)
        active = self.active_workspace
        header_gap = MATCH_SECTION_GAP if active == MATCH_CONSOLE else 6
        nameplate(self.view, active or MISSION_SORTIE, navigation).grid(
            row=0, column=0, sticky="ew", pady=(0, header_gap),
        )
        if active != MATCH_CONSOLE:
            self.view.rowconfigure(1, weight=1)
        if active == TACTICS:
            self.tactics_screen = TacticsScreen(self.view, self)
            self.tactics_screen.show()
            return
        if active == BATTLEFIELD:
            self.battlefield_screen = BattlefieldScreen(self.view, self)
            return
        if active == MISSION_SORTIE:
            SetupScreen(self.view, self).show()
            return
        if active is None:
            self.welcome()
            return

        if all(unit.id != self.selected_id for unit in self.match.units):
            self.selected_id = self.match.units[0].id
        self.view.rowconfigure(2, weight=4, minsize=215)
        self.view.rowconfigure(3, weight=10, minsize=115)
        self.scoreboard()
        self.timeline()
        self.hangars()
        self.action_bar()

    def open_setup(self):
        self.switch_workspace(MISSION_SORTIE)

    def cancel_setup(self):
        self.switch_workspace(self.setup_return)

    def switch_workspace(self, workspace):
        if self.active_workspace == workspace:
            return
        if self.battlefield_screen is not None and not self.battlefield_screen.can_leave():
            return
        if workspace == MISSION_SORTIE:
            self.setup_return = self.active_workspace
        self.active_workspace = workspace
        self.deployment.stop()
        self.render()

    def escape(self, _event):
        if self.tactics_screen is not None and self.tactics_screen.escape():
            return "break"
        if leave_fullscreen(self.root):
            return "break"
        if self.battlefield_screen is not None and self.battlefield_screen.editing:
            self.battlefield_screen.cancel_edit()
            return "break"
        if self.active_workspace == MISSION_SORTIE:
            self.cancel_setup()
            return "break"

    def welcome(self):
        panel = ttk.Frame(self.view, style="Panel.TFrame", padding=24)
        panel.grid(row=1, column=0, sticky="nsew")
        panel.rowconfigure(0, weight=1)
        panel.columnconfigure(0, weight=1)
        content = ttk.Frame(panel, style="PanelFill.TFrame")
        content.grid(row=0, column=0)
        ttk.Label(content, text=MISSION_SORTIE, style="Result.TLabel").pack(anchor="w")
        ttk.Label(
            content, text="Start a match to unlock Match Console and Service Bay.",
            style="PanelMuted.TLabel",
        ).pack(anchor="w", pady=(5, 15))
        ttk.Button(
            content, text=f"Open {MISSION_SORTIE}", style="Primary.TButton", command=self.open_setup,
        ).pack(anchor="w")

    def announce(self, message, style="Saved.TLabel"):
        self.feedback.set(message)
        if self.feedback_style != style:
            self.feedback_style = style
            if self.feedback_label is not None and self.feedback_label.winfo_exists():
                self.feedback_label.configure(style=style)

    def action_bar(self):
        bar = ttk.Frame(self.view, style="Rail.TFrame", padding=(7, 3))
        bar.grid(row=4, column=0, sticky="ew", pady=(MATCH_SECTION_GAP, 0))
        actions = [("New Match", self.open_setup, "Compact.TButton"),
                   ("VP History", lambda: show_history(self), "Compact.TButton"),
                   ("Undo", self.undo, "Compact.TButton"),
                   ("Roll D10s", lambda: DicePrompt(self.root), "Compact.TButton")]
        if self.match.winner is None:
            actions.insert(0, ("Finish Match", lambda: show_finish(self), "Danger.TButton"))
        for text, action, style in actions:
            button = FooterButton(bar, text=text, style=style, command=action)
            button.pack(side="right", padx=(4, 0))
            if text == "Undo":
                self.undo_button = button
                button.state(["!disabled"] if self.store.can_undo() else ["disabled"])
        self.feedback_label = ttk.Label(bar, textvariable=self.feedback, style=self.feedback_style)
        self.feedback_label.pack(side="left", fill="x", expand=True)

    def scoreboard(self):
        board = self.workspace.layer(self.view)
        board.grid(row=1, column=0, sticky='ew', pady=(0, MATCH_SECTION_GAP))
        board.columnconfigure((0, 2), weight=1, uniform='scores')
        board.columnconfigure(1, minsize=260)
        self.score_panels = [PlayerScorePanel(board, self, side) for side in (0, 1)]
        for side, panel in enumerate(self.score_panels):
            panel.grid(row=0, column=side * 2, sticky='nsew')
        self.score_readouts = [panel.score for panel in self.score_panels]
        center = ttk.Frame(board, style='Panel.TFrame', padding=(8, 5))
        center.grid(row=0, column=1, sticky='nsew', padx=8)
        if self.match.winner is None:
            self.controls_header(center)
            self.cursor_controls(center)
        else:
            winner = shortened(self.match.players[self.match.winner], 25)
            panel_heading(center, 'FINAL', f'{winner} wins').pack(fill='x')
            ttk.Label(center, text=f'Phase {self.match.phase:02d}  ·  Round {self.match.round:02d}  ·  Match complete',
                      style='PanelMuted.TLabel').pack(expand=True, pady=4)

    def controls_header(self, parent):
        header = ttk.Frame(parent, style="Housing.TFrame", padding=(7, 3))
        header.pack(fill="x")
        live = ttk.Label(header, text="LIVE", style="PanelCode.TLabel")
        live.grid(row=0, column=0, sticky="w", padx=(0, 4))
        header.columnconfigure(1, weight=1)
        header.columnconfigure(2, minsize=live.winfo_reqwidth() + 4)
        # Use the current official title without rewriting saved matches or undo history.
        title_text = self.official_titles.get(self.match.scenario_id, self.match.scenario)
        name = (title_text or "").strip() or "Game Controls"
        title = ttk.Label(header, text=name, style="Rail.TLabel", anchor="center", width=1)
        title.grid(row=0, column=1, sticky="ew")

        def fit_title(_event):
            face = font.Font(root=title, font=ttk.Style(title).lookup("Rail.TLabel", "font"))
            width = title.winfo_width() - 4
            text = fit_text(name, width, face) if width >= face.measure("…") else ""
            if text != title.cget("text"):
                title.configure(text=text)

        title.bind("<Configure>", fit_title)
        title.bind("<<ThemeChanged>>", fit_title)

    def phase_lights(self, parent):
        bank = ttk.Frame(parent, style="Well.TFrame")
        ttk.Label(bank, text="Phase", style="Cursor.TLabel").pack(side="left")
        canvas = tk.Canvas(bank, background=CELL, height=24, highlightthickness=0, takefocus=False)
        canvas.pack(side="left")
        face = font.Font(root=canvas, font=ttk.Style(canvas).lookup("Cursor.TLabel", "font"))
        canvas.number_font = face
        self.phase_canvas = canvas
        self.draw_phase_lights()
        return bank

    def draw_phase_lights(self):
        current, total = self.match.phase, self.match.phases
        canvas = self.phase_canvas
        face = canvas.number_font
        canvas.delete("all")
        total_text = str(total)
        label_width = face.measure("0" * min(len(total_text), 3))
        if total <= FULL_PHASE_BANK:
            first, last = 1, total
        else:
            first = max(1, min(current - 1, total - 2))
            last = first + 2
        x = 0
        for phase in range(first, last + 1):
            active = phase == current
            red = phase == total
            active_ink = DANGER if red else READY
            canvas.create_text(x + label_width, 12, text=shortened(str(phase), 3), anchor="e",
                               fill=active_ink if active else MUTED, font=face)
            draw_phase_led(canvas, x + label_width + 9, 12, active, red=red)
            x += label_width + 21
        if total > FULL_PHASE_BANK:
            count = f"/{shortened(total_text, 4)}"
            canvas.create_text(x + 1, 12, text=count, anchor="w", fill=MUTED, font=face)
            x += face.measure(count) + 3
        canvas.configure(width=x)

    def cursor_controls(self, parent):
        match = self.match
        controls = ttk.Frame(parent, style="PanelFill.TFrame")
        controls.pack(expand=True, pady=1)
        phase_row = ttk.Frame(controls, style="PanelFill.TFrame")
        phase_row.pack(fill="x", pady=(0, 1))
        self.phase_lights(phase_row).pack(side="left")
        ttk.Button(phase_row, text="Jump", style="Compact.TButton", command=self.jump_cursor).pack(
            side="right", padx=(6, 0),
        )
        selector = ttk.Frame(controls, style="Well.TFrame", width=220, height=44)
        selector.pack(fill="x")
        selector.grid_propagate(False)
        selector.columnconfigure(1, weight=1)
        selector.rowconfigure(0, weight=1, minsize=44)
        self.previous_round = self.round_arrow(selector, "‹", -1)
        self.previous_round.grid(row=0, column=0, sticky="nsew")
        self.round_label = ttk.Label(selector, text=f"Round {match.round:02d}", style="Round.Cursor.TLabel")
        self.round_label.grid(row=0, column=1, sticky="nsew")
        self.next_round = self.round_arrow(selector, "›", 1)
        self.next_round.grid(row=0, column=2, sticky="nsew")
        selector.columnconfigure((0, 2), minsize=44)

    def round_arrow(self, parent, text, direction):
        target = self.match.adjacent_cursor(direction)
        normal = self.photos.get(round_arrow_art, direction, INK)
        disabled = self.photos.get(round_arrow_art, direction, DISABLED)
        button = ttk.Button(parent, text=text, width=1, style="Round.Arrow.TButton",
                            image=(normal, "disabled", disabled), compound="none",
                            command=lambda: self.step_cursor(direction))
        button.arrow_photos = normal, disabled
        if target is None:
            button.state(["disabled"])
        return button

    def step_cursor(self, direction):
        target = self.match.adjacent_cursor(direction)
        if target is not None and self.edit(lambda draft: draft.set_cursor(*target), self.root):
            phase, round_number = target
            self.announce(f"●  Saved · Phase {phase:02d} / Round {round_number:02d}")
            arrow = self.previous_round if direction < 0 else self.next_round
            if arrow.instate(["disabled"]):
                arrow = self.next_round if direction < 0 else self.previous_round
            arrow.focus_set()

    def jump_cursor(self):
        from .overlay import section
        from .touch_service import ChoiceRow

        dialog = Dialog(self.root, "Jump To Phase And Round")
        phase = tk.StringVar(dialog.window, str(self.match.phase))
        round_number = tk.StringVar(dialog.window, str(self.match.round))
        dialog.read_only, dialog.inputs, dialog.app = False, [], self
        for number, label, value, limit in (
            (1, "Phase", phase, self.match.phases), (2, "Round", round_number, ROUNDS),
        ):
            panel = ttk.Frame(dialog.body, style="Panel.TFrame", padding=14)
            panel.pack(fill="x", pady=4)
            section(panel, number, label)
            row = ChoiceRow(panel, dialog, value, range(1, limit+1), stretch=True, padded=number == 2)
            row.pack(fill="x")

        def jump():
            if self.edit(lambda draft: draft.set_cursor(phase.get(), round_number.get()), dialog.window):
                dialog.window.destroy()

        dialog.buttons("Set Current", jump)
        dialog.show((700, 380))

    def timeline(self):
        _, mono = families(self.root)
        install_card_styles(self.root, mono)
        style = ttk.Style(self.root)
        style.configure("Timeline.Rail.TLabel", background=PLATE, foreground="#FFEDD1")
        style.configure("Timeline.RailMeta.TLabel", background=PLATE, foreground="#EAD7BE")
        style.configure("Timeline.Card.Compact.TButton", background=PLATE)
        # Use the amber cap with the same compact font and padding in both states.
        style.layout("Active.Timeline.Card.Compact.TButton", style.layout("Card.Service.TButton"))
        panel = ttk.Frame(self.view, style="TimelinePlate.TFrame", padding=(12, 7))
        panel.grid(row=2, column=0, sticky="nsew", pady=(0, MATCH_SECTION_GAP))
        header = ttk.Frame(panel, style="CardFill.TFrame", padding=(4, 3))
        header.pack(fill="x")
        ttk.Label(header, text="Timeline", style="Timeline.Rail.TLabel").pack(side="left")
        self.other_phases_button = ttk.Button(
            header, style="Timeline.Card.Compact.TButton",
            command=lambda: self.show_other_phases(
                [unit for unit in self.match.timeline_units if unit.phase != self.match.phase]),
        )
        self.other_phases_button.pack(side="right")
        self.activation_button = ttk.Button(header, command=self.toggle_activation, width=14)
        self.activation_button.pack(side="left", padx=(10, 0))
        self.response_button = ttk.Button(header, style="Timeline.Card.Compact.TButton", command=self.respond)
        self.timeline_hint = ttk.Label(header, style="Timeline.RailMeta.TLabel", width=1)
        self.timeline_hint.pack(side="left", expand=True, fill="x", padx=9)
        self.timeline_hint.bind("<ButtonRelease-1>", lambda e: self.match.active_id and self.select_unit(self.match.active_id))
        self.refresh_timeline_header()
        self.track = Timeline(panel, self)
        self.track.pack(fill="both", expand=True)

    def respond(self):
        from .ability_dialog import choose_response
        choose_response(self)

    def refresh_timeline_header(self):
        match = self.match
        hint = f"Phase {match.phase} of {match.phases} · Round {match.round}"
        if match.winner is None:
            hint += "  /  Drag within a lane  ·  Scroll crowded stacks"
        selected = self.selected_unit()
        active = match.active_id == selected.id
        if match.activation:
            hint = match.activation_label
        responders = match.response_units()
        if responders:
            self.response_button.configure(text=f"Respond ({len(responders)})")
            self.response_button.pack(side="left", before=self.timeline_hint, padx=(8, 0))
        else:
            self.response_button.pack_forget()
        self.timeline_hint.configure(text=hint, foreground=AMBER if match.activation else "#EAD7BE")
        self.activation_button.configure(text="End activation" if active else "Activate",
                                         style="Active.Timeline.Card.Compact.TButton" if active else "Timeline.Card.Compact.TButton")
        enabled = match.winner is None and selected.operational and not match.pending_attack
        self.activation_button.state(["!disabled"] if enabled else ["disabled"])
        other = sum(unit.phase != match.phase for unit in match.timeline_units)
        self.other_phases_button.configure(text=f"Other Phases ({other})")

    def toggle_activation(self):
        uid = self.selected_id
        if self.edit(lambda match: match.toggle_activation(uid), self.root):
            self.announce("●  " + (self.match.activation_label or "Activation ended · Manual play"))

    def can_refresh_console(self, previous):
        """Only reuse widgets when the screen's structure and roster are unchanged."""
        match = self.match
        if (self.active_workspace != MATCH_CONSOLE or previous is None or match is None
                or not hasattr(self, "track") or not self.track.winfo_exists()):
            return False
        for field in ("players", "scenario", "scenario_id", "phases", "winner"):
            if getattr(previous, field) != getattr(match, field):
                return False
        return ([(u.id, u.player, u.slot, u.original_card or u.card) for u in previous.units]
                == [(u.id, u.player, u.slot, u.original_card or u.card) for u in match.units])

    def refresh_console(self, previous):
        """Refresh changed match data without tearing down the console or its art."""
        if not self.can_refresh_console(previous):
            self.render()
            return
        match = self.match
        for side, score in enumerate(self.score_readouts):
            if previous.total(side) != match.total(side):
                score.configure(text=score_text(match.total(side)))
        cursor_changed = (previous.phase, previous.round) != (match.phase, match.round)
        if cursor_changed and match.winner is None:
            self.draw_phase_lights()
            self.round_label.configure(text=f"Round {match.round:02d}")
            for direction, button in ((-1, self.previous_round), (1, self.next_round)):
                button.state(["disabled"] if match.adjacent_cursor(direction) is None else ["!disabled"])
        position = lambda unit: (unit.phase, unit.round, unit.stack, unit.disabled, unit.card.number)
        actor_changed = previous.active_id != match.active_id
        if actor_changed or cursor_changed or any(position(a) != position(b) for a, b in zip(previous.units, match.units)):
            self.track.draw()
        self.refresh_timeline_header()
        # A Timeline-only move does not alter Hangar art or the featured card.
        visible = lambda unit: {key: value for key, value in vars(unit).items()
                                if key not in ("phase", "round", "stack")}
        changed = [after for before, after in zip(previous.units, match.units)
                   if visible(before) != visible(after)]
        for side in {unit.player for unit in changed}:
            self.player_hangars[side].draw()
        if actor_changed or any(unit.id == self.selected_id for unit in changed):
            self.preview.draw()
        elif (bool(previous.pending_attack) != bool(match.pending_attack)
              or previous.repeat_weapon(self.selected_id) != match.repeat_weapon(self.selected_id)):
            self.preview.refresh_ability()
        self.undo_button.state(["!disabled"] if self.store.can_undo() else ["disabled"])

    def show_stack(self, units):
        self.show_unit_list("Timeline Stack", ("rank", "Position", 75, False),
                            [(unit, index) for index, unit in enumerate(units, 1)])

    def show_other_phases(self, units):
        units = sorted(units, key=lambda unit: (unit.phase, unit.round, unit.player, unit.stack))
        self.show_unit_list("Other Phases", ("when", "Phase / Round", 110, False),
                            [(unit, f"P{unit.phase} / R{unit.round}") for unit in units])

    def show_unit_list(self, title, column, rows):
        dialog = Dialog(self.root, title)
        frame, tree = table(dialog.body, (column, ("name", "Unit", 320, True)), height=8)
        frame.pack(fill="both", expand=True, pady=(6, 0))
        for unit, value in rows:
            player = self.match.players[unit.player]
            tree.insert("", "end", iid=str(unit.id), values=(value, f"{player} · {unit.label}"))
        if not rows:
            dialog.workspace.caption(dialog.body, "No tokens outside this Phase.", "Muted.TLabel").pack(anchor="w")

        def open_unit():
            selected = tree.selection()
            if selected:
                dialog.window.destroy()
                self.select_unit(int(selected[0]))
                self.open_unit()

        dialog.buttons("Open Unit", open_unit)
        dialog.initial_focus = tree
        tree.bind("<Double-1>", lambda _event: open_unit())
        tree.bind("<Return>", lambda _event: open_unit())
        dialog.show()

    def hangars(self):
        row = self.workspace.layer(self.view)
        row.grid(row=3, column=0, sticky="nsew")
        row.columnconfigure((0, 2), weight=7, uniform="hangars")
        row.columnconfigure(1, weight=10, uniform="hangars")
        row.rowconfigure(0, weight=1)
        self.player_hangars = [Hangar(row, self, side) for side in range(2)]
        for column, hangar in zip((0, 2), self.player_hangars):
            hangar.grid(row=0, column=column, sticky="nsew")
        self.deployment.restore_hangar(self.player_hangars)
        self.preview = CardPreview(row, self)
        self.preview.grid(row=0, column=1, sticky="nsew", padx=12)

    def card_screen_bounds(self):
        if self.active_workspace != MATCH_CONSOLE or not self.preview.card_box:
            return None
        canvas = self.preview.canvas
        if not canvas.winfo_exists() or not canvas.winfo_viewable():
            return None
        left, top, right, bottom = self.preview.card_box
        return (canvas.winfo_rootx() + left, canvas.winfo_rooty() + top,
                right - left, bottom - top)

    def selected_unit(self):
        return self.match.unit(self.selected_id)

    def select_unit(self, unit_id):
        if unit_id == self.selected_id:
            return
        previous = self.selected_unit()
        self.selected_id = unit_id
        self.refresh_timeline_header()
        self.preview.draw()
        for side in {previous.player, self.selected_unit().player}:
            self.player_hangars[side].draw()
        self.track.draw()

    def open_unit(self, unit_id=None):
        if unit_id is not None:
            self.select_unit(unit_id)
        if self.selected_unit().disabled:
            self.view_card()
            return
        UnitDialog(self, self.selected_unit())

    def deploy_unit(self, unit_id):
        if self.match.winner is not None or self.match.unit(unit_id).deployed:
            return

        self._complete_deployment(unit_id)

    def _complete_deployment(self, unit_id):
        # A newly selected unit also changes the Timeline highlight.
        select = None if unit_id == self.selected_id else partial(self.select_unit, unit_id)
        if self.edit(lambda draft: draft.deploy_unit(unit_id), self.root, refresh=select):
            self.play_hangar_transition(unit_id, with_clip=True)

    def play_hangar_transition(self, unit_id, *, with_clip):
        hangar = self.player_hangars[self.match.unit(unit_id).player]
        unit = self.match.unit(unit_id)
        if with_clip and unit.fueled:
            self.announce(f"●  {unit.label} · Fueled · +1 Energy")
        self.deployment.play(hangar, with_clip=with_clip)

    def adjust_unit_counter(self, counter, delta):
        unit_id = self.selected_id
        self.edit(lambda draft: draft.adjust_unit_counter(unit_id, counter, delta), self.root)

    def deploy_remote_weapon(self, weapon, *, unit_id=None, parent=None):
        unit_id = self.selected_id if unit_id is None else unit_id
        return self.edit(lambda draft: draft.deploy_remote_weapon(unit_id, weapon),
                         parent or self.root, refresh=self.preview.draw)

    def adjust_remote_weapon_hp(self, weapon, delta):
        unit_id = self.selected_id

        def refresh():
            self.preview.draw()
            for side, score in enumerate(self.score_readouts):
                score.configure(text=score_text(self.match.total(side)))

        self.edit(lambda draft: draft.adjust_remote_weapon_hp(unit_id, weapon, delta), self.root, refresh=refresh)

    def clear_unit_status(self, unit_id, status):
        unit = self.match.unit(unit_id)
        if self.match.winner is not None or status not in unit.statuses:
            return
        if self.edit(lambda draft: draft.clear_unit_status(unit_id, status), self.root):
            self.announce(f"●  Saved · {shortened(unit.label, 24)} cleared {status}")

    def view_card(self):
        unit = self.selected_unit()
        show_card(self, unit.card, unit_id=unit.id, attacks=self.attack_profiles(unit),
                  on_attack=lambda parent, profile: self.open_attack(profile, parent=parent))

    def attack_profiles(self, unit):
        if self.match.winner is None and unit.operational:
            return self.attacks.get(unit.card.number, ())
        return ()

    def open_attack(self, profile=None, *, parent=None):
        unit = self.selected_unit()
        profiles = self.attack_profiles(unit)
        pending = self.match.pending_attack
        if pending:
            from .status_rules import StatusDiceTray
            actor = self.match.unit(pending['attacker'])
            weapon = next(w for w in self.attack_profiles(actor) if w.name == pending['weapon'])
            StatusDiceTray(parent or self.root, f'{actor.label} / {weapon.name}', pending['count'],
                          pending['accuracy'], actor.player, app=self, attacker=actor,
                          target=self.match.attack_target(pending['target']), weapon=weapon, revision=self.revision)
            return
        if profile is None and (repeat := self.match.repeat_weapon(unit.id)):
            profile = next((w for w in profiles if w.name == repeat), None)
        if profiles and (profile is None or profile in profiles):
            DicePrompt(parent or self.root, unit=unit, profiles=profiles, selected=profile, app=self)

    def conflict(self, error, parent):
        messagebox.showwarning("Save Changed", str(error), parent=parent)
        if parent is not self.root:
            parent.destroy()
        self.match, self.revision = self.store.load()
        self.battlefield_scenario = self.match.scenario_id if self.match is not None else None
        if self.active_workspace == MISSION_SORTIE and self.match is not None:
            self.active_workspace = self.setup_return or MATCH_CONSOLE
        self.deployment.stop()
        self.render()
        self.announce("●  Reloaded the latest saved match", "Attention.TLabel")

    def save(self, match, parent, *, replace=False, refresh=None):
        try:
            revision = self.store.save(match, self.revision, replace=replace)
        except SaveConflict as error:
            self.conflict(error, parent)
            return False
        except sqlite3.Error as error:
            self.announce("●  Save failed · Check the match file", "Error.TLabel")
            messagebox.showerror("Match Could Not Be Saved", str(error), parent=parent)
            return False
        if not replace and revision == self.revision:
            return True
        previous = self.match
        self.match, self.revision = match, revision
        if replace:
            self.battlefield_scenario = match.scenario_id
            self.deployment.stop()
            self.selected_id = None
            self.active_workspace = MATCH_CONSOLE
            self.render()
        elif refresh is None:
            self.refresh_console(previous)
        else:
            refresh()
            if self.active_workspace == MATCH_CONSOLE:
                self.undo_button.state(["!disabled"] if self.store.can_undo() else ["disabled"])
                self.refresh_timeline_header()
        self.announce("●  Match saved")
        return True

    def edit(self, action, parent, *, refresh=None):
        draft = deepcopy(self.match)
        try:
            action(draft)
        except ValueError as error:
            messagebox.showerror("Check The Entry", str(error), parent=parent)
            return False
        return self.save(draft, parent, refresh=refresh)

    def undo(self):
        previous = self.match
        try:
            self.match, self.revision = self.store.undo(self.revision)
        except SaveConflict as error:
            self.conflict(error, self.root)
            return
        except sqlite3.Error as error:
            self.announce("●  Undo failed · Check the match file", "Error.TLabel")
            messagebox.showerror("Edit Could Not Be Undone", str(error), parent=self.root)
            return
        self.deployment.stop()
        self.refresh_console(previous)
        self.announce("●  Last edit undone")
