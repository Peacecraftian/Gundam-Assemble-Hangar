"""Graphite Bridge Unit Card surround and shared Match Console keycaps."""
from random import Random
from tkinter import ttk

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageTk

from .theme import BACKGROUND, FOCUS, button_surface_layout

PLATE = "#2E2B28"
WELL = "#1B1A19"
TRACK = "#272523"


def eligibility_bezel(art):
    """Seat the complete card inside a two-pixel graphite rim."""
    frame = _tile((art.width + 6, art.height + 6), (
        (0, 0, 0, 7, "#100F0E"), (1, 1, 1, 6, "#918474"), (3, 3, 3, 4, WELL),
    ), 0)
    mask = _tile(art.size, ((0, 0, 0, 4, "white"),), 0).getchannel("A")
    frame.paste(art, (3, 3), ImageChops.multiply(art.getchannel("A"), mask))
    return frame


def card_shadow(width, height):
    shadow = Image.new("RGBA", (width + 12, height + 12))
    ImageDraw.Draw(shadow).rounded_rectangle((5, 8, width + 6, height + 9), radius=6, fill="#060402ED")
    return shadow.filter(ImageFilter.GaussianBlur(2.1))


def _tile(size, layers, grain, *, key=False):
    """Paint nested bevels at 3x, with optional fine grain."""
    scale = 3
    w, h = size
    image = Image.new("RGBA", (w * scale, h * scale))
    draw = ImageDraw.Draw(image)
    for x, top, bottom, radius, color in layers:
        draw.rounded_rectangle((x * scale, top * scale, (w - x) * scale - 1, (h - bottom) * scale - 1),
                               radius=radius * scale, fill=color)
    image = image.resize(size, Image.Resampling.LANCZOS)
    if not grain and not key:
        return image
    rng = Random(71)
    noise = Image.frombytes("L", size, rng.randbytes(w * h)).point(
        lambda v: 128 + (v - 128) * grain / 128)
    if key:
        # Shade only the fixed slices so the tiled center stays seamless at any height.
        shade = Image.new("L", (1, h), 128)
        shade.putdata([128, 130, 144, 140, 134, 130] + [128] * (h - 14)
                      + [126, 122, 118, 111, 105, 101, 107, 128])
        noise = ImageChops.add(noise, shade.resize(size, Image.Resampling.NEAREST), offset=-128)
    return _shade(image, noise)


def _shade(image, lighting):
    """Adjust brightness without changing the transparent bevel corners."""
    rgb = ImageChops.add(image.convert("RGB"), Image.merge("RGB", (lighting,) * 3), offset=-128)
    rgb.putalpha(image.getchannel("A"))
    return rgb


PLAYER_FACE = ("#1D393A", "#4B2823")
PLAYER_INK = ("#E2F0E8", "#FFD9C4")
PLAYER_TAG = "#EAC597"


def _brass_rivet(diameter):
    """Shade a domed head inside a dark seat, with the highlight just above center."""
    head = Image.new("RGBA", (64, 64))
    draw = ImageDraw.Draw(head)
    draw.ellipse((0, 0, 63, 63), fill="#160F09")
    for radius, color in ((25, "#6F451F"), (21, "#99682F"), (17, "#B88845"),
                          (13, "#D4AB63"), (9, "#F1D696"), (5, "#FFF3C6")):
        center = 26 + radius // 5
        draw.ellipse((center - radius, center - radius, center + radius, center + radius), fill=color)
    return head.resize((diameter, diameter), Image.Resampling.LANCZOS)


_RIVET = _brass_rivet(7)
_SMALL_RIVET = _brass_rivet(5)


def player_plate(width, height, side, *, editable=False):
    """Smooth team enamel with a bright top lip and a recessed lower edge."""
    rim, light, shade = (
        ("#537571", "#385B59", "#0D2021"),
        ("#965E4C", "#713D32", "#261512"),
    )[side]
    plate = _tile((width, height), (
        (0, 0, 0, 6, "#100F0E"), (1, 1, 2, 5, rim), (2, 2, 2, 4, shade),
        (3, 3, 4, 3, light), (3, 4, 4, 3, PLAYER_FACE[side]),
    ), 0)
    # Tk entries have opaque backgrounds. Keep their enamel uniform between the bevels.
    if not editable:
        lighting = Image.linear_gradient("L").resize(plate.size).point(lambda v: 135 - v / 18)
        plate = _shade(plate, lighting)
    if min(width, height) >= 26:
        rivet = _SMALL_RIVET if height < 60 else _RIVET
        for x in (5, width - 5 - rivet.width):
            for y in (5, height - 5 - rivet.height):
                plate.alpha_composite(rivet, (x, y))
    return plate


