"""Prepare supplied stone and render the separate 7×7 review build."""
from collections import defaultdict
import json
from pathlib import Path
from tempfile import gettempdir

import pygame
from PIL import Image, ImageDraw, ImageFilter

from court import Court, Pose, move
from layout import CH, CW, H, HERE, SIZE, V, project

OUT = HERE.parents[1]/"artifacts/screenshots/white-sheet-wall-review"
SPRITES = OUT/"modules"
SHEETS = (
    "1bf91995-5c0e-483e-a8ab-26c9974f81b7",
    "c88d7c42-5609-4ec0-a14e-220b6cc8029c",
    "67a9817d-d753-46a5-9dd4-f0da89551c05",
    "7a5b86cf-f5fe-4eff-8fdb-768777b81f58",
)
# The two south-facing modules retain only the short corner assembly.
# Long assemblies with additional engravings are unsuitable for straight runs.
OUTLINES = {
    "EW": (1, [(46, 173), (52, 107), (63, 95), (615, 95), (626, 105),
               (628, 176), (620, 247), (609, 260), (61, 262), (52, 249)]),
    "EW-alternate": (3, [(150, 124), (151, 27), (530, 27), (533, 126),
                         (528, 194), (151, 194)]),
    "NS": (0, [(732, 608), (735, 204), (743, 140), (847, 140),
               (853, 206), (859, 567), (856, 607)]),
    "NS-exposed-face": (0, [
        (738, 694), (854, 694), (854, 735), (846, 749),
        (830, 754), (753, 752), (744, 745),
    ]),
    "NE": (1, [(49, 676), (57, 576), (60, 528), (70, 514), (156, 514),
               (166, 526), (169, 590), (363, 592), (364, 751),
               (67, 753), (55, 742)]),
    "NW": (0, [(939, 674), (940, 610), (951, 596), (1071, 595),
               (1074, 526), (1085, 513), (1173, 512), (1184, 525),
               (1188, 697), (1182, 759), (1171, 771), (953, 770)]),
    "SE": (2, [(65, 387), (67, 310), (77, 292), (334, 296), (344, 308),
               (343, 428), (334, 449), (179, 454), (174, 476),
               (62, 476)]),
    "SW": (2, [(428, 379), (431, 308), (442, 295), (620, 294),
               (628, 303), (631, 487), (622, 513), (540, 514),
               (530, 500), (527, 448), (439, 448), (429, 437)]),
}
ART_SCALE = .4
RESAMPLE = Image.Resampling.LANCZOS
Box = tuple[int, int, int, int]
Point = tuple[float, float]


def extract(paths: list[Path]) -> None:
    """Remove the matte and shadow with tightly seeded stone silhouettes."""
    import cv2
    import numpy as np

    SPRITES.mkdir(exist_ok=True, parents=True)
    images = [Image.open(path).convert("RGB") for path in paths]
    offsets = {}
    cv2.setRNGSeed(42)
    for name, (index, outline) in OUTLINES.items():
        source = images[index]
        mask = Image.new("L", source.size)
        ImageDraw.Draw(mask).polygon(outline, fill=255)
        box = mask.filter(ImageFilter.MaxFilter(19)).getbbox()
        assert box is not None
        rgb = source.crop(box)
        rough = np.asarray(mask.crop(box))
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
        labels = np.full(rough.shape, cv2.GC_BGD, dtype=np.uint8)
        labels[cv2.dilate(rough, kernel) > 0] = cv2.GC_PR_BGD
        labels[rough > 0] = cv2.GC_PR_FGD
        labels[cv2.erode(rough, kernel) > 0] = cv2.GC_FGD
        cv2.grabCut(np.asarray(rgb), labels, None, None, None, 4,
                    cv2.GC_INIT_WITH_MASK)
        alpha = Image.fromarray(((labels % 2)*255).astype("uint8"))
        alpha = alpha.filter(ImageFilter.MedianFilter(3))
        alpha = alpha.filter(ImageFilter.GaussianBlur(.4))
        rgb.putalpha(alpha)
        bounds = alpha.getbbox()
        assert bounds is not None
        rgb.crop(bounds).save(SPRITES/f"{name}.png")
        offsets[name] = [box[0]+bounds[0], box[1]+bounds[1]]
    (SPRITES/"registration.json").write_text(json.dumps(offsets), "utf-8")


