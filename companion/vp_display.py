"""Amber phosphor VP display. All dimensions follow the existing score slot."""
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

from .theme import FOCUS

# Stroke paths in a 6 x 10 cell. Clipped corners and a diagonal 7 distinguish
# the counters from both the stencil on Timeline tokens and a seven-segment LCD.
GLYPHS = {
    "0": ((1.5, .6), (4.5, .6), (5.4, 1.5), (5.4, 8.5), (4.5, 9.4),
          (1.5, 9.4), (.6, 8.5), (.6, 1.5), (1.5, .6), (2, .6)),
    "1": ((1.2, 2.4), (3.1, .6), (3.5, .6), (3.5, 10)),
    "2": ((.6, 2.3), (.6, 1.4), (1.4, .6), (4.6, .6), (5.4, 1.4),
          (5.4, 4), (.6, 7.6), (.6, 9.4), (6, 9.4)),
    "3": ((0, .6), (4.5, .6), (5.4, 1.5), (5.4, 4), (4.4, 5), (1.9, 5),
          (4.4, 5), (5.4, 6), (5.4, 8.5), (4.5, 9.4), (0, 9.4)),
    "4": ((.6, 0), (.6, 5.7), (5, 5.7), (5, 0), (5, 10)),
    "5": ((6, .6), (.6, .6), (.6, 4.6), (4.5, 4.6), (5.4, 5.5),
          (5.4, 8.5), (4.5, 9.4), (1.5, 9.4), (.6, 8.5), (.6, 7.8)),
    "6": ((5.4, 1.9), (4.1, .6), (1.6, .6), (.6, 1.6), (.6, 8.5),
          (1.5, 9.4), (4.5, 9.4), (5.4, 8.5), (5.4, 5.5), (4.5, 4.6), (.6, 4.6)),
    "7": ((0, .6), (5.4, .6), (5.4, 1.2), (1.5, 9.8)),
    "8": ((1.5, 5), (.6, 4.1), (.6, 1.5), (1.5, .6), (4.5, .6), (5.4, 1.5),
          (5.4, 4.1), (4.5, 5), (1.5, 5), (.6, 5.9), (.6, 8.5), (1.5, 9.4),
          (4.5, 9.4), (5.4, 8.5), (5.4, 5.9), (4.5, 5)),
    "9": ((.8, 8.5), (1.7, 9.4), (4.4, 9.4), (5.4, 8.4), (5.4, 1.5),
          (4.5, .6), (1.5, .6), (.6, 1.5), (.6, 4.5), (1.5, 5.4), (5.4, 5.4)),
    "-": ((.5, 5), (5.5, 5)),
}


@lru_cache(maxsize=64)
def phosphor(text, width, height):
    """Render the illuminated layer once per value, independent of button state."""
    scale = 4
    mask = Image.new("L", (width * scale, height * scale))
    draw = ImageDraw.Draw(mask)
    units = 8 * len(text) - 2
    pitch = min(height * .059, (width - 20) / units) * scale
    # Keep longer totals tall enough to read, even when horizontally condensed.
    vertical = min(height * .059 * scale, pitch * 1.35)
    left = (mask.width - units * pitch) / 2
    top = (mask.height - vertical * 10) / 2
    for i, digit in enumerate(text):
        points = [(left + (8 * i + x) * pitch, top + y * vertical) for x, y in GLYPHS[digit]]
        draw.line(points, fill=255, width=max(1, round(pitch * 1.12)), joint="curve")
    light = Image.new("RGBA", mask.size)
    for radius, color in ((1.35, "#FF5800"), (.44, "#FF7500"), (0, "#FFB32C")):
        alpha = mask.filter(ImageFilter.GaussianBlur(radius * pitch)) if radius else mask
        light.paste(color, (0, 0, *mask.size), alpha)
    # Subtle phosphor screen texture, with a brighter center along each stroke.
    core = mask.filter(ImageFilter.MinFilter(5))
    if pitch >= 10:
        grid = ImageDraw.Draw(core)
        for i in range(1, units):
            x = round(left + i * pitch)
            grid.line((x, 0, x, core.height), 0, width=2)
        for i in range(1, 10):
            y = round(top + i * vertical)
            grid.line((0, y, core.width, y), 0, width=2)
    light.paste("#FFE384", (0, 0, *mask.size), core)
    return light.resize((width, height), Image.Resampling.LANCZOS)


@lru_cache(maxsize=40)
def cavity(width, height, side, state):
    scale = 4
    image = Image.new("RGBA", (width * scale, height * scale))
    draw = ImageDraw.Draw(image)

    def inset(x, y, color):
        draw.rounded_rectangle((x * scale, y * scale, image.width - x * scale - 1,
                                image.height - x * scale - 1),
                               radius=(13 - x) * scale, fill=color)

    # An illuminated lower lip and shadow beneath the upper edge give depth.
    rim = {"focus": FOCUS, "hover": "#FFBE69", "pressed": "#D78232"}.get(state, "#928370")
    inset(0, 0, "#141717")
    inset(1, 2, rim)
    inset(3, 3, "#080807")
    inset(4, 6, "#554636")
    inset(5, 5, "#030303")
    inset(7, 9, "#100B08")
    # Average actual subpixel coverage without ringing into the transparent surround.
    return image.resize((width, height), Image.Resampling.BOX)


def vp_display(text, width, height, side, state="normal"):
    glass = cavity(width, height, side, state).copy()
    light = phosphor(text, width, height)
    # Keep the glow inside the metal rim even when the key moves down.
    offset = int(state == "pressed")
    glass.alpha_composite(light, (5, 5), (5, 5 - offset, width - 5, height - 5 - offset))
    if state == "disabled":
        glass = Image.blend(glass, cavity(width, height, side, state), .28)
    return glass
