"""Graphite Bridge controls used only by Mission Sortie."""
import tkinter as tk
from tkinter import ttk

from PIL import ImageTk

from .artwork import edit_icon
from .card_panel import PLATE, PLAYER_FACE, PLAYER_INK, PLAYER_TAG, TRACK, install_card_styles, player_plate
from .theme import CELL, ENAMEL, ENAMEL_INK, INK, PANEL, RAIL, SCORE_FAMILY, SIDES, families, frame_surface
from .touch_keyboard import TextKeyboard


def setup_sortie_styles(root):
    heading, mono = families(root)
    style = ttk.Style(root)
    install_card_styles(root, mono)
    if "SortieStrip.bezel" in style.element_names():
        return

    frame_surface(root, style, "SortieStrip", "#364143", "#151A1C", highlight="#788481")
    frame_surface(root, style, "InspectionStrip", "#423E38", "#17130D", backdrop=PLATE, highlight="#908476")
    frame_surface(root, style, "Counter", "#35322E", "#15120F", backdrop=TRACK, highlight="#696358")
    style.configure("Sortie.TLabel", font=(heading, -19, "bold"), foreground=INK, background="#364143")
    style.configure("Inspection.Sortie.TLabel", background="#423E38")
    style.configure("SortieTag.TLabel", background=ENAMEL, foreground=ENAMEL_INK, padding=(7, 2),
                    font=(mono, -15, "bold"), relief="raised", borderwidth=2)
    style.configure("SortieIndex.SortieTag.TLabel", font=(SCORE_FAMILY, -17))
    style.configure("SortieMeta.TLabel", background="#364143", foreground="#CCD2CC", font=(mono, -12))
    style.configure("SortieTitle.TLabel", background=PLATE, font=(heading, -24, "bold"), foreground=INK)
    style.configure("SortieSubtitle.TLabel", background=PLATE, font=("Segoe UI", -15), foreground="#D0C3B1")
    style.configure("SortieHint.TLabel", font=("Segoe UI", -14), foreground="#C3CCC9")
    style.configure("SortieCount.TLabel", font=(heading, -13, "bold"), background="#35322E", foreground="#E0D5BE")
    style.configure("TouchSortie.Catalog.Treeview", rowheight=64, font=(heading, -16, "bold"))
    style.layout("TouchSortie.Catalog.Treeview.Item", style.layout("Catalog.Treeview.Item"))
    style.configure("Small.TouchSortie.Catalog.Treeview", rowheight=64, font=(heading, -12, "bold"))
    style.configure("TouchSortie.RosterRow.TLabel", font=(heading, -16, "bold"))
    style.configure("TouchSortie.WellMeta.TLabel", font=(mono, -12))
    style.configure("Clear.TouchSortie.Icon.TButton", width=3)
    style.configure("TouchSortie.Icon.TButton", font=(mono, -24), padding=0, width=0, background=CELL)
    style.configure("TouchSortie.Sortie.TEntry", padding=(10, 10))
    style.configure("TouchSortie.Step.TEntry", padding=(4, 9))
    style.configure("TouchSortie.TCombobox", padding=(8, 9), arrowsize=22)
    style.configure("TouchSortie.Vertical.TScrollbar", arrowsize=19)
    for side, face in enumerate(PLAYER_FACE):
        style.configure(f"TouchSortie.Name{side}.TEntry", padding=(5, 0), fieldbackground=face,
                        foreground=PLAYER_INK[side], bordercolor=face, lightcolor=face, darkcolor=face)
        style.configure(f"TouchSortie.Edit{side}.Icon.TButton", padding=0, anchor="center", background=face)
        style.configure(f"SortieSlot{side}.TLabel", font=(SCORE_FAMILY, -16), padding=(5, 3),
                        background=face, foreground=SIDES[side])
        style.configure(f"SortieCount{side}.TLabel", font=(mono, -12), background=face, foreground=SIDES[side])
    style.configure("Sortie.Card.Compact.TButton", font=(heading, -16, "bold"), padding=(2, 10), background=PANEL)
    style.configure("Small.Sortie.Card.Compact.TButton", font=(heading, -13, "bold"), padding=(1, 10))
    style.configure("Sortie.Card.Service.TButton", font=(heading, -18, "bold"), padding=(18, 9), background=RAIL)
    style.configure("TouchSortie.Quiet.TButton", font=(heading, -17, "bold"), padding=(22, 10), background=RAIL)