class Stone:
    """Fit selected runs and elbow stones to the existing preview sockets."""

    def __init__(self) -> None:
        """Load transparent source modules and their measured sheet origins."""
        self.art = {f.stem: Image.open(f) for f in SPRITES.glob("*.png")}
        self.offsets = json.loads(
            (SPRITES/"registration.json").read_text("utf-8"))
        self.courses = (
            self.cut("EW", (159, 94, 607, 264)),
            self.cut("EW-alternate", (157, 25, 524, 195)),
        )
        self.shaft = self.cut("NS", (741, 215, 851, 572))
        # The cap above this face is engraved in the source. Only cut the
        # undecorated pixels beneath it; the terminal cap is from the run.
        self.face = self.cut("NS-exposed-face", (740, 690, 850, 755))

    def cut(self, key: str, box: Box) -> Image.Image:
        """Crop, then apply one uniform scale to the original art."""
        x, y = self.offsets[key]
        l, t, r, b = box
        im = self.art[key].crop((l-x, t-y, r-x, b-y))
        size = round(im.width*ART_SCALE), round(im.height*ART_SCALE)
        return im.resize(size, RESAMPLE)

    def east(self, width: int, phase: int, alternate: bool) -> Image.Image:
        """Trim a continuous two-course horizontal strip at its sockets."""
        course = self.courses[int(alternate)]
        out = Image.new("RGBA", (width, 68))
        for x in range(-phase % course.width-course.width, width,
                       course.width):
            out.alpha_composite(course, (x, 0))
        return out

    def south(self, length: int, expose: bool, phase: int) -> Image.Image:
        """Tile cap surfaces and add a face only at an actual exposed tip."""
        out = Image.new("RGBA", (44, length+(28 if expose else 0)))
        for y in range(-phase % self.shaft.height-self.shaft.height, length,
                       self.shaft.height):
            height = min(self.shaft.height, length-y)
            out.alpha_composite(self.shaft.crop((0, 0, 44, height)), (0, y))
        if expose:
            out.alpha_composite(self.face, (0, length))
        return out

    def corner(self, name: str) -> Image.Image:
        """Use the authored center stone inside the existing elbow socket."""
        cuts = {
            "NE": (55, 587, 165, 698), "NW": (1074, 594, 1184, 705),
            "SE": (67, 291, 177, 402), "SW": (522, 293, 632, 404),
        }
        out = Image.new("RGBA", (110, 108))
        east, north = "E" in name, "N" in name
        cap_x, cap_y = (8 if east else 58), (27 if north else 8)
        arm_x = cap_x+40 if east else 8
        out.alpha_composite(self.east(54, 44, False), (arm_x, cap_y))
        if north:
            out.alpha_composite(self.south(30, False, 17), (cap_x, 2))
            out.alpha_composite(self.face, (cap_x, 68))
        else:
            out.alpha_composite(self.south(54, False, 13), (cap_x, 24))
        out.alpha_composite(self.cut(name, cuts[name]), (cap_x, cap_y))
        return out


