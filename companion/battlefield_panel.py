"""Graphite Bridge fittings shared by the Battlefield viewer and editor."""
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageDraw

from .card_panel import PLATE, player_plate
from .dialogs import overflow_scrollbar
from .theme import AMBER, CELL, FOCUS, INK, PANEL, RAIL, SIDES, button_surface_layout, families, surface_element
from .touch_sortie import section, setup_sortie_styles

GLASS = "#111A1E"


def marker_caption(button):
    label, number, code = button.marker
    width = button.winfo_width()
    name = label if width >= 120 else label[:3]
    button.configure(text=f" {name} {number}\n {code}", image=button.photo if width >= 78 else "")


def setup_styles(root):
    setup_sortie_styles(root)
    style = ttk.Style(root)
    if "MapKey.face" in style.element_names():
        return
    heading, mono = families(root)
    style.configure("Map.TCombobox", padding=(6, 5), arrowsize=25)
    style.configure("Map.TEntry", padding=(7, 7))
    style.configure("Map.CardFill.TLabel", font=("Segoe UI", -14), foreground="#DED4C5")
    style.configure("MapMeta.TLabel", font=(mono, -12), foreground="#EBCBA1", background=PLATE)
    style.configure("MapMeta.Panel.TLabel", font=(mono, -12), foreground="#C3CCC9")
    style.configure("MapMeta.Rail.TLabel", font=(mono, -12), foreground=AMBER, padding=0)
    style.configure("MapCount.TLabel", font=(mono, -13), background=CELL, foreground=INK, padding=(3, 3))
    style.configure("MapAction.TButton", padding=(6, 2), background=RAIL, font=(heading, -15, "bold"))
    style.configure("Map.Card.Service.TButton", padding=(9, 2), background=RAIL, font=(heading, -17, "bold"))
    style.configure("Map.TButton", padding=(3, 1), font=(heading, -14, "bold"))
    style.configure("Map.Danger.TButton", padding=(5, 1), background=RAIL, font=(heading, -14, "bold"))
    for name, fill, bg in (("MapKey", "#394446", PANEL), ("MapTarget", "#403B35", PLATE)):
        surface_element(root, style, name+".face", fill, "#65716C" if bg == PANEL else "#665F54",
                        depth=3, highlight="#77827C", states=(
                            (("pressed",), "#241F1C", AMBER, 0),
                            (("selected", "focus"), "#4B3725", FOCUS, 0),
                            (("selected",), "#4B3725", AMBER, 0),
                            (("focus",), fill, FOCUS, 3),
                            (("active",), "#4A5657", "#A9B6B2", 3)))
        kind = name+".TButton"
        button_surface_layout(style, kind, name+".face")
        style.configure(kind, font=(heading, -15, "bold"), background=bg, foreground=INK, width=0,
                        padding=(5, 1), anchor="w")
        style.map(kind, foreground=[("selected", "#FFCE8B")], background=[])
    style.configure("Small.MapKey.TButton", padding=(2, 0), font=("Segoe UI", -12, "bold"))
    style.configure("Terrain.MapKey.TButton", anchor="center", padding=0)
    style.configure("Small.Terrain.MapKey.TButton", font=(heading, -12, "bold"))
    style.configure("Tab.MapTarget.TButton", anchor="center", padding=0)
    style.configure("Step.MapKey.TButton", anchor="center", padding=0, font=(mono, -19, "bold"))
    style.configure("Move.MapTarget.TButton", padding=(3, 0), font=("Segoe UI", -13, "bold"))
    style.configure("Marker.MapValue.TLabel", padding=0, anchor="center", font=(mono, -15, "bold"))
    style.configure("MapValue.TLabel", font=(mono, -14, "bold"), background="#151714",
                    foreground=AMBER, padding=(6, 3))


def heading(parent, number, title, *, warm=False):
    strip = section(parent, number, title, warm=warm)
    strip.configure(padding=(7, 4))
    title_label = strip.winfo_children()[1]
    title_label.configure(font=(families(parent)[0], -16, "bold"), padding=(0, -3))
    return strip


def badge(button, style):
    """The recessed readout is still part of the key's hit area."""
    label = ttk.Label(button, style=style, anchor="center")
    label.place(relx=1, rely=.5, x=-7, y=-1, anchor="e")
    label.bind("<ButtonRelease-1>", lambda _: button.invoke())
    return label