def section(parent, index, title, *, warm=False):
    strip = ttk.Frame(parent, style="InspectionStrip.TFrame" if warm else "SortieStrip.TFrame", padding=(8, 6))
    ttk.Label(strip, text=index, style="SortieIndex.SortieTag.TLabel").pack(side="left", padx=(0, 10))
    ttk.Label(strip, text=title, style="Inspection.Sortie.TLabel" if warm else "Sortie.TLabel").pack(side="left")
    if warm:
        vents = tk.Canvas(strip, width=52, height=18, highlightthickness=0, background="#423E38")
        for x in range(0, 44, 9):
            vents.create_line(x+3, 18, x+12, 0, fill="#908676", width=3)
            vents.create_line(x+2, 18, x+11, 0, fill="#161818", width=4)
        vents.pack(side="right")
    return strip


class SquadPlate(tk.Canvas):
    """Draw the same riveted enamel as the Timeline behind the native name editor."""
    INSET = 6
    COMPACT_HEIGHT = 44 + 2 * INSET

    def __init__(self, parent, side):
        super().__init__(parent, height=60, width=1, background=CELL, highlightthickness=0)
        # The plaque determines the editor's bounds even when font metrics change.
        self.pack_propagate(False)
        self.side = side
        self.edit_icon = ImageTk.PhotoImage(edit_icon(SIDES[side]), master=self)
        self.surface = self.create_image(0, 0, anchor="nw")
        self.tag = self.create_text(16, 29, text=f"PLAYER {side + 1}", fill=PLAYER_TAG,
                                    anchor="w", font=(families(self)[1], -12))
        self.bind("<Configure>", self.resize)

    def resize(self, event):
        w, h = event.width, event.height
        self.photo = ImageTk.PhotoImage(player_plate(w, h, self.side, editable=True), master=self)
        self.itemconfigure(self.surface, image=self.photo)
        compact = w < 365
        self.itemconfigure(self.tag, text=f"P{self.side + 1}" if compact else f"PLAYER {self.side + 1}")
        self.coords(self.tag, 16, h // 2)
        self.editor.pack_configure(padx=(40 if compact else 86, 4))


class Counter(ttk.Frame):
    """A pair of split drums for printed values, separate from live VP phosphor."""
    def __init__(self, parent, label, symbol, color):
        super().__init__(parent, style="Counter.TFrame", padding=(1, 3))
        caption = tk.Frame(self, background="#35322E")
        caption.pack()
        tk.Label(caption, text=symbol, font=("Segoe UI Symbol", -15), background="#35322E",
                 foreground=color, padx=3, pady=0).pack(side="left")
        title = ttk.Label(caption, text=label, style="SortieCount.TLabel")
        title.pack(side="left")
        short = {"PRINTED HP": "HP", "VP VALUE": "VP", "START ROUND": "ROUND"}[label]
        self.bind("<Configure>", lambda e: title.configure(text=short if e.width < 130 else label))
        self.face = tk.Canvas(self, width=79, height=45, background="#100F0E", highlightthickness=0)
        self.face.pack(pady=(1, 2))
        self.digits = []
        for x in (4, 42):
            for y, end, fill in ((3, 10, "#202122"), (10, 22, "#363739"), (22, 36, "#28292B"), (36, 42, "#1A1B1B")):
                self.face.create_rectangle(x, y, x+33, end, fill=fill, width=0)
            self.digits.append(self.face.create_text(x+16, 22, font=(families(self)[0], -31, "bold"), fill="#FFF1D6"))
            self.face.create_line(x, 22, x+33, 22, fill="#141414")

    def set(self, value):
        text = "––" if value is None else f"{value:02d}"
        for digit, character in zip(self.digits, (text[0], text[1:])):
            self.face.itemconfigure(digit, text=character)


class PlayerNameKeyboard(TextKeyboard):
    def __init__(self, parent, variable, side):
        super().__init__(parent, variable, f'Player {side + 1} Name', allow_empty=False, trim=True)