def calibrate(stone: Stone) -> None:
    """Present the extracted orientations and their connection sockets."""
    court = Court()
    frame = pygame.Surface(SIZE).convert()
    frame.fill((34, 36, 33))
    font = pygame.font.Font(None, 23)
    for i, name in enumerate(("NE", "NW", "SE", "SW")):
        x = 151+i*255
        east, north = "E" in name, "N" in name
        arm_x = x+102 if east else x+8-106
        y = 265
        axial_x = x+(8 if east else 58)
        north_y = y+2-86 if north else y+78
        frame.blit(surface(stone.south(86, not north, 0)), (axial_x, north_y))
        frame.blit(surface(stone.east(106, 2, True)),
                   (arm_x, y+(27 if north else 8)))
        frame.blit(surface(stone.corner(name)), (x, y))
        frame.blit(font.render(name, True, (247, 235, 206)), (x+14, 462))
    frame.blit(surface(stone.east(436, 4, False)), (96, 538))
    frame.blit(surface(stone.south(160, True, 11)), (743, 515))
    frame.blit(font.render("E–W straight", True, (247, 235, 206)),
               (96, 626))
    frame.blit(font.render("N–S straight / end face", True, (247, 235, 206)),
               (712, 720))
    court.screen.blit(frame, (0, 0))
    pygame.display.flip()
    pygame.image.save(court.screen, OUT/"connection-test.png")


def surface(image: Image.Image) -> pygame.Surface:
    """Load prepared pixels into a display-compatible surface."""
    return pygame.image.frombytes(image.tobytes(), image.size,
                                  "RGBA").convert_alpha()


def install_preview(court: Court, stone: Stone) -> None:
    """Replace only the wall stamps in the existing 7×7 test renderer."""
    nodes: dict[Point, set[str]] = defaultdict(set)
    for x, y in H:
        nodes[x, y].add("E")
        nodes[x+1, y].add("W")
    for x, y in V:
        nodes[x, y].add("S")
        nodes[x, round(y+1, 4)].add("N")

    for key in ("NE", "NW", "SE", "SW"):
        court.art[key] = surface(stone.corner(key))
    for i, (depth, key, x, foot) in enumerate(court.layers):
        if key.startswith("east_"):
            _, first, last = key.split("_")
            width = int(last)-int(first)
            alternate = round(depth*2) % 3 == 1
            course = stone.courses[int(alternate)]
            new = stone.east(width, (x-width//2) % course.width, alternate)
        elif key.startswith("south_"):
            _, first, last = key.split("_")
            length = int(last)-int(first)
            col = round((x-project(0, 0)[0])/CW)
            end = round((foot-project(0, 0)[1])/CH, 1)
            expose = nodes.get((col, end), set()) == {"N"}
            new = Image.new("RGBA", (44, length+42))
            phase = (foot-length) % stone.shaft.height
            top = stone.south(length, expose, phase)
            new.alpha_composite(top)
        else:
            continue
        name = f"review-{key}-{x}-{foot}"
        court.art[name] = surface(new)
        court.layers[i] = [depth, name, x, foot]


def main() -> None:
    """Capture the calibration first, then the unchanged maze and movement."""
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--extract", action="store_true")
    parser.add_argument("--play", action="store_true")
    args = parser.parse_args()
    if args.extract:
        extract([Path(gettempdir())/f"codex-clipboard-{name}.png"
                 for name in SHEETS])
    pygame.init()
    try:
        stone = Stone()
        calibrate(stone)
        court = Court()
        pose = Pose()
        court.render(pose)
        pygame.image.save(court.screen, OUT/"7x7-before.png")
        install_preview(court, stone)
        court.render(pose)
        pygame.image.save(court.screen, OUT/"7x7-preview.png")
        for _ in range(10):
            pose = move(pose, 1, 0, 1/60)
        court.render(pose)
        pygame.image.save(court.screen, OUT/"7x7-in-motion.png")
        if args.play:
            clock = pygame.time.Clock()
            while True:
                dt = clock.tick(60)/1000
                for event in pygame.event.get():
                    if event.type == pygame.QUIT or (
                            event.type == pygame.KEYDOWN
                            and event.key == pygame.K_ESCAPE):
                        return
                keys = pygame.key.get_pressed()
                dx = int(keys[pygame.K_RIGHT])-int(keys[pygame.K_LEFT])
                dy = int(keys[pygame.K_DOWN])-int(keys[pygame.K_UP])
                pose = move(pose, dx, dy, dt)
                court.render(pose)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