def scroll_list(parent, height=1):
    """Keep long custom marker lists accessible without shrinking the map."""
    area = ttk.Frame(parent, style="CardFill.TFrame", height=height)
    area.pack(fill="both", expand=height == 1)
    if height != 1:
        area.pack_propagate(False)
    canvas = tk.Canvas(area, height=height, width=1, background=PLATE, highlightthickness=0)
    bar = ttk.Scrollbar(area, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=lambda first, last: overflow_scrollbar(bar, first, last))
    canvas.pack(side="left", fill="both", expand=True)
    frame = ttk.Frame(canvas, style="CardFill.TFrame")
    window = canvas.create_window(0, 0, window=frame, anchor="nw")
    canvas.bind("<Configure>", lambda e: canvas.itemconfigure(window, width=e.width))
    frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    return frame


def player_rail(parent, photos, side, symbol):
    canvas = tk.Canvas(parent, height=42, width=1, background=RAIL, highlightthickness=0)
    heading_font, mono = families(parent)

    def paint(event):
        w, h = event.width, event.height
        width = min(290, w-12)
        if width < 100:
            return
        canvas.delete("all")
        mid, y = w//2, h//2
        canvas.plate = photos.get(player_plate, width, h, side)
        canvas.create_image(mid, y, image=canvas.plate)
        for start, end in ((10, mid-width//2-20), (mid+width//2+20, w-12)):
            for x in range(start, end-6, 11):
                canvas.create_line(x+1, y+6, x+7, y-6, fill="#64716F", width=5)
                canvas.create_line(x, y+6, x+6, y-6, fill="#13191A", width=5)
        canvas.create_image(mid-92, y, image=symbol)
        canvas.create_text(mid-36, y, text=f"Player {side+1}", font=(heading_font, -19, "bold"), fill=INK)
        canvas.create_line(mid+17, y-9, mid+17, y+9, fill="#777669")
        canvas.create_text(mid+64, y, text=("SOUTH", "NORTH")[side], font=(mono, -14), fill=SIDES[side])

    canvas.bind("<Configure>", paint)
    return canvas


def graduations(canvas, ox, oy, radius, step, columns, selected):
    """Use board coordinates for the scales, including the half-step on even columns."""
    width, height = canvas.winfo_width(), canvas.winfo_height()
    row, col = map(int, selected.split("-"))
    x, y = ox+(col-1)*1.5*radius, oy+(row-1+(.5 if col%2 == 0 else 0))*step
    left = ox-radius
    mono = (families(canvas)[1], -max(10, min(14, int(radius*.6))))
    dim = "#91A29D"

    def line(*points, color="#546360", thickness=1):
        canvas.create_line(*points, fill=color, width=thickness, tags="battlefield")

    for i in range(len(columns)):
        u = ox + i*1.5*radius
        color = AMBER if i+1 == col else dim
        canvas.create_text(u, 13, text=chr(65 + i), fill=color, font=mono, tags="battlefield")
        line(u, height-17, u, height-8, color=color)
        if i+1 < len(columns):
            for j in range(1, 5):
                v = u+j*radius*.3
                line(v, height-16, v, height-12)
    line(x, height-20, x, height-6, color=AMBER, thickness=2)
    for sign in (-1, 1):
        axis = left-11 if sign < 0 else width-left+11
        for i in range(max(columns)):
            v = oy+i*step
            color = AMBER if i+1 == row else dim
            canvas.create_text(axis+sign*12, v, text=f"{i+1:02d}", font=mono, fill=color, tags="battlefield")
            line(axis, v, axis-sign*6, v, color=color)
            if i+1 < max(columns):
                for j in range(1, 4):
                    tick = v+j*step/4
                    line(axis, tick, axis-sign*(5 if j == 2 else 3), tick)
        edge = 16 if sign < 0 else width-16
        for v, direction in ((14, 1), (height-14, -1)):
            line(edge, v+direction*14, edge, v, edge-sign*14, v, color="#BA915F", thickness=2)
        if left > 64:
            line(edge, 32, edge, height-32)
            canvas.create_polygon(edge, y-6, edge-sign*11, y, edge, y+6, fill=AMBER, tags="battlefield")


def shade(width, height):
    image = Image.new("RGBA", (width, height))
    ImageDraw.Draw(image).polygon(((0, height/2), (width/4, 0), (width*.75, 0), (width, height/2),
                                  (width*.75, height), (width/4, height)), fill=GLASS+"B5")
    return image
