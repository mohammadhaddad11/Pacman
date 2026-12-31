"""Bake the approved Moss Court sprites into scale-specific Classic atlases."""
import json
import math

from PIL import Image, ImageDraw, ImageEnhance
import pygame

from bake import RES, sheet
from bake_polish import polish
from layout import HERE, KIT
from prepare_scenery import MATERIALS, OUT, candidate

WALL = HERE / "replacement"
ART = HERE.parents[1] / "assets/game"
Sprite = tuple[Image.Image, int, int]


def wall(mask: int) -> Sprite:
    """Join half-cell sockets from the approved kit at one maze vertex."""
    tile = Image.new("RGBA", (144, 128))
    elbows = {3: "NE", 9: "NW", 6: "SE", 12: "SW"}
    if mask in elbows:
        name = elbows[mask]
        corner = Image.open(WALL / (name+".png"))
        tile.alpha_composite(corner, (42 if mask & 2 else -8,
                                      -5 if mask & 1 else 25))
    else:
        upright = Image.open(WALL / "south_0_86.png")
        across = Image.open(WALL / "east_0_144.png")
        if mask & 1:
            tile.alpha_composite(upright.crop((0, 0, 44, 43)), (50, 0))
            tile.alpha_composite(upright.crop((0, 86, 44, 128)), (50, 43))
        if mask & 8:
            tile.alpha_composite(across.crop((0, 0, 72, 68)), (0, 30))
        if mask & 2:
            tile.alpha_composite(across.crop((72, 0, 144, 68)), (72, 30))
        if mask & 4:
            tile.alpha_composite(upright.crop((0, 43, 44, 128)), (50, 43))
    return tile, 72, 85


def main() -> None:
    """Build runtime-ready assets with authored screen offsets."""
    sprites = {f"wall{i}": wall(i) for i in range(1, 16)}
    for key in ("arch", "fire", "ivy", "urn", "rubble", "gem", "sole", "slime",
                *(f"leaf{i}" for i in range(8)),
                *(f"brute{c}{r}" for c in range(4) for r in range(2))):
        src = next(p for root in (KIT, OUT, WALL)
                   if (p := root / (key+".png")).is_file())
        im = Image.open(src).convert("RGBA")
        sprites[key] = im, im.width//2, im.height
    for i, name in enumerate(MATERIALS):
        im = Image.open(OUT / (name+".png")).resize((144, 86), RES)
        sprites[f"floor{i}"] = ImageEnhance.Brightness(im).enhance(.78), 0, 0
    for c in range(4):
        for r in range(2):
            for index in (1, 2):
                pose = candidate(index, c, r)
                im = Image.frombytes("RGBA", pose.get_size(),
                                     pygame.image.tobytes(pose, "RGBA"))
                sprites[f"player{index}{c}{r}"] = im, 72, 108
    raw = sheet("slime gums")
    relic = raw.crop((745, 686, 915, 945))
    relic = relic.crop(relic.getchannel("A").getbbox())
    relic.thumbnail((42, 50), RES)
    sprites["relic"] = relic, relic.width//2, relic.height
    light = Image.new("RGBA", (260, 180))
    for y in range(light.height):
        for x in range(light.width):
            fall = math.exp(-((x-130)/65)**2-((y-90)/44)**2)
            light.putpixel((x, y), (255, 166, 48, round(82*fall)))
    sprites["light"] = light, 130, 90
    ring = Image.new("RGBA", (86, 33))
    ImageDraw.Draw(ring).ellipse((3, 4, 82, 27), fill=(60, 160, 215, 96),
                                 outline=(156, 235, 255, 232), width=3)
    sprites["fright"] = ring, 43, 15
    polish(sprites)
    tables = {}
    for size in sorted({*range(32, 113, 8), 36, 44, 70, 124, 136, 152}):
        height = round(size*86/144)
        cells = []
        rects = {}
        x = y = line = 0
        for key, (im, ax, ay) in sprites.items():
            w = max(1, round(im.width*size/144))
            h = max(1, round(im.height*height/86))
            if x+w > 1024:
                x, y, line = 0, y+line, 0
            cells.append((im.resize((w, h), RES), (x, y)))
            rects[key] = (x, y, w, h, round(ax*size/144), round(ay*height/86))
            x += w
            line = max(h, line)
        page = Image.new("RGBA", (1024, y+line))
        for im, xy in cells:
            page.paste(im, xy)
        page.save(ART / f"moss{size}.png")
        tables[size] = rects
    (ART / "moss.json").write_text(json.dumps(tables), "utf-8")


if __name__ == "__main__":
    main()
