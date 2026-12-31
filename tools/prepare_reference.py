"""Bake reference dungeon materials, supplied poses and clean HUD glyphs."""
import argparse
import json
from pathlib import Path
import random
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.board import SIZES  # noqa: E402
from tools.bake_geometry import Baked, prism, tile, wall_shadow  # noqa: E402
from tools.prepare_art import RESAMPLE, cut, mask, sheet  # noqa: E402

ART = ROOT / "assets" / "game"
OUT = ART / "reference"
RGB = tuple[int, int, int]
AtlasRect = tuple[int, int, int, int, int, int]


def tight(art: Image.Image) -> Image.Image:
    """Trim invisible padding without resizing or altering the design."""
    rgba = mask(art, 135)
    bounds = rgba.getbbox()
    if bounds is None:
        raise ValueError("A pose has no visible pixels.")
    return rgba.crop(bounds)


def pose(name: str, col: int, row: int, rows: int) -> Image.Image:
    """Extract one pose from a supplied regular frame sheet."""
    src = sheet(name)
    return tight(src.crop((col*src.width//4, row*src.height//rows,
                           (col+1)*src.width//4, (row+1)*src.height//rows)))


def stone(src: Image.Image, color: RGB, strength: float = .78) -> Image.Image:
    """Bake a duotone material from the original stone detail."""
    tinted = ImageOps.colorize(ImageOps.grayscale(src), (15, 18, 18), color)
    return Image.blend(src.convert("RGB"), tinted, strength)


def floor(size: int, height: int, variant: int, light: str) -> Image.Image:
    """Prepare subtle floor variations and lighting baked into the tile."""
    boxes = ((39, 39, 88, 77), (365, 51, 418, 97), (873, 42, 921, 91),
             (571, 41, 621, 90), (295, 36, 326, 73), (673, 40, 716, 90))
    art = ImageOps.fit(cut("blocks", boxes[variant]).convert("RGB"),
                       (size, height), RESAMPLE)
    if variant & 1:
        art = ImageOps.mirror(art)
    if variant & 2:
        art = ImageOps.flip(art)
    rgb = {"base": (82, 94, 83), "lit": (107, 99, 76),
           "shade": (63, 75, 68)}[light]
    art = stone(art, rgb, .91)
    d = ImageDraw.Draw(art)
    d.line((0, height-1, size, height-1), fill="#30372e")
    d.line((0, 0, 0, height-1), fill="#30372e")
    if variant % 3 != 0:
        cut_at = (2 + variant % 2)*height//5
        d.line((0, cut_at, size, cut_at), fill="#343e33")
        x = (2 + variant % 3)*size//6
        d.line((x, cut_at, x, height), fill="#30392f")
    return art


def architecture(size: int) -> dict[str, Baked]:
    """Bake thick connected walls, recessed ground, and the outer enclosure."""
    materials = {}
    for variant in range(3):
        front_src = cut("blocks", (26, 183, 204, 235))
        cap_src = cut("blocks", (25, 157, 205, 181))
        front = stone(front_src, (153, 136, 107), .56)
        cap = stone(cap_src, (178, 159, 115), .66)
        if variant % 2:
            cap, front = ImageOps.mirror(cap), ImageOps.mirror(front)
        cap = ImageEnhance.Brightness(cap).enhance(1+.035*variant)
        materials[variant] = cap, front

    cap, front = materials[0]
    dark = (ImageEnhance.Brightness(cap).enhance(.68),
            ImageEnhance.Brightness(front).enhance(.68))
    parts = {}
    horizontal = (-.156, -.517, .156, .517)
    vertical = (-.264, -.155, .264, .155)
    joint = (-.158, -.158, .158, .158)
    for v, pair in materials.items():
        parts[f"h{v}"] = prism(size, horizontal, .49, pair)
        parts[f"v{v}"] = prism(size, vertical, .49, pair, cap_only=True)
    parts["front"] = prism(size, horizontal, .33, materials[1])
    parts["post"] = prism(size, joint, .49, materials[0])
    parts["post_front"] = prism(size, joint, .33, materials[1])
    parts["cliff"] = prism(size, (-.22, -.52, .22, .52), .54, dark)
    parts["base"] = prism(size, horizontal, .04, dark, -.24)
    parts["shade_h"] = wall_shadow(size, horizontal)
    parts["shade_v"] = wall_shadow(size, vertical)
    for variant in range(6):
        for light in ("base", "lit", "shade"):
            material = floor(size, size, variant, light)
            parts[f"floor{variant}_{light}"] = tile(size, material)
    return parts


def radial(w: int, h: int, rgb: RGB, strength: int) -> Image.Image:
    """Bake a soft light pool or a contact shadow."""
    art = Image.new("RGBA", (w, h))
    for y in range(h):
        for x in range(w):
            t = max(0., 1 - ((2*x/w-1)**2 + (2*y/h-1)**2))
            if t:
                art.putpixel((x, y), (*rgb, int(strength*t*t)))
    return art


def greenery(size: int) -> Image.Image:
    """Bake a few small leaf clusters for the visual-only perimeter."""
    out = Image.new("RGBA", (size, size//3))
    d = ImageDraw.Draw(out)
    rng = random.Random(32)
    for _ in range(52):
        x = rng.randrange(size//10, size-size//10)
        y = rng.randrange(2, out.height-2)
        dx = rng.choice((-1, 1))*rng.randint(3, max(5, size//8))
        d.polygon(((x, y), (x+dx//2, y-4), (x+dx, y-2),
                   (x+dx//2, y+2)),
                  rng.choice(("#334833", "#436054", "#61774a", "#526843")))
    return out


def creek(size: int) -> Image.Image:
    """Prepare one dark water tile from the supplied environment atlas."""
    raw = cut("blocks", (452, 48, 520, 113))
    water = stone(raw, (69, 118, 125), .62)
    return ImageOps.fit(water, (round(size*.88), round(size*.64)+1),
                        RESAMPLE)


def cascade(size: int) -> Image.Image:
    """Extract just the blue waterfall from the local concept scene."""
    raw = cut("pac1", (1, 204, 62, 351), 860)
    alpha = Image.new("L", raw.size)
    pixels = raw.tobytes()
    for y in range(raw.height):
        for x in range(raw.width):
            i = (y*raw.width+x)*4
            red, green, blue = pixels[i:i+3]
            edge = min(1., x/7, (raw.width-x-1)/7, y/12, (raw.height-y-1)/10)
            strength = min(1., max(0., (blue-max(red, green)-7)/32))
            alpha.putpixel((x, y), round(255*edge*strength))
    raw.putalpha(alpha)
    return ImageOps.contain(raw, (round(size*.77), round(size*1.76)),
                            RESAMPLE)


def make_kit(size: int) -> dict[str, Image.Image]:
    """Bake a reference art kit at one screen scale."""
    art = {}
    art["shadow"] = radial(round(size*.76), size//4, (5, 10, 8), 194)
    art["frost"] = radial(round(size*.72), size//3, (85, 213, 247), 145)
    art["torchlight"] = radial(round(size*1.60), size, (244, 136, 49), 107)
    art["underlight"] = radial(round(size*2.8), round(size*1.78),
                               (141, 118, 67), 26)
    art["gemlight"] = radial(size//3, size//5, (144, 233, 50), 39)
    art["creek"] = creek(size)
    art["cascade"] = cascade(size)
    art["waterlight"] = radial(size, size//2, (54, 150, 190), 91)
    art["ground_halo"] = radial(size*3, size*2, (57, 77, 54), 118)
    art["gem"] = ImageOps.contain(
        tight(cut("slime gums", (78, 441, 175, 584))),
        (size//5, size//4), RESAMPLE
    )
    art["relic"] = ImageOps.contain(
        tight(cut("slime gums", (468, 442, 565, 580))),
        (round(size*.33), round(size*.40)), RESAMPLE
    )
    for name, box, wr, hr in (
        ("torch", (22, 425, 97, 530), .42, .63),
        ("pillar", (118, 260, 204, 411), .49, .82),
        ("gate", (619, 266, 787, 405), 1.39, .92),
        ("rubble", (675, 449, 744, 514), .38, .24),
        ("pot", (477, 440, 550, 518), .34, .39),
    ):
        source = tight(cut("blocks", box))
        if name == "gate":
            w, h = source.size
            patch_w, patch_h = round(w*.20), round(h*.17)
            blank = ImageOps.fit(
                cut("blocks", (251, 150, 271, 168)),
                (patch_w, patch_h), RESAMPLE
            )
            stencil = Image.new("L", (patch_w, patch_h))
            ImageDraw.Draw(stencil).ellipse(
                (0, 0, patch_w-1, patch_h-1), fill=255
            )
            source.paste(blank, (round(w*.40), round(h*.04)), stencil)
        art[name] = ImageOps.contain(source,
                                     (round(size*wr), round(size*hr)),
                                     RESAMPLE)
    art["ivy"] = greenery(size)
    for direction, col in enumerate((3, 2, 0, 1)):
        for kind, name, wr, hr in (
            ("player", "Player/normallink", .70, .90),
            ("powered", "Player/Superlink", .74, .90),
            ("brute", "Bokoblin", .88, .80),
            ("guardian", "Guardian", .93, .66),
            ("beast", "Lynel", .85, .90),
        ):
            art[f"{kind}{direction}"] = ImageOps.contain(
                pose(name, col, 0, 2), (round(size*wr), round(size*hr)),
                RESAMPLE
            )
    for row in range(4):
        art[f"slime{row}"] = ImageOps.contain(
            pose("Slime", 0, row, 4),
            (round(size*.68), round(size*.45)), RESAMPLE
        )
    return art


def pack(size: int) -> dict[str, AtlasRect]:
    """Pack static sprites and projected parts with authored ground origins."""
    art = {key: Baked(im, 0, 0) for key, im in make_kit(size).items()}
    art.update(architecture(size))
    bounds = {}
    cols, width = 8, round(size*13)
    atlas = Image.new("RGBA", (width, round(size*19)))
    x, y, row_h = 0, 0, 0
    for i, (key, baked) in enumerate(art.items()):
        im = baked.sprite
        if x+im.width > width or (i and i % cols == 0):
            x, y, row_h = 0, y+row_h, 0
        atlas.paste(im, (x, y))
        bounds[key] = x, y, im.width, im.height, baked.x, baked.y
        x += im.width
        row_h = max(row_h, im.height)
        if y + row_h > atlas.height:
            raise ValueError("Atlas row exceeds its allocated height.")
    folder = OUT/"elevated"
    folder.mkdir(parents=True, exist_ok=True)
    atlas.crop((0, 0, atlas.width, y+row_h)).save(
        folder/f"atlas{size}.png", optimize=True
    )
    return bounds


def fonts(path: Path) -> None:
    """Prepare fixed Arial glyph pages using offline font rendering."""
    glyphs = "".join(chr(i) for i in range(32, 127))
    colors = ("#f2ecdf", "#a6b5ad", "#efd09a", "#b6dca7", "#f39e89", "#192522")
    metrics = {}
    for size in (14, 17, 21, 27, 37, 58):
        font = ImageFont.truetype(str(path), size)
        cell = size+6
        atlas = Image.new("RGBA", (cell*len(glyphs), cell*len(colors)))
        d = ImageDraw.Draw(atlas)
        for row, color in enumerate(colors):
            for col, char in enumerate(glyphs):
                d.text((col*cell+2, row*cell+2), char, font=font,
                       anchor="la", fill=color)
        atlas.save(ART/f"type{size}.png", optimize=True)
        metrics[size] = [round(font.getlength(g)) for g in glyphs]
    (ART/"type.json").write_text(json.dumps(metrics), encoding="utf-8")


def menu_plate() -> None:
    """Show a supplied guardian pose against a simple dark menu plate."""
    plate = Image.new("RGBA", (622, 555), (18, 27, 28, 255))
    wash = radial(622, 555, (60, 82, 62), 128)
    plate.alpha_composite(wash)
    guardian = ImageOps.contain(pose("Guardian", 0, 0, 2),
                                (428, 381), RESAMPLE)
    center = (622-guardian.width)//2, (555-guardian.height)//2
    plate.alpha_composite(guardian, center)
    plate.convert("RGB").save(ART/"plate.png", optimize=True)


def main() -> None:
    """Bake PNGs and geometry metadata for the shared reference dungeon."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", required=True, type=Path)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    data = {size: pack(size) for size in SIZES}
    (OUT/"elevated"/"manifest.json").write_text(
        json.dumps(data), encoding="utf-8"
    )
    fonts(args.font)
    menu_plate()


if __name__ == "__main__":
    main()
