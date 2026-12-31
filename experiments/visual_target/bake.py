"""Prepare the isolated court from the unmodified, supplied source sheets."""
import json
import math
from functools import lru_cache
from pathlib import Path

import pygame
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter
from PIL import ImageFont, ImageOps

from layout import CH, CW, GEMS, H, HERE, KIT, SIZE, TORCHES, V
from layout import project
from materials import paving, planting

SOURCE = HERE.parents[1] / "experiments/source_assets"
RES = Image.Resampling.LANCZOS
Box = tuple[int, int, int, int]


@lru_cache
def sheet(name: str) -> Image.Image:
    """Load the original at native resolution."""
    return Image.open(SOURCE / (name + ".png")).convert("RGBA")


def crop(box: Box, name: str = "blocks") -> Image.Image:
    """Read a rectangle expressed on the 900-pixel-wide inventory preview."""
    src = sheet(name)
    left, top, right, base = (round(v * src.width / 900) for v in box)
    return src.crop((left, top, right, base))


def trim(im: Image.Image) -> Image.Image:
    """Discard low-opacity fringe and trim to the visible object."""
    im = im.copy()
    alpha = im.getchannel("A").point(lambda a: 0 if a < 32 else a)
    surface = pygame.image.frombytes(im.tobytes(), im.size, "RGBA")
    component = pygame.mask.from_surface(surface, 31).connected_component()
    pixels = component.to_surface(setcolor="white", unsetcolor="black")
    mask = Image.frombytes("RGB", im.size, pygame.image.tobytes(pixels, "RGB"))
    im.putalpha(ImageChops.multiply(alpha, mask.convert("L")))
    return im.crop(alpha.getbbox())


def asset(name: str, im: Image.Image, width: int, height: int) -> None:
    """Save one uniformly scaled, antialiased sprite."""
    ImageOps.contain(trim(im), (width, height), RES).save(KIT / (name+".png"))


def inlays(floor: Image.Image) -> None:
    """Place the two fixed stone inlays on the paving."""
    emblem = crop((124, 30, 207, 111)).convert("RGB")
    emblem = ImageEnhance.Color(emblem).enhance(.62)
    emblem = ImageEnhance.Brightness(emblem).enhance(.70)
    for fx, fy in ((3.5, .48), (3.5, 5.94)):
        cx, cy = project(fx, fy)
        floor.paste(emblem.resize((82, 49), RES), (cx-41, cy-24))


def room_layers() -> tuple[Image.Image, list[tuple[float, str, int, int]]]:
    """Return the original room placements and contact-shadow mask."""
    # Offset soft cast shadows and tight ground shadows, below all volumes.
    shadows = Image.new("L", SIZE)
    d = ImageDraw.Draw(shadows)
    layers: list[tuple[float, str, int, int]] = []

    def place(key: str, x: float, y: float, depth: float,
              lift: int = 0, shadow: int = 0) -> None:
        px, py = project(x, y)
        layers.append((depth, key, px, py-lift))
        if shadow:
            d.ellipse((px-shadow, py-6, px+shadow+5, py+6), fill=165)

    x: float
    y: float
    for x, y in H:
        px, py = project(x, y)
        d.rounded_rectangle((px-9, py-6, px+CW+11, py+22), 8, fill=190)
        place("wall", x+.5, y+.12, y)
    for x, y in V:
        px, py = project(x, y)
        d.rectangle((px-20, py-2, px+34, py+CH+11), fill=178)
        place("vertical", x, y+1, y+.91)
    for x, y in ((0, 0), (7, 0), (0, 7), (7, 7), (1, 2), (6, 2),
                 (1, 5.4), (6, 5.4), (2, 3.5), (4, 3.5)):
        place("ivy", x, y+.13, y+.14, shadow=22)
    for x in (1.58, 5.42):
        place("gate", x, .06, .07)
    place("arch", 3.5, .12, .14)
    for x in (2.60, 4.40):
        place("pier", x, .10, .11)
        place("banner", x, .08, .12, 23)
    for i, (x, y) in enumerate(((.33, 1.24), (6.61, 1.07),
                                (1.31, 2.13), (5.86, 5.60),
                                (.57, 6.78), (6.58, 6.70))):
        place(f"plant{i % 3}", x, y, y)
    for x, y in TORCHES:
        place("fire", x, y+.17, y+.18, shadow=18)
    for key, x, y in (("urn", .53, .71), ("blueurn", .78, .73),
                      ("rubble", 6.50, .66), ("urn", 6.42, 6.48),
                      ("rubble", .47, 6.48), ("blueurn", .66, 6.53),
                      ("slime", 4.80, 2.32), ("brute00", 5.35, 4.64)):
        place(key, x, y, y, shadow=28 if key in ("slime", "brute00") else 14)
    for x, y in GEMS:
        place("gem", x, y, y, 8, 9)
    return shadows, layers


def shade_floor(floor: Image.Image, shadows: Image.Image) -> Image.Image:
    """Apply the original room shadow treatment to a floor plate."""
    return Image.composite(Image.new("RGB", SIZE, "#1b191b"), floor,
                           shadows.filter(ImageFilter.GaussianBlur(8)))