def _cap(amber, state):
    # Shadow, skirt, shoulder, highlight and face. Collapse the skirt on touch.
    pressed = state == "pressed"
    disabled = state == "disabled"
    if disabled:
        skirt, shoulder, light, face = "#302620", "#54453B", "#827064", "#594C43"
    elif amber:
        skirt, shoulder, light, face = "#7B3D11", "#DB8124", "#FFEAAC", "#FFBA50"
    else:
        skirt, shoulder, light, face = "#674E37", "#B99B78", "#FFF6DB", "#E3D1B3"
    if state == "active":
        face = "#FFD080" if amber else "#F8E9CE"
    if pressed:
        face = "#E79B37" if amber else "#C4AC8A"
    y = 3 if pressed or disabled else 1
    depth = 3 if y == 1 else 0
    outline = {"focus": FOCUS, "pressed": "#FFAD42", "active": "#FFE1AA"}.get(state, "#140F0C")
    return _tile((128, 26), (
        (0, 0, 0, 6, outline), (1, y, 1, 5, skirt), (1, y, 2, 5, shoulder),
        (3, y, 2 + depth, 4, light), (4, y + 1, 3 + depth, 3, face),
    ), 4, key=True)


def _photo(root, image):
    result = ImageTk.PhotoImage(image, master=root)
    root.surface_images[str(result)] = result
    return result


def install_card_styles(root, mono):
    install_keycaps(root)
    style = ttk.Style(root)
    if "CardPlate.bezel" in style.element_names():
        return

    def frame(name, backdrop, border, layers, grain):
        element = name + ".bezel"
        image = _photo(root, _tile((176, 72), layers, grain))
        style.element_create(element, "image", image, border=border, sticky="nswe", width=18, height=18,
                             padding=(2, 1, 2, 3 if name != "CardWell" else 1))
        style.layout(name + ".TFrame", [(element, {"sticky": "nswe"})])
        style.configure(name + ".TFrame", background=backdrop)

    surround = (
        (0, 0, 0, 12, "#100F0E"), (1, 1, 2, 11, "#655A4E"), (2, 1, 4, 10, "#AA9984"),
        (3, 2, 3, 9, "#4C433A"), (4, 4, 4, 8, "#191715"), (5, 5, 5, 7, "#5A5045"),
        (6, 6, 6, 6, PLATE),
    )
    frame("CardPlate", BACKGROUND, 13, surround, 5)
    frame("TimelinePlate", BACKGROUND, 13, surround, 0)
    frame("CardWell", PLATE, 8, (
        (0, 0, 0, 7, "#918474"), (0, 0, 1, 7, "#100F0E"), (2, 3, 2, 5, WELL),
    ), 3)
    frame("CardTrack", PLATE, 7, (
        (0, 0, 0, 5, "#685F54"), (0, 0, 1, 5, "#121110"), (1, 2, 2, 4, TRACK),
    ), 5)

    style.configure("CardFill.TFrame", background=PLATE)
    style.configure("CardFill.TLabel", background=PLATE)
    style.configure("Card.Preview.TLabel", background=PLATE, foreground="#FFEDD1")
    style.configure("Card.RailMeta.TLabel", background=TRACK, foreground="#EAD7BE")
    style.configure("Step.Card.Compact.TButton", background=PLATE, font=(mono, -21), padding=0)
    style.configure("Header.Card.Service.TButton", background=PLATE)


def install_keycaps(root):
    """Share one set of state images between both player grids and the card panel."""
    style = ttk.Style(root)
    if "Card.Compact.TButton.cap" in style.element_names():
        return
    for kind, amber in (("Card.Compact.TButton", False), ("Card.Service.TButton", True)):
        element = kind + ".cap"
        variants = [(s, _photo(root, _cap(amber, s))) for s in ("disabled", "pressed", "focus", "active")]
        style.element_create(element, "image", _photo(root, _cap(amber, "normal")), *variants, border=(7, 6, 7, 8),
                             padding=(2, 1, 2, 3), width=18, height=20, sticky="nswe")
        button_surface_layout(style, kind, element)
        style.configure(kind, foreground="#20150C", background=TRACK)
        style.map(kind, foreground=[("disabled", "#C7B9A7")])
