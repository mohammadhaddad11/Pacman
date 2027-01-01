"""Bake Classic HUD icons and fixed-advance Arial numerals offline."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / "assets/game"
S = 6
ICON_SCALE = 12


def numerals() -> Image.Image:
    """Fit high-resolution Arial figures to the approved type advances."""
    colors = ("#f2ecdf", "#a6b5ad", "#efd09a", "#b6dca7", "#f39e89", "#192522")
    metrics = json.loads((OUT / "type.json").read_text("utf-8"))
    sizes = (14, 17, 21, 27)
    page = Image.new("RGBA", (330, sum((n+6)*6 for n in sizes)))
    y = 0
    for size in sizes:
        cell = size+6
        advance = metrics[str(size)][16:26]
        assert len(set(advance)) == 1
        font = ImageFont.truetype("arial.ttf", size*8)
        for digit in range(10):
            mask = Image.new("L", (cell*8, cell*8))
            ImageDraw.Draw(mask).text(
                ((2+advance[0]/2)*8, 16), str(digit), font=font,
                anchor="ma", fill=255, stroke_width=2 if size <= 17 else 1)
            alpha = mask.resize((cell, cell), Image.Resampling.LANCZOS)
            for row, color in enumerate(colors):
                glyph = Image.new("RGBA", alpha.size, color)
                glyph.putalpha(alpha)
                page.paste(glyph, (digit*cell, y+row*cell))
        y += cell*6
    return page


def icons() -> Image.Image:
    """Use the numeric shortcut as the column and active state as the row."""
    sheet = Image.new("RGBA", (920, 148))
    for row, color in enumerate(("#a4a8ae", "#f4ca71")):
        for key in range(11):
            unit = ICON_SCALE
            tile = Image.new("RGBA", (20*unit, 20*unit))
            d = ImageDraw.Draw(tile)

            stroke = 2*unit

            def path(*xy: int) -> None:
                coords = [i*unit for i in xy]
                d.line(coords, color, stroke, joint="curve")
                for x, y in (coords[:2], coords[-2:]):
                    d.ellipse((x-unit, y-unit, x+unit, y+unit), color)

            def solid(*xy: int) -> None:
                d.polygon([i*unit for i in xy], color)

            if key == 0:
                d.arc((3*unit, 3*unit, 17*unit, 17*unit), 207, 505,
                      color, stroke)
                solid(1, 3, 1, 10, 8, 9)
            elif key == 1:
                solid(2, 5, 10, 1, 18, 5, 17, 12, 10, 19, 3, 12)
                d.polygon([(10*unit, 4*unit), (15*unit, 6*unit),
                           (14*unit, 11*unit), (10*unit, 15*unit)],
                          "#906326" if row else "#616771")
            elif key == 2:
                solid(2, 3, 13, 10, 2, 17)
                path(16, 3, 16, 17)
            elif key == 3:
                path(10, 2, 10, 18)
                path(2, 5, 18, 15)
                path(2, 15, 18, 5)
                path(7, 2, 10, 5, 13, 2)
                path(7, 18, 10, 15, 13, 18)
            elif key == 4:
                for x in (6, 14):
                    d.ellipse(((x-4)*unit, 3*unit, (x+4)*unit, 11*unit), color)
                solid(2, 8, 10, 6, 18, 8, 10, 17)
            elif key == 5:
                for x in (2, 10):
                    path(x, 4, x+6, 10, x, 16)
            elif key == 6:
                solid(6, 12, 15, 2, 19, 1, 18, 5, 8, 14)
                path(3, 17, 7, 13)
                path(3, 9, 11, 17)
                if row:
                    d.line((8*unit, 12*unit, 18*unit, 2*unit),
                           "#fff2bc", unit)
                    sword = tile.resize((24, 24), Image.Resampling.LANCZOS)
                    sheet.paste(sword, (96, 48))
            elif key == 7:
                d.ellipse((2*unit, 2*unit, 18*unit, 18*unit),
                          outline=color, width=stroke)
                path(10, 5, 10, 10, 14, 12)
            elif key == 8:
                path(3, 3, 3, 17)
                solid(17, 3, 6, 10, 17, 17)
            elif key == 10:
                for sign in (-1, 1):
                    arc = [(x, round(unit*(10+sign*6*(1-((x/unit-10)/9)**2))))
                           for x in range(unit, 19*unit+1)]
                    d.line(arc, color, stroke)
                d.ellipse((7*unit, 7*unit, 13*unit, 13*unit), color)
            else:
                for y in (4, 10, 16):
                    path(2, y, 5, y)
                    path(8, y, 18, y)
            sheet.paste(tile.resize((24, 24), Image.Resampling.LANCZOS),
                        ((288 if key == 10 else key*24), row*24))
    track = Image.new("RGBA", (112*S, 24*S))
    pen = ImageDraw.Draw(track)
    pen.rounded_rectangle((0, 0, 112*S-1, 14*S-1), 7*S, "#271f17")
    pen.rounded_rectangle((S, S, 111*S, 13*S), 6*S, "#30281f", "#ba955b", S)
    pen.rounded_rectangle((0, 16*S, 106*S-1, 24*S-1), 4*S, "#f3be51")
    pen.line((4*S, 18*S, 102*S, 18*S), "#ffe7a3", S)
    sheet.paste(track.resize((112, 24), Image.Resampling.LANCZOS), (124, 48))

    panel = Image.new("RGBA", (920*S, 72*S))
    pen = ImageDraw.Draw(panel)
    pen.rounded_rectangle((0, 0, 920*S-1, 72*S-1), 15*S, (12, 16, 22, 201))
    pen.line((104*S, 16*S, 104*S, 56*S), (209, 198, 166, 78), S)
    sheet.paste(panel.resize((920, 72), Image.Resampling.LANCZOS), (0, 76))
    keycap = Image.new("RGBA", (32*S, 26*S))
    ImageDraw.Draw(keycap).rounded_rectangle(
        (0, 0, 32*S-1, 26*S-1), 4*S, "#5c4624", "#e1b75d", S)
    sheet.paste(keycap.resize((32, 26), Image.Resampling.LANCZOS), (248, 0))
    return sheet


if __name__ == "__main__":
    icons().save(OUT / "indicators.png")
    numerals().save(OUT / "hud-digits.png")
