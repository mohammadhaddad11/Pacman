"""Bake supplied artwork and original interface graphics for runtime blits."""
from functools import lru_cache
import json
from pathlib import Path
import random
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adventure.themes import THEMES  # noqa: E402

SIZES = (26, 32, 38, 44, 50, 56, 62, 68, 74, 80)
Box = tuple[int, int, int, int]
SOURCE = ROOT / "Assets"
OUT = ROOT / "adventure" / "art"
UI = ROOT / "app" / "art"
RESAMPLE = Image.Resampling.LANCZOS


@lru_cache
def sheet(name: str) -> Image.Image:
    """Read original art without altering the source files."""
    with Image.open(SOURCE / f"{name}.png") as image:
        return image.convert("RGBA")


def cut(name: str, box: Box, width: int = 960) -> Image.Image:
    """Crop a component using contact-sheet coordinates."""
    art = sheet(name)
    scale = art.width / width
    x1, y1, x2, y2 = box
    return art.crop((round(x1*scale), round(y1*scale),
                     round(x2*scale), round(y2*scale)))


def mask(image: Image.Image, threshold: int = 145) -> Image.Image:
    """Bake simple cutout visibility for direct image composition."""
    image = image.convert("RGBA")
    image.putalpha(image.getchannel("A").point(
        lambda value: 255 if value >= threshold else 0
    ))
    return image


def tint(image: Image.Image, rgb: tuple[int, int, int],
         strength: float = 0.4) -> Image.Image:
    """Mix the source colors with a stage-specific stone material."""
    layer = ImageOps.colorize(ImageOps.grayscale(image.convert("RGB")),
                              (9, 12, 16), rgb).convert("RGBA")
    layer.putalpha(image.getchannel("A"))
    return Image.blend(image, layer, strength)


def floor_tiles() -> list[Image.Image]:
    """Isolate square stone and lava surfaces from both source sheets."""
    boxes = [(22, 29, 104, 115), (139, 32, 214, 114),
             (252, 30, 322, 113), (354, 30, 424, 113),
             (456, 49, 524, 112), (558, 31, 632, 113),
             (650, 31, 729, 114), (757, 31, 828, 110),
             (858, 32, 933, 114)]
    lava = [(18, 26, 145, 148), (310, 28, 423, 147),
            (855, 25, 940, 143), (576, 34, 687, 141),
            (707, 28, 821, 145)]
    return [cut("blocks", box) for box in boxes] + [
        cut("blocks2", box) for box in lava
    ]


def ranger(facing: int, stride: int) -> Image.Image:
    """Draw an original lantern courier with pose-specific feet and cape."""
    art = Image.new("RGBA", (120, 142))
    d = ImageDraw.Draw(art)
    side = (-1 if facing == 3 else 1)
    silhouette = [(37, 63), (62, 54), (85, 65), (104, 122),
                  (70, 127), (38, 133), (22, 113)]
    d.polygon(silhouette, "#142532", outline="#0e1821", width=4)
    d.polygon([(42, 64), (79, 67), (95, 115), (59, 124), (31, 117)],
              "#436479", outline="#718da0", width=3)
    d.line([(49, 71), (43, 96), (42, 119)], "#789ca5", width=3)
    d.rounded_rectangle((41, 107 + stride, 57, 137 + stride), radius=5,
                        fill="#382b28", outline="#b28157", width=2)
    d.rounded_rectangle((64, 108 - stride, 82, 137 - stride), radius=5,
                        fill="#382b28", outline="#b28157", width=2)
    d.rounded_rectangle((37, 63, 85, 110), radius=11,
                        fill="#514039", outline="#ceb18a", width=3)
    d.polygon([(40, 68), (50, 65), (78, 103), (72, 109)],
              "#c4a677")
    d.line((43, 99, 80, 99), "#302827", width=7)
    d.ellipse((56, 94, 69, 106), "#e1b674", outline="#633e2a", width=2)
    d.ellipse((31, 11, 89, 76), "#9ab4b7", outline="#314851", width=4)
    d.ellipse((38, 20, 82, 71), "#365c6c", outline="#c4d7d1", width=3)
    if facing != 0:
        shift = 9 * side if facing % 2 else 0
        d.rounded_rectangle((43 + shift, 40, 75 + shift, 60), radius=7,
                            fill="#23232b", outline="#789ca0", width=2)
        d.line((51 + shift, 49, 67 + shift, 49), "#f7d897", width=3)
    else:
        d.line((59, 24, 59, 62), "#a4bdbc", width=3)
    x = 87 if side > 0 else 8
    d.rounded_rectangle((x + 1, 73, x + 22, 108), radius=4,
                        fill="#9c5132", outline="#eab378", width=3)
    d.rectangle((x + 6, 81, x + 17, 99), "#ffe199")
    d.line((x + 8, 73, x + 8, 67, x + 15, 67, x + 15, 73),
           "#eab378", width=2)
    return art


