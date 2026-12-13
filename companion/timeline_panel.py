"""Static artwork beneath the live Match Console Timeline."""
from PIL import Image, ImageDraw, ImageOps

from .card_panel import player_plate
from .catalog import ROUNDS

RULER_HEIGHT = 29
RULER_INK = "#241E17"


def round_edge(width, gutter, index):
    """Use the exact same integer boundaries for the scale, wells and drop targets."""
    return gutter + (width - gutter) * index // ROUNDS


def timeline_surface(width, height, gutter, active):
    header = RULER_HEIGHT
    lane = (height - header) // 2
    surface = Image.new("RGB", (width, height), "#100F0E")
    draw = ImageDraw.Draw(surface)

    def gradient(y, h, top, bottom):
        ramp = Image.linear_gradient("L").resize((1, h))
        surface.paste(ImageOps.colorize(ramp, top, bottom).resize((width, h)), (0, y))

    gradient(0, header, "#BEA98D", "#EFDFC4")
    draw.line((0, 0, width, 0), fill="#44372C")
    draw.line((0, 1, width, 1), fill="#877058")
    draw.line((0, header - 2, width, header - 2), fill="#FFF1D6")
    draw.line((0, header - 1, width, header - 1), fill="#71604D")
    for side in range(2):
        y = header + lane * side
        gradient(y, lane, "#191919", "#232324")
        draw.rectangle((0, y, gutter - 1, y + lane - 1), fill="#100F0E")
        plate = player_plate(gutter - 2, lane - 1, side)
        surface.paste(plate, (1, y + 1), plate)
        for offset, color in ((0, "#625C54"), (1, "#080807"), (2, "#101010"), (lane - 1, "#090909")):
            draw.line((gutter, y + offset, width, y + offset), fill=color)

    for n in range(ROUNDS):
        left = round_edge(width, gutter, n)
        right = round_edge(width, gutter, n + 1)
        draw.line((left, header, left, height), fill="#090909")
        draw.line((left + 1, header, left + 1, height), fill="#474440")
        for i in range(10):
            x = left + (right - left) * i // 10
            length = 16 if i == 0 else 8 if i == 5 else 5
            y = header - 2 - length
            draw.line((x + 1, y, x + 1, header - 3), fill="#FFEDD1")
            draw.line((x, y, x, header - 3), fill="#47392B")
    draw.line((width - 1, header - 18, width - 1, height), fill="#100F0E")

    # The cursor bridges both lanes without covering the faces of the tokens.
    x = round_edge(width, gutter, active - 1)
    end = round_edge(width, gutter, active) - 1
    for inset, color in enumerate(("#B05A13", "#FFBD52", "#F58F20")):
        draw.rounded_rectangle((x + inset, header - 5 + inset, end - inset, height - 1 - inset),
                               radius=5 - inset, outline=color)
    return surface