def prepare() -> None:
    """Bake materials, sprites, static shadows, light falloff and Arial HUD."""
    KIT.mkdir(exist_ok=True)
    props = {
        "wall": ((16, 138, 203, 232), 150, 84),
        "pier": ((210, 124, 265, 244), 52, 91),
        "ivy": ((101, 248, 182, 387), 61, 103),
        "arch": ((352, 240, 567, 389), 180, 119),
        "gate": ((571, 249, 740, 387), 150, 114),
        "fire": ((18, 396, 95, 498), 46, 65),
        "urn": ((452, 408, 514, 486), 39, 47),
        "blueurn": ((513, 409, 570, 485), 32, 39),
        "rubble": ((623, 404, 699, 482), 46, 47),
        "banner": ((231, 399, 285, 481), 31, 46),
    }
    for key, (box, w, h) in props.items():
        asset(key, crop(box), w, h)
    asset("gem", crop((74, 410, 161, 548), "slime gums"), 24, 39)
    asset("slime", crop((220, 9, 435, 213), "slime gums"), 79, 68)
    for name, file, w, h in (("hero", "Player/normallink", 75, 96),
                             ("brute", "Bokoblin", 90, 84)):
        src = sheet(file)
        for row in range(2 if name == "hero" else 1):
            for col in range(4 if name == "hero" else 1):
                box = (col*src.width//4, row*src.height//2,
                       (col+1)*src.width//4, (row+1)*src.height//2)
                asset(f"{name}{col}{row}", src.crop(box), w, h)
    # Build north-south runs from flat materials. A sprite is never skewed.
    cap = crop((219, 131, 252, 148)).convert("RGB")
    face = crop((51, 181, 154, 216)).convert("RGB")
    block = Image.new("RGBA", (45, CH+44))
    for i in range(4):
        tex = cap.rotate(90*i, expand=True)
        tex = ImageEnhance.Color(tex).enhance(.68)
        start = round(CH*i/4)
        end = round(CH*(i+1)/4)
        block.paste(tex.resize((45, end-start), RES), (0, start))
        d = ImageDraw.Draw(block)
        d.line((1, start, 42, start), fill="#b8a17d")
        d.line((0, end-1, 44, end-1), fill="#534834")
    rim = ImageDraw.Draw(block)
    rim.line((0, 0, 0, CH-1), fill='#b6a588', width=2)
    rim.line((44, 0, 44, CH-1), fill='#695a43', width=2)
    block.paste(face.resize((45, 44), RES), (0, CH))
    block.save(KIT / "vertical.png")
    floor = paving(crop((27, 33, 56, 53)))
    inlays(floor)
    for i in range(3):
        planting(i).save(KIT / f"plant{i}.png")
    shadows, layers = room_layers()
    floor = shade_floor(floor, shadows)
    floor.save(KIT / "ground.png")
    (KIT / "layers.json").write_text(json.dumps(sorted(layers)), "utf-8")
    shade = Image.new("RGBA", (SIZE[0]//4, SIZE[1]//4))
    lamps = [project(x, y) for x, y in TORCHES]
    lamps += [project(3.5+s, .06) for s in (-.48, .48)]
    for j in range(shade.height):
        for i in range(shade.width):
            px, py = 4*i, 4*j
            glow = max(math.exp(-((px-x)/86)**2-((py-y+37)/67)**2)
                       for x, y in lamps)
            edge = ((px-560)/680)**2 + ((py-430)/560)**2
            cool = min(.40, .075+.13*edge)*(1-glow)
            warm = .38*glow
            total = cool+warm
            rgb = tuple(round((c*cool+w*warm)/total) for c, w in
                        zip((13, 26, 42), (255, 173, 52)))
            shade.putpixel((i, j), (*rgb, round(total*255)))
    shade.resize(SIZE, Image.Resampling.BICUBIC).save(KIT / "grade.png")
    shadow = Image.new("RGBA", (76, 28))
    pen = ImageDraw.Draw(shadow)
    for i in range(12):
        pen.ellipse((3+i, 3+i//2, 72-i, 24-i//2), fill=(15, 16, 20, 8+9*i))
    shadow.filter(ImageFilter.GaussianBlur(2)).save(KIT / "sole.png")
    hud = Image.new("RGBA", (SIZE[0], 51), "#171d20")
    pen = ImageDraw.Draw(hud)
    arial = Path("C:/Windows/Fonts/arial.ttf")
    font = ImageFont.truetype(str(arial), 19)
    pen.text((32, 13), "Moss Court", font=font, fill="#f0e6cf")
    pen.text((SIZE[0]-36, 15), "8 gems", anchor="ra",
             font=ImageFont.truetype(str(arial), 16), fill="#d3d1bb")
    hud.alpha_composite(Image.open(KIT / "gem.png").resize((12, 19), RES),
                        (SIZE[0]-107, 15))
    pen.line((32, 49, SIZE[0]-32, 49), fill="#534d40")
    hud.save(KIT / "hud.png")


if __name__ == "__main__":
    prepare()