def art_at(size: int) -> dict[str, Image.Image]:
    """Prepare floor, wall, prop and actor sprites at one viewport scale."""
    h = round(size * .76)
    art = {}
    tiles = floor_tiles()
    walls = (cut("blocks", (24, 156, 206, 236)),
             cut("blocks2", (184, 187, 331, 331)),
             cut("blocks", (535, 148, 594, 218)),
             cut("blocks2", (696, 188, 820, 332)))
    ornaments = (cut("blocks", (24, 426, 95, 526)),
                 cut("blocks", (396, 436, 472, 517)),
                 cut("blocks2", (219, 512, 324, 614)),
                 cut("blocks2", (737, 513, 835, 616)))
    for i, t in enumerate(THEMES):
        for variant, tile in enumerate(t.tiles):
            art[f"{i}_floor{variant}"] = tint(
                tiles[tile], t.stone
            ).convert("RGB").resize((size, h), RESAMPLE)
        wall = tint(walls[t.wall], t.stone, .53)
        art[f"{i}_wallh"] = wall.convert("RGB").resize(
            (size + 4, max(9, round(size * .31))), RESAMPLE
        )
        top = tint(wall.crop((0, 0, wall.width, wall.height // 3)),
                   t.stone, .28)
        art[f"{i}_wallv"] = top.convert("RGB").resize(
            (max(5, size // 7), h + round(size * .24)), RESAMPLE
        )
        art[f"{i}_prop"] = ornaments[t.ornament].resize(
            (round(size * .42), round(h * .68)), RESAMPLE
        )
    roster = {
        "slime": cut("slime gums", (27, 287, 155, 372)),
        "slime1": cut("slime gums", (178, 293, 317, 369)),
        "slime2": cut("slime gums", (327, 265, 461, 350)),
        "brute": cut("Chibi Monster Enemy Concept Sheet-1",
                     (0, 47, 316, 301), 700),
        "beast": cut("Chibi Monster Enemy Concept Sheet-1",
                     (339, 0, 700, 309), 700),
        "guardian": sheet("big boss"),
        "warlord": cut("Chibi Monster Enemy Concept Sheet-1",
                       (344, 317, 700, 640), 700),
    }
    for name, src in roster.items():
        for frame in range(3):
            pose = roster.get(f"slime{frame}", src) if name == "slime" else src
            scale = .76 if not frame else (.72 if frame == 1 else .79)
            dimensions = round(size * .81), round(size * scale)
            actor = ImageOps.contain(pose, dimensions, RESAMPLE)
            art[f"{name}_{frame}"] = actor
            art[f"{name}_{frame}_ice"] = tint(actor, (100, 225, 255), .73)
    for facing in range(4):
        for frame, stride in enumerate((0, -4, 4)):
            art[f"player{facing}_{frame}"] = ImageOps.contain(
                ranger(facing, stride), (round(size * .72), round(size * .83)),
                RESAMPLE
            )
    gem_boxes = ((81, 440, 171, 582), (205, 436, 302, 585),
                 (338, 437, 437, 583), (465, 440, 565, 581))
    for i, box in enumerate(gem_boxes):
        gem = cut("slime gums", box)
        dimensions = size // 5, size // 4
        art[f"gem{i}"] = ImageOps.contain(gem, dimensions, RESAMPLE)
    art["gem4"] = tint(art["gem1"], (248, 113, 255), .8)
    gem = cut("slime gums", gem_boxes[3])
    art["relic"] = ImageOps.contain(gem, (size // 2, size // 2), RESAMPLE)
    shadow = Image.new("RGBA", (size // 2, max(3, size // 8)))
    outline = 0, 0, shadow.width-1, shadow.height-1
    ImageDraw.Draw(shadow).ellipse(outline, fill="#161b1b")
    art["shadow"] = shadow
    return art


def pack(images: dict[str, Image.Image], path: Path,
         slot: int) -> dict[str, Box]:
    """Pack images and record each atlas rectangle in pixels."""
    cols = 10
    atlas = Image.new("RGBA", (slot * cols,
                      slot * ((len(images) + cols - 1) // cols)))
    bounds = {}
    for i, (name, image) in enumerate(images.items()):
        x, y = i % cols * slot, i // cols * slot
        atlas.paste(mask(image), (x, y))
        bounds[name] = x, y, image.width, image.height
    atlas.save(path, optimize=True)
    return bounds


def ui_assets() -> None:
    """Bake fixed type sizes and original menu plate artwork."""
    letters = "".join(chr(i) for i in range(32, 127))
    ink = {"ivory": "#f2e7d1", "muted": "#a9b4b6", "gold": "#e9bd7e",
           "mint": "#a8e0bc", "red": "#f08c81", "navy": "#152223"}
    result = {}
    for size in (14, 17, 21, 27, 37, 58):
        font = ImageFont.load_default(size=size)
        cell = size + 6
        atlas = Image.new("RGBA", (len(letters) * cell, len(ink) * cell))
        draw = ImageDraw.Draw(atlas)
        for y, color in enumerate(ink.values()):
            for x, char in enumerate(letters):
                draw.text((x * cell + 2, y * cell + 2), char,
                          font=font, fill=color, anchor="la")
        mask(atlas, 110).save(UI / f"type{size}.png")
        result[size] = [round(font.getlength(char)) for char in letters]
    (UI / "type.json").write_text(json.dumps(result), encoding="utf-8")

    w, h = 622, 555
    plate = Image.new("RGB", (w, h), "#101b1d")
    draw = ImageDraw.Draw(plate)
    rng = random.Random(77)
    for y in range(h):
        for x in range(w):
            light = max(0, 1 - (((x-340)/360)**2 + ((y-243)/310)**2))
            grain = rng.randrange(0, 4)
            plate.putpixel((x, y), (15+int(22*light)+grain,
                                    24+int(43*light)+grain,
                                    27+int(34*light)+grain))
    for r in (155, 172, 197, 228):
        draw.ellipse((328-r, 245-r, 328+r, 245+r),
                     outline="#52665b", width=1)
    for x in range(32, 603, 27):
        draw.line((x, 23, x, h-26), "#223531")
    for y in range(22, h-23, 27):
        draw.line((31, y, 596, y), "#223531")
    for i in range(94):
        x, y = rng.randrange(35, 595), rng.randrange(30, 500)
        r = rng.choice((1, 1, 2))
        draw.ellipse((x, y, x+r, y+r), fill=rng.choice(
            ("#579180", "#cda776", "#325749")))
    giant = ImageOps.contain(sheet("big boss"), (488, 369), RESAMPLE)
    plate.paste(giant, ((w-giant.width)//2, 100), giant)
    for border in (0, 8, 18):
        draw.rectangle((border, border, w-1-border, h-1-border),
                       outline="#4c635e")
    plate.save(UI / "plate.png")


def main() -> None:
    """Build all distributable raster assets and the sprite manifest."""
    OUT.mkdir(parents=True, exist_ok=True)
    UI.mkdir(parents=True, exist_ok=True)
    manifest = {str(size): pack(art_at(size), OUT / f"atlas{size}.png",
                                size + 7) for size in SIZES}
    detail = {"atlases": manifest,
              "anchor": {"actors": "bottom center", "gems": "center",
                         "tiles": "top left", "props": "bottom center"},
              "animation": {"frames": [0, 1, 2], "fps": 9,
                            "directions": ["up", "right", "down", "left"]}}
    (OUT / "manifest.json").write_text(json.dumps(detail), encoding="utf-8")
    ui_assets()


if __name__ == "__main__":
    main()
