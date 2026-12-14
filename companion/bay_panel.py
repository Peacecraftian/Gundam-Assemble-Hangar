"""Service Bay instruments and the shared Graphite Bridge material finishes."""
import tkinter as tk
from tkinter import font, ttk

from PIL import Image, ImageDraw, ImageTk

from .artwork import status_art, upgrade_art
from .board import fit_text
from .card_panel import PLATE, PLAYER_TAG, player_plate
from .theme import (AMBER, BORDER, CELL, DISABLED, DISABLED_WELL, FOCUS, INK, KEY_FACE,
                    MUTED, PANEL, READY, SIDES, button_surface_layout, families, surface_element)
from .touch_sortie import setup_sortie_styles


def setup_bay_styles(root):
    setup_sortie_styles(root)
    style = ttk.Style(root)
    if "BayChoice.face" in style.element_names():
        return
    heading, mono = families(root)
    style.configure("BaySmall.Sortie.TLabel", font=(heading, -16, "bold"), padding=(0, -3))
    style.configure("BaySmall.SortieIndex.SortieTag.TLabel", font=(mono, -13, "bold"), padding=(5, 1))
    style.configure("BayTitle.TLabel", font=(heading, -29, "bold"), foreground=INK)
    style.configure("Bay.Card.Compact.TButton", background=PANEL, padding=0, font=(mono, -23, "bold"))
    style.configure("Bay.Card.Service.TButton", background="#2D3537", padding=0, font=(heading, -17, "bold"))
    style.configure("Bay.TButton", background=PANEL, padding=0, font=(heading, -15, "bold"))
    style.configure("BayView.TButton", background=PLATE, padding=(18, 6), font=(heading, -16, "bold"))
    style.configure("Bay.TLabel", background=PANEL, foreground=INK, font=(heading, -15, "bold"))
    style.configure("BayMeta.TLabel", background=PANEL, foreground=MUTED, font=(mono, -12))
    style.configure("BaySummary.TLabel", background="#364143", foreground=AMBER, font=(mono, -13))
    style.configure("Bay.TEntry", padding=(10, 7))
    style.configure("BayNumber.TEntry", padding=(2, 0))
    surface_element(root, style, "BayChoice.face", KEY_FACE, "#788681", depth=2,
                    highlight="#82918C", states=(
                        (("disabled", "!selected"), DISABLED_WELL, BORDER, 0),
                        (("selected", "focus"), AMBER, FOCUS, 0),
                        (("selected",), AMBER, "#FFD799", 0),
                        (("focus",), KEY_FACE, FOCUS, 2),
                        (("active",), "#475557", "#A5B2AD", 2)))
    button_surface_layout(style, "Bay.TRadiobutton", "BayChoice.face")
    style.configure("Bay.TRadiobutton", font=(heading, -19, "bold"), foreground=INK, background=PANEL,
                    padding=0, width=0, anchor="center")
    style.map("Bay.TRadiobutton", background=[], foreground=[("selected", "#281A10"), ("disabled", DISABLED)])
    for name, fill, rim, color, depth in (
            ("Status", KEY_FACE, "#596663", INK, 2), ("Empty", CELL, "#101416", MUTED, 0),
            ("Active", "#223834", SIDES[0], SIDES[0], 0), ("Lit", CELL, AMBER, AMBER, 0),
            ("Dial", "#141819", "#101111", INK, 0)):
        kind = f"Bay{name}.TButton"
        surface_element(root, style, kind + ".face", fill, rim, depth=depth, states=(
            (("pressed",), "#101616", AMBER, 0), (("focus",), fill, FOCUS, depth),
            (("active",), "#344141", "#BEC9BD", depth)))
        button_surface_layout(style, kind, kind + ".face")
        style.configure(kind, background=PANEL, foreground=color, font=(heading, -23 if name == "Dial" else -14, "bold"),
                        padding=0, width=0)
        style.map(kind, foreground=[("disabled", color if name in ("Lit", "Active", "Dial") else DISABLED)])


