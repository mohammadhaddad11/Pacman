"""Prepare supplied paving, vegetation and a separate player-camera study."""
import json
import random

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFont, ImageOps
import pygame

from bake import RES, inlays, room_layers, shade_floor, sheet
from compare import verify_walls
from court import Court, Pose
from layout import CH, CW, HERE, OX, OY, SIZE, clear, project
from prepare_replacement import clean

OUT = HERE / "scenery"
MATERIALS = ("clean", "cracked", "moss", "mineral")


def join_edges(im: Image.Image, base: Image.Image) -> Image.Image:
    """Feather to shared stone profiles and a narrow horizontal mortar bed."""
    w, h = im.size
    seam = Image.blend(base.crop((0, 0, 1, h)), base.crop((w-1, 0, w, h)), .5)
    result = im.copy()
    for i in range(max(2, w//48)):
        weight = (1-i/max(2, w//48))**2
        for x in (i, w-1-i):
            strip = im.crop((x, 0, x+1, h))
            result.paste(Image.blend(strip, seam, weight), (x, 0))
    mortar = Image.new("RGB", (w, 1), (66, 58, 49))
    for y in (0, h-1):
        result.paste(mortar, (0, y))
    return result


def floors() -> list[Image.Image]:
    """Bake four opaque masters and verify all directed pairs at both sizes."""
    raw = sheet("wall1")
    tiles = []
    for i in range(4):
        x, y = 32 + 768*(i % 2), 73 + 512*(i//2)
        rgba = raw.crop((x, y, x+704, y+381))
        # Fill source mortar and bevel transparency with the joint material.
        tex = Image.new("RGBA", rgba.size, (66, 58, 49, 255))
        tex.alpha_composite(clean(rgba))
        tile = tex.convert("RGB").resize((288, 172), RES)
        # Keep each authored stone intact across the staggered courses.
        tile = ImageChops.offset(tile, 59, 0)
        tiles.append(tile)
    for size in ((288, 172), (CW, CH)):
        scaled = [im.resize(size, RES) for im in tiles]
        joined = [join_edges(im, scaled[0]) for im in scaled]
        w, h = size
        for i, tile in enumerate(joined):
            if w == 288:
                tile.save(OUT / (MATERIALS[i]+".png"))
            for other in joined:
                assert tile.crop((0, 0, 1, h)).tobytes() == other.crop(
                    (w-1, 0, w, h)).tobytes()
                assert tile.crop((0, 0, w, 1)).tobytes() == other.crop(
                    (0, h-1, w, h)).tobytes()
        tiles = joined
    return tiles


def prepare() -> None:
    """Lay staggered courses and root plants at blocked wall cells."""
    OUT.mkdir(exist_ok=True)
    tiles = floors()
    rng = random.Random(712)
    bed = Image.new("RGB", (CW*7, CH*7))
    for row in range(7):
        offset = rng.randrange(20, CW-20)
        previous = -1
        for col in range(8):
            weights = [4., 2., 4. if row in (0, 6) or col in (0, 7)
                       else 1.5, 1.8]
            if previous >= 0:
                weights[previous] *= .18
            previous = rng.choices(range(4), weights=weights)[0]
            tile = tiles[previous]
            if rng.random() < .45:
                tile = ImageOps.mirror(tile)
            bed.paste(tile, (col*CW-offset, row*CH))
    ground = Image.new("RGB", SIZE, "#171d20")
    ground.paste(ImageEnhance.Brightness(bed).enhance(.83), (OX, OY))
    inlays(ground)
    shadows, _ = room_layers()
    shade_floor(ground, shadows).save(OUT / "ground.png")
    src = sheet("addons")
    for i in range(8):
        j, k = i % 4, i//4
        box = (src.width*j//4, 550*k, src.width*(j+1)//4,
               550 if k == 0 else src.height)
        cut = clean(src.crop(box))
        cut = cut.crop(cut.getchannel("A").getbbox())
        target = (48, 56) if k == 0 else (63, 41)
        ImageOps.contain(cut, target, RES).save(OUT / f"leaf{i}.png")
    old = json.loads((HERE / "replacement/layers.json").read_text("utf-8"))
    layers = [r for r in old if not r[1].startswith("plant")]
    # Vines attach at the cap and drape down the face. Ground plants root
    # against the wall base, clear of the passable-foot boundary.
    for i, x, y in ((0, 2.25, 0.), (1, 5.97, .0), (2, 1.40, 2.),
                    (3, 3.35, 3.5), (1, 5.45, 5.4), (0, 2.1, 7.),
                    (2, 5.7, 7.), (4, .25, 1.4), (6, 6.74, 1.),
                    (7, 1.25, 2.20), (5, 5.82, 5.60), (6, 1.5, 5.55),
                    (6, 2.18, 3.69), (5, 5.76, 2.19),
                    (4, .24, 6.72), (7, 6.76, 6.69)):
        assert not clear(x, y)
        px, py = project(x, y)
        layers.append([y+.16, f"leaf{i}", px, py+(3 if i < 4 else 11)])
    (OUT / "layers.json").write_text(json.dumps(sorted(layers)), "utf-8")


def candidate(index: int, col: int, row: int) -> pygame.Surface:
    """Register the elevated sheet on its sole using a common uniform scale."""
    src = sheet(f"player{index}")
    left, top = src.width*col//4, src.height*row//2
    cut = clean(src.crop((left, top, src.width*(col+1)//4,
                          src.height*(row+1)//2)))
    box = cut.getchannel("A").getbbox()
    assert box
    im = cut.crop(box)
    scale = 96/400
    im = im.resize((round(im.width*scale), round(im.height*scale)), RES)
    anchor = ((232, 227, 225, 218), (220, 123, 309, 225))[row][col]
    x = 72-round((anchor-box[0])*scale)
    assert 0 <= x <= 144-im.width and im.height <= 108
    out = Image.new("RGBA", (144, 108))
    out.paste(im, (x, 108-im.height))
    return pygame.image.frombytes(out.tobytes(), out.size, "RGBA")


def review() -> None:
    """Render the default scene and compare all poses on one floor anchor."""
    court = Court()
    verify_walls(court)
    court.render(Pose())
    pygame.image.save(court.screen, OUT / "moss-court.png")
    names = ("Existing", "Player 1 · sword drawn", "Player 2 · sword stowed")
    panel = Image.new("RGB", (8*128, 3*150+32), "#171d20")
    pen = ImageDraw.Draw(panel)
    font = ImageFont.truetype("arial.ttf", 16)
    for j, name in enumerate(names):
        pen.text((10, 32+j*150), name, font=font, fill="white")
        for i in range(8):
            c, r = i % 4, i//4
            if j:
                court.art[f"hero{c}{r}"] = candidate(j, c, r)
            p = Pose(2.9, 5.58, c, float(r))
            court.render(p)
            px, py = project(p.x, p.y)
            part = court.screen.subsurface((px-64, py-111, 128, 122))
            panel.paste(Image.frombytes("RGB", part.get_size(),
                                        pygame.image.tobytes(part, "RGB")),
                        (i*128, 56+j*150))
            if j == 0:
                text = ("Front", "Left", "Right", "Back")[c]
                pen.text((i*128+8, 7), text+(" · step" if r else " · idle"),
                         font=font, fill="#dedacb")
    panel.save(OUT / "player-study.png")


if __name__ == "__main__":
    prepare()
    pygame.display.init()
    try:
        review()
    finally:
        pygame.display.quit()
