"""Bake Moss Court's interior sockets and inspect their full-HD calibration."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from app.graphics import UI_ART

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT/"experiments/source_assets/lvl1"/"Moss_Court_Interior_Wall_Kit"
KIT = KIT/"sprites"
OUT = ROOT/"artifacts/screenshots/interior-wall-review"
TILE, ROW, WIDTH, DEPTH, RISE = 124, 74, 50, 28, 45
AX, AY = TILE//2, ROW//2+RISE
STAMP = (TILE, ROW+RISE)
RESAMPLE = Image.Resampling.LANCZOS
Box = tuple[int, int, int, int]


def material(sheet: Image.Image, box: Box, size: tuple[int, int]
             ) -> Image.Image:
    """Sample only stone inside the silhouette and discard the sheet matte."""
    return sheet.crop(box).convert("RGB").resize(size, RESAMPLE)


def socket(mask: int, cap: Image.Image, face: Image.Image,
           spine: Image.Image, end: Image.Image) -> Image.Image:
    """Extrude the union of socket arms, leaving shared interfaces open."""
    tile = Image.new("RGBA", STAMP)
    left, right = AX-WIDTH//2, AX+WIDTH//2
    mid = AY-RISE
    back, front = mid-DEPTH//2, mid+DEPTH//2
    west = 0 if mask & 8 else left
    east = TILE if mask & 2 else right
    north = 0 if mask & 1 else back
    south = ROW if mask & 4 else front

    def strip(texture: Image.Image, x: int, y: int, stop: int) -> None:
        if stop > x:
            tile.paste(texture.crop((x, 0, stop, texture.height)), (x, y))

    strip(face, west, front, left)
    strip(face, right, front, east)
    if not mask & 4:
        if mask & 10:
            strip(face, left, front, right)
        else:
            tile.paste(end, (left, front))
    strip(cap, west, back, east)
    if mask & 5:
        # All nodes share the same half-row phase at either N/S cut plane.
        tile.paste(spine.crop((0, north, WIDTH, south)), (left, north))
    return tile


def bake() -> dict[int, Image.Image]:
    """Generate 15 connectivity masks in plain and ivy stone."""
    sheet = Image.open(KIT/"01_straight_walls.png")
    result = {}
    atlas = Image.new("RGBA", (TILE*8, STAMP[1]*4))
    for variant, shift in enumerate((0, 515)):
        # Interior capstones exclude the raised piers at either end.
        cap = material(sheet, (144+shift, 197, 377+shift, 241), (TILE, DEPTH))
        face = material(sheet, (144+shift, 241, 377+shift, 369), (TILE, RISE))
        spine = material(sheet, (201, 599, 332, 701), (WIDTH, ROW))
        end = material(sheet, (201, 746, 332, 910), (WIDTH, RISE))
        for mask in range(1, 16):
            stamp = socket(mask, cap, face, spine, end)
            index = variant*16+mask
            result[index] = stamp
            atlas.paste(stamp, (index % 8*TILE, index//8*STAMP[1]))
    atlas.save(UI_ART/"court-interior124.png")
    return result


def contact(size: tuple[int, int], edges: list[tuple[int, int, int, int]]
            ) -> Image.Image:
    """Cast a soft shadow from the ground footprint of joined walls."""
    mask = Image.new("L", size)
    draw = ImageDraw.Draw(mask)
    for x, y, xx, yy in edges:
        draw.rectangle((x-WIDTH//2+5, y-DEPTH//2+5,
                        xx+WIDTH//2+4, yy+DEPTH//2+7), fill=153)
    shade = Image.new("RGBA", size, (15, 17, 12))
    shade.putalpha(mask.filter(ImageFilter.GaussianBlur(5)))
    return shade


def calibration(stamps: dict[int, Image.Image]) -> None:
    """Check socket interfaces and show the actor at two ground depths."""
    OUT.mkdir(exist_ok=True, parents=True)
    old = json.loads((UI_ART/"moss.json").read_text())["124"]
    page = Image.open(UI_ART/"moss124.png")
    table = json.loads((UI_ART/"moss-actors.json").read_text())["124"]
    actors = Image.open(UI_ART/"moss-actors124.png")
    x, y, w, h, _, _ = old["floor0"]
    floor = page.crop((x, y, x+w, y+h))
    scene = Image.new("RGBA", (1536, 736))
    for yy in range(0, scene.height, h):
        for xx in range(0, scene.width, w):
            scene.paste(floor, (xx, yy))
    # Upper rows exhibit every legal bit pattern explicitly.
    labels = ("N", "E", "NE", "S", "NS", "ES", "NES", "W", "NW", "EW",
              "NEW", "SW", "NSW", "ESW", "NESW")
    for i, name in enumerate(labels, 1):
        xx = 105+(i-1) % 8*186
        yy = 104+(i-1)//8*157
        scene.alpha_composite(stamps[i], (xx-AX, yy-AY))
        ImageDraw.Draw(scene).text((xx-14, yy+46), name, fill="white")
        alpha = stamps[i].getchannel("A")
        assert bool(alpha.getpixel((0, ROW//2))) == bool(i & 8)
        assert bool(alpha.getpixel((TILE-1, ROW//2))) == bool(i & 2)
        assert bool(alpha.getpixel((AX, 0))) == bool(i & 1)
        if i & 4:
            assert alpha.getpixel((AX, ROW-1)) == 255
            assert alpha.getpixel((AX, ROW)) == 0

    # A connected U with a long run and a central spur.
    nodes = [(1, 0, 6), (1, 1, 10), (1, 2, 10), (1, 3, 14),
             (1, 4, 10), (1, 5, 10), (1, 6, 12), (2, 0, 3),
             (2, 1, 8), (2, 3, 1), (2, 6, 1)]
    edges = []
    layers = []
    for r, c, mask in nodes:
        xx, yy = 365+c*TILE, 410+r*ROW
        if mask & 2:
            edges.append((xx, yy, xx+TILE, yy))
        if mask & 4:
            edges.append((xx, yy, xx, yy+ROW))
        layers.append((yy, stamps[mask], xx-AX, yy-AY))
    scene.alpha_composite(contact(scene.size, edges))
    frames = []
    for frame in range(28):
        # Two parallel walks show the same wall on opposite depth planes.
        stride = (frame//4) % 2
        poses = []
        for start, yy, heading in ((495, 456, 2), (1000, 523, 1)):
            xx = start+(frame*6 if heading == 2 else -frame*6)
            x, y, w, h, ax, ay = table[f"player2{heading}{stride}"]
            poses.append((yy, actors.crop((x, y, x+w, y+h)), xx-ax, yy-ay))
        current = scene.copy()
        for _, bitmap, xx, yy in sorted(layers+poses, key=lambda e: e[0]):
            current.alpha_composite(bitmap, (xx, yy))
        frames.append(current.convert("RGB"))
    frames[14].save(OUT/"calibration.png")
    frames[0].save(OUT/"occlusion.webp", save_all=True,
                   append_images=frames[1:], duration=65, loop=0,
                   lossless=True)


def prepare_hd() -> None:
    """Cache the approved exterior and ground registration at native scale."""
    from experiments.visual_target.full_hd_court import Composition, PANEL
    from tools.bake_moss_boundaries import sources
    from core.config import load
    from core.maze_adapter import ExternalMaze

    config = load(ROOT/"config.json", lambda _: None)
    maze = ExternalMaze().make(config.levels[0], config.seed)
    pieces = sources()
    actors = json.loads((UI_ART/"moss-actors.json").read_text())
    scene = Composition(maze, TILE, actors[str(TILE)]["player200"][3], pieces)
    left, top, right, bottom = scene.bounds
    x = (PANEL[0]-right+left)//2-left
    y = (PANEL[1]-bottom+top)//2-top
    scene.paint(pieces, x, y).save(UI_ART/"court-hd-surround.png")
    metadata = {"fit": [TILE, ROW, x, y], "lights": scene.lights,
                "socket": [*STAMP, AX, AY]}
    (UI_ART/"court-hd.json").write_text(json.dumps(metadata))
    shadows = Image.new("RGBA", (8*TILE, 2*ROW))
    for mask in range(1, 16):
        cx, cy = TILE, ROW
        lines = []
        for bit, dx, dy in ((1, 0, -ROW), (2, TILE, 0),
                            (4, 0, ROW), (8, -TILE, 0)):
            if mask & bit:
                lines.append((min(cx, cx+dx), min(cy, cy+dy),
                              max(cx, cx+dx), max(cy, cy+dy)))
        shadow = contact((2*TILE, 2*ROW), lines)
        region = shadow.crop((AX, ROW//2, AX+TILE, ROW//2+ROW))
        shadows.paste(region, (mask % 8*TILE, mask//8*ROW))
    shadows.save(UI_ART/"court-contact124.png")


if __name__ == "__main__":
    calibration(bake())
    prepare_hd()
