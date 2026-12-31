"""Bake supersampled Classic inlays and HUD icons without changing atlases."""
from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[1] / "assets" / "game"
S = 8
ICON_SCALE = 16


def inlay(moon: bool) -> Image.Image:
    """Model the existing 56 by 38 diamond with recessed beveled facets."""
    tile = Image.new("RGBA", (64*S, 44*S))
    pen = ImageDraw.Draw(tile)

    def rim(r: float, color: str, offset: float = 0) -> None:
        points = [(32*S, (22+offset-19*r)*S), ((32+28*r)*S, (22+offset)*S),
                  (32*S, (22+offset+19*r)*S), ((32-28*r)*S, (22+offset)*S)]
        pen.polygon(points, color)

    rim(1.04, "#100c0abe", 1)
    tile = tile.filter(ImageFilter.GaussianBlur(1.1*S))
    pen = ImageDraw.Draw(tile)
    rim(1.02, "#efdab188", .7)
    rim(1.01, "#30272a")
    rim(.95, "#775437")
    rim(.93, "#dfb065", -.35)
    rim(.88, "#ecd192", -.62)
    rim(.86, "#c48c46")
    rim(.81, "#795835")
    rim(.77, "#211c23")
    rim(.70, "#363c51" if moon else "#355929")
    if moon:
        for x, y, col in [(0, .8, "#191d28"), (0, 0, "#a29179"),
                          (-.3, -.65, "#f0e2c7")]:
            arc = [(32+x+9*cos(i*pi/80), 22+y+9*sin(i*pi/80))
                   for i in range(20, 141)]
            arc += [(35+x+7*cos(i*pi/80), 22+y+7*sin(i*pi/80))
                    for i in range(132, 27, -1)]
            pen.polygon([(u*S, v*S) for u, v in arc], col)
    else:
        for i, color in enumerate(("#86b950", "#548535", "#456524",
                                   "#77a838")):
            points = [(32, 9), (51, 22), (32, 35), (13, 22), (32, 9)]
            pen.polygon([(u*S, v*S) for u, v in
                         [points[i], points[i+1], (32, 22)]], color)
        pen.rectangle((30*S, 9*S, 34*S, 35*S), "#374022")
        pen.rectangle((31*S, 9*S, 33*S, 35*S), "#fff0bf")
        pen.line((31*S, 10*S, 31*S, 34*S), "#fff2bf", S//2)
    return tile.resize((256, 176), Image.Resampling.LANCZOS)


# Moss Court capstones in reading order.
SIGNS = (
    (((16, 21), (26, 11), (37, 22), (37, 30)),
     ((21, 30), (37, 11), (48, 21)), ((31, 19), (31, 28))),
    (((21, 9), (43, 9), (20, 33), (43, 33), (21, 9)),),
    (((23, 33), (23, 9), (45, 9)), ((34, 9), (34, 33))),
    (((33, 33), (18, 21), (32, 8), (37, 13), (28, 22), (32, 26),
      (40, 18)), ((37, 13), (46, 21), (36, 32))),
    (((21, 33), (21, 10), (43, 31), (43, 10), (31, 23)),),
    (((17, 21), (27, 10), (32, 15), (37, 10), (47, 21), (37, 32),
      (32, 27), (27, 32), (17, 21)),),
)


def inscriptions() -> Image.Image:
    """Bake amber cuts with a dark recess and a lit lower lip."""
    sheet = Image.new("RGBA", (64*len(SIGNS), 42))
    for col, paths in enumerate(SIGNS):
        tile = Image.new("RGBA", (64*S, 42*S))
        for offset, width, color in (
            (1.1, 5.4, (255, 223, 178, 150)),
            (0., 4.9, (53, 29, 10, 226)),
            (-.45, 3.2, (54, 29, 10, 182)),
            (.66, 2.55, (224, 131, 32, 209)),
            (.95, 1.35, (255, 210, 111, 240)),
        ):
            layer = Image.new("RGBA", tile.size)
            pen = ImageDraw.Draw(layer)
            for path in paths:
                points = [(round((x+offset)*S), round((y+offset)*S))
                          for x, y in path]
                pen.line(points, color, round(width*S), joint="curve")
            tile.alpha_composite(layer)
        sheet.paste(tile.resize((64, 42), Image.Resampling.LANCZOS),
                    (col*64, 0))
    return sheet


def score_star() -> Image.Image:
    """Bake a faceted gold star at the existing icon size."""
    unit = ICON_SCALE
    page = Image.new("RGBA", (24*unit, 24*unit))
    pen = ImageDraw.Draw(page)
    for i in range(10):
        points = [(12.0*unit, 12.0*unit)]
        for j in (i, i+1):
            r = 5.8 if j % 2 else 11.6
            points.append(((12+r*sin(j*pi/5))*unit, (12-r*cos(j*pi/5))*unit))
        pen.polygon(points, "#ffe5a0" if i % 2 else "#ce923b")
    return page.resize((24, 24), Image.Resampling.LANCZOS)


def icons() -> Image.Image:
    """Draw a warm enamel heart and a faceted corridor gem."""
    unit = ICON_SCALE
    page = Image.new("RGBA", (48*unit, 24*unit))
    pen = ImageDraw.Draw(page)
    for r, color in [(.69, "#f9d7a0"), (.60, "#be5141")]:
        heart = []
        for i in range(320):
            t = i*pi/160
            y = 13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t)
            heart.append(((12+r*16*sin(t)**3)*unit, (10.5-r*y)*unit))
        pen.polygon(heart, color)
    pen.ellipse((6*unit, 6*unit, 9*unit, 8*unit), "#f4ae85")
    points = [(36, 0), (44, 6), (44, 18), (36, 24), (28, 18), (28, 6)]
    for i, color in enumerate(("#e4feac", "#9acf49", "#609930",
                               "#3c7928", "#7bb635", "#c8f879")):
        pen.polygon([(x*unit, y*unit) for x, y in
                     (points[i], points[(i+1) % 6], (36, 12))], color)
    pen.polygon([(36*unit, 4*unit), (39*unit, 7*unit), (39*unit, 17*unit),
                 (36*unit, 20*unit), (33*unit, 17*unit), (33*unit, 7*unit)],
                "#a3dd50")
    return page.resize((48, 24), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    score_star().save(OUT / "score-star.png")
    icons().save(OUT / "court-icons.png")
    for name in ("jade", "moon"):
        inlay(name == "moon").save(OUT / f"inlay-{name}.png")
    inscriptions().save(OUT / "wall-runes.png")
