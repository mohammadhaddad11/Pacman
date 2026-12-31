"""Render an isolated wall network with native-proportion stone courses."""
import json
from pathlib import Path

import pygame
from PIL import Image, ImageDraw, ImageFilter

from app.wall_runs import E, N, S, W, SCALE, STEP_X, STEP_Y, Edge, WallRuns

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT/"experiments/visual_target/aged_walls"
OUT = ROOT/"artifacts/screenshots/wall-run-study/aged-room.png"
SIZE = (1600, 960)


class Room(WallRuns[Image.Image]):
    """Prepare source artwork for the test room and game atlas."""

    def __init__(self, edges: set[Edge]) -> None:
        """Read the six source modules and initialize the vertical courses."""
        super().__init__(edges, (166, 150))
        self.art = {file.stem: Image.open(file) for file in KIT.glob("*.png")}
        self.sheet = Image.open(ROOT/"experiments/source_assets/lvl1/wall test2.png")
        self.offsets = json.loads((KIT/"registration.json").read_text())
        self.course = self.vertical_course()
        self.alt_course = self.course.transpose(
            Image.Transpose.FLIP_LEFT_RIGHT)

    def crop(self, name: str, box: tuple[int, int, int, int],
             scale: float = SCALE) -> Image.Image:
        """Resize native source pixels uniformly on both axes."""
        if name in ("cyan", "cross"):
            detail = self.sheet.crop(box).convert("RGBA")
            mask = Image.new("L", detail.size)
            ImageDraw.Draw(mask).rounded_rectangle(
                (9, 8, detail.width-10, detail.height-9), radius=9,
                fill=198 if name == "cyan" else 255)
            detail.putalpha(mask.filter(ImageFilter.GaussianBlur(4)))
            return detail.resize((round(detail.width*scale),
                                  round(detail.height*scale)),
                                 Image.Resampling.LANCZOS)
        x, y = self.offsets[name]
        l, t, r, b = box
        part = self.art[name].crop((l-x, t-y, r-x, b-y))
        if name == "end-cap":
            # Register the original silhouette height by tucking excess
            # front-face material behind the cap, retaining its chipped foot.
            foot = self.art[name].crop((l-x, b-y-17, r-x, b-y+24))
            part.paste(foot, (0, part.height-foot.height))
        return part.resize((round((r-l)*scale), round((b-t)*scale)),
                           Image.Resampling.LANCZOS)

    def vertical_course(self) -> Image.Image:
        """Use the parallel central cap course with its irregular edges."""
        return self.crop("north-south", (711, 63, 825, 253))

    def render(self) -> Image.Image:
        """Sort the connected architecture over the existing test floor."""
        self.layout()
        table = json.loads((ROOT/"assets/game/moss.json").read_text())["124"]
        page = Image.open(ROOT/"assets/game/moss124.png")
        scene = Image.new("RGBA", SIZE)
        for j, y in enumerate(range(0, SIZE[1], STEP_Y)):
            for i, x in enumerate(range(0, SIZE[0], STEP_X)):
                sx, sy, w, h, _, _ = table[f"floor{(i*3+j*j+i*j) % 4}"]
                scene.paste(page.crop((sx, sy, sx+w, sy+h)), (x, y))
        mask_image = Image.new("L", SIZE)
        draw = ImageDraw.Draw(mask_image)
        for (c, r), (cc, rr) in self.edges:
            x, y = self.point(c, r)
            xx, yy = self.point(cc, rr)
            draw.rounded_rectangle((x-24, y-10, xx+34, yy+24),
                                   radius=12, fill=155)
        shade = Image.new("RGBA", SIZE, (14, 13, 9))
        shade.putalpha(mask_image.filter(ImageFilter.GaussianBlur(7)))
        scene.alpha_composite(shade)
        for stamp in sorted(self.stamps, key=lambda s: s.depth):
            scene.alpha_composite(stamp.image, stamp.position)
        return scene


def bake_atlas() -> None:
    """Collect prepared crops for every possible run and junction."""
    from app.wall_runs import part_key

    class Catalog(Room):
        """Record source rectangles while exercising every layout branch."""

        def crop(self, name: str, box: tuple[int, int, int, int],
                 scale: float = SCALE) -> Image.Image:
            """Store each unique crop under its source registration key."""
            result = super().crop(name, box, scale)
            pieces[part_key(name, box, scale)] = result
            return result

    pieces: dict[str, Image.Image] = {}
    room = Catalog({((0, 0), (0, 1))})
    for mask in range(1, 16):
        for side in (E, W):
            if mask & side:
                room.arm(200, 200, side, mask)
        if mask & (N | S) and mask & (E | W):
            room.joint(1, 1, mask)
    room.crop("cyan", (680, 813, 849, 931), .17)
    room.crop("cross", (1197, 814, 1326, 932), .19)
    room.vertical(0, 0, 1)
    room.nodes[0, 0] = room.nodes[2, 0] = E | W
    room.nodes[0, 1] = room.nodes[2, 1] = E | W
    room.horizontal(0, 2, 0)
    room.horizontal(0, 2, 1)
    pieces.update(course=room.course, alternate=room.alt_course)
    page = Image.new("RGBA", (512, 128*len(pieces)))
    atlas = {}
    x = y = tall = 0
    for key, part in pieces.items():
        if x+part.width > page.width:
            x, y, tall = 0, y+tall, 0
        page.paste(part, (x, y))
        atlas[key] = [x, y, part.width, part.height]
        x += part.width
        tall = max(tall, part.height)
    art = ROOT/"assets/game"
    page.crop((0, 0, page.width, y+tall)).save(art/"wall-runs124.png")
    (art/"wall-runs124.json").write_text(json.dumps(atlas, indent=2))


def main() -> None:
    """Render the isolated room and capture the actual Pygame display."""
    edges: set[Edge] = set()
    paths = [
        [(0, 3), (0, 0), (4, 0), (4, 3), (3, 3)],
        [(2, 0), (2, 2)],
        [(6, 0), (6, 3), (10, 3), (10, 0), (8, 0)],
        [(6, 2), (8, 2)],
        [(0, 6), (4, 6)], [(2, 5), (2, 8)],
        [(6, 5), (6, 8), (9, 8)], [(6, 6), (10, 6)],
        [(8, 5), (8, 8)], [(10, 5), (10, 7)],
    ]
    for path in paths:
        for (x, y), (xx, yy) in zip(path, path[1:]):
            if x == xx:
                edges.update(((x, r), (x, r+1))
                             for r in range(min(y, yy), max(y, yy)))
            else:
                assert y == yy
                edges.update(((c, y), (c+1, y))
                             for c in range(min(x, xx), max(x, xx)))
    room = Room(edges)
    assert set(room.nodes.values()) == set(range(1, 16))
    frame = room.render()
    pygame.display.init()
    screen = pygame.display.set_mode(SIZE)
    pygame.display.set_caption("Moss Court | Isolated wall test")
    screen.blit(pygame.image.frombytes(frame.tobytes(), SIZE, "RGBA"), (0, 0))
    pygame.display.flip()
    OUT.parent.mkdir(exist_ok=True, parents=True)
    pygame.image.save(screen, OUT)
    pygame.display.quit()


if __name__ == "__main__":
    bake_atlas()
    main()