def identity(parent, unit, player):
    side = unit.player
    face, mono = families(parent)
    name = font.Font(root=parent, family=face, size=-19, weight="bold")
    strip = tk.Canvas(parent, width=1, height=50, background=PLATE, highlightthickness=0)

    def draw(event):
        w, h = event.width, event.height
        if w < 140:
            return
        strip.delete("all")
        strip.photo = ImageTk.PhotoImage(player_plate(w, h, side), master=strip)
        strip.create_image(0, 0, anchor="nw", image=strip.photo)
        prefix, left = ("PLAYER ", 91) if w > 360 else ("P", 44)
        strip.create_text(17, h//2, text=f"{prefix}{side+1}", fill=PLAYER_TAG, font=(mono, -12), anchor="w")
        strip.create_text(left, h//2, text=fit_text(player, w-left-94, name), fill=INK, font=name, anchor="w")
        strip.create_line(w-85, 14, w-85, h-14, fill="#626B68")
        strip.create_text(w-16, h//2, text=f"SLOT {unit.slot:02d}", fill=SIDES[side], font=(mono, -13), anchor="e")

    strip.bind("<Configure>", draw)
    return strip


def lamp(parent, background):
    led = tk.Canvas(parent, width=24, height=24, background=background, highlightthickness=0)
    def paint(on):
        led.delete("all")
        for r, fill in ((11, "#141818"), (9, "#576050"), (8, "#262923"),
                        (6, "#729747" if on else "#B46423"), (4, READY if on else AMBER)):
            led.create_oval(12-r, 12-r, 12+r, 12+r, fill=fill, width=0)
        led.create_oval(10, 9, 13, 12, fill="#FFFBD8", width=0)
    led.paint = paint
    paint(True)
    return led


def rule(parent, label):
    row = ttk.Frame(parent, style="PanelFill.TFrame")
    for side in ("left", "right"):
        tk.Frame(row, height=1, background=BORDER).pack(side=side, expand=True, fill="x")
    ttk.Label(row, text=label, style="BayMeta.TLabel").pack(padx=6)
    return row


def ruler(parent, value, count):
    strip = tk.Canvas(parent, height=20, width=1, background="#CCBA9E", highlightthickness=0)
    def draw(*_):
        w = strip.winfo_width()
        strip.delete("all")
        strip.create_line(0, 0, w, 0, fill="#FFF0D7", width=2)
        strip.create_line(0, 19, w, 19, fill="#7D7262")
        selected = int(value.get()) - 1
        strip.create_rectangle(w*selected/count, 0, w*(selected+1)/count, 19, fill=AMBER, width=0)
        for tick in range(count*10):
            x = w * tick // (count*10)
            y = 3 if tick % 10 == 0 else 8 if tick % 5 == 0 else 13
            strip.create_line(x, y, x, 19, fill="#50412F")
    strip.bind("<Configure>", draw)
    value.trace_add("write", draw)
    return strip


def drums(parent, variable, entry):
    """Cover the unfocused entry with split drums, keeping the real editor and its keyboard."""
    face = tk.Canvas(parent, width=60, height=36, highlightthickness=0, background="#100F0E")
    heading, _ = families(parent)
    def paint(*_):
        text = variable.get()
        if entry.focus_get() is entry or not text.isdecimal() or len(text) > 2:
            face.place_forget()
            return
        face.place(relwidth=1, relheight=1)
        face.delete("all")
        for x, digit in zip((4, 33), text.zfill(2)):
            for y, end, fill in ((3, 9, "#202122"), (9, 18, "#363739"), (18, 29, "#28292B"), (29, 34, "#1A1B1B")):
                face.create_rectangle(x, y, x+24, end, fill=fill, width=0)
            face.create_text(x+12, 18, text=digit, font=(heading, -24, "bold"), fill="#FFF1D6")
            face.create_line(x, 18, x+24, 18, fill="#141414")

    def edit(_event):
        if not entry.instate(["disabled"]):
            entry.focus_set()
            entry.event_generate("<ButtonRelease-1>")

    face.bind("<ButtonRelease-1>", edit)
    entry.bind("<FocusIn>", lambda _: face.place_forget(), add="+")
    entry.bind("<FocusOut>", lambda _: paint(), add="+")
    variable.trace_add("write", paint)
    paint()

def tile_art(token, state):
    """Keep the indicator inside the button image so the entire face accepts taps."""
    shield = token == "shield"
    symbol = upgrade_art(f"shield_{state}", 42) if shield else status_art(token, state, 38)
    image = Image.new("RGBA", (64, 46 if shield else 39))
    image.alpha_composite(symbol, ((64 - symbol.width) // 2, image.height - symbol.height))
    color = SIDES[0] if state == "active" else AMBER if state in (True, "spent") else "#131919"
    draw = ImageDraw.Draw(image)
    draw.ellipse((54, 1, 63, 10), fill="#101616", outline="#465251")
    draw.ellipse((56, 3, 61, 8), fill=color)
    return image
