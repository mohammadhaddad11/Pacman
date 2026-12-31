"""Build the full-HD Classic Level 1 temple study."""
from dataclasses import dataclass, replace
import json
import os
from pathlib import Path
from unittest.mock import patch

import pygame
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter
from PIL import ImageOps

from app.application import Application
from app.graphics import UI_ART
from app.moss_court import FOOTER_HEIGHT, HUD_HEIGHT, MossCourt
from core.config import load
from core.maze import Maze
from tools.bake_moss_boundaries import sources

ROOT = Path(__file__).resolve().parents[2]
SCREEN = (1920, 1080)
PANEL = (1920, 1080-HUD_HEIGHT-FOOTER_HEIGHT)
OUTPUT = ROOT/"artifacts/screenshots/moss-court-prototype/classic-level-1-1920x1080.png"
RESAMPLE = Image.Resampling.LANCZOS


@dataclass
class Module:
    """Register a cutout relative to the northwest maze node."""

    name: str
    image: Image.Image
    x: int
    y: int

    @property
    def bounds(self) -> tuple[int, int, int, int]:
        """Return the architectural silhouette bounds."""
        return (self.x, self.y, self.x+self.image.width,
                self.y+self.image.height)


class Composition:
    """Lay out a temple in projected maze coordinates before fitting it."""

    def __init__(self, maze: Maze, size: int, player_height: int,
                 pieces: dict[str, Image.Image]) -> None:
        """Attach facades to logical edges and stack the side structures."""
        self.size = size
        self.row = round(size*86/144)
        self.width = w = maze.width*size
        self.height = h = maze.height*self.row
        self.parts: list[Module] = []
        self.lights: list[tuple[int, int]] = []

        def insert(name: str, x: float, foot: float, *, width: float = 0,
                   height: float = 0, flip: bool = False) -> Module:
            source = pieces[name]
            width = width or height*source.width/source.height
            height = height or width*source.height/source.width
            bitmap = source.resize((round(width), round(height)), RESAMPLE)
            if flip:
                bitmap = ImageOps.mirror(bitmap)
            module = Module(name, bitmap, round(x-width/2), round(foot-height))
            self.parts.append(module)
            if name == "torch":
                self.lights.append((round(x), round(foot-height*.76)))
            return module

        # Interlock wide facade bays. Trim the hidden ends beneath the towers.
        bay = w/5
        for i in range(5):
            insert("ivywall" if i % 2 == 0 else "north",
                   (i+.5)*bay, .025*size, width=bay+.09*size,
                   height=1.76*size)
        for side in (-1, 1):
            cx = w/2
            insert("fallA", cx+side*w*.413, .02*size, height=1.64*size)
            insert("banner", cx+side*w*.244, -.16*size, height=1.52*size)
            insert("torch", cx+side*w*.128, -.18*size, height=.98*size)
        insert("gate", w/2, .03*size, height=2.02*size)

        # A deep window bay on each side of a dry, recessed stair.
        stair_width = 1.63*size
        wing = (w-stair_width)/2
        for right in (False, True):
            start = w-wing if right else 0
            # Embed each window between two returns of the same foundation.
            span = wing*.49
            outer = wing*.22
            sequence: tuple[tuple[float, str], ...] = (
                (outer, "ivywall"), (span, "windowA"),
                (wing-outer-span, "north"))
            if right:
                sequence = tuple(reversed(sequence))
            cursor = start
            for length, name in sequence:
                if right and name == "windowA":
                    name = "windowB"
                insert(name, cursor+length/2, h+1.23*size,
                       width=length+.04*size, height=1.26*size)
                cursor += length
        insert("stairs", w/2, h+1.25*size, width=stair_width+.05*size,
               height=1.14*size)
        insert("coping", w/2, h+.17*size, width=stair_width+.04*size,
               height=.20*size)
        for sign in (-1, 1):
            insert("torch", w/2+sign*(stair_width/2+.23*size),
                   h+.83*size, height=.80*size)

        for west in (True, False):
            edge = 0 if west else w
            sign = -1 if west else 1
            statue = "mourner" if west else "orb"
            statue_h = 2.66*player_height
            statue_w = statue_h*pieces[statue].width/pieces[statue].height
            axis = edge+sign*statue_w/2
            # Connect the high niche and lower cascade with a rock abutment.
            insert("side", axis, h+1.12*size, width=statue_w,
                   height=h+2.85*size, flip=west)
            insert("NW" if west else "NE", axis, -.61*size,
                   width=statue_w, height=1.37*size)
            insert(statue, axis, h*.425, height=statue_h)
            insert("transition", axis, h*.50, width=statue_w,
                   height=.45*size, flip=west)
            bank = "fallA" if west else "fallB"
            insert(bank, axis, h+1.18*size, width=statue_w*.99,
                   height=h*.58+1.24*size)
            basin = insert("basin", axis, h+1.22*size, width=statue_w,
                           height=1.06*size)
            # Overlap the two supplied water surfaces at the plunge point.
            # Reveal the spray above the rim, keeping a single front lip.
            ramp = Image.linear_gradient("L").resize(basin.image.size)
            ramp = ramp.point(lambda v: min(255, max(0, (v-84)*4)))
            basin.image.putalpha(ImageChops.multiply(
                basin.image.getchannel("A"), ramp))
            insert("rail", edge+sign*.12*size, h+.08*size,
                   width=.24*size, height=1.07*size)

        boxes = [m.bounds for m in self.parts]
        self.bounds = (min(b[0] for b in boxes), min(b[1] for b in boxes),
                       max(b[2] for b in boxes), max(b[3] for b in boxes))

    def paint(self, pieces: dict[str, Image.Image], x: int, y: int
              ) -> Image.Image:
        """Build the shaded masonry backing and the fully registered facade."""
        surface = Image.new("RGBA", PANEL, (25, 26, 21, 255))
        # Recessed field stone fills the thin space beyond the carved facades.
        source = pieces["north"]
        block = source.crop((source.width//4, source.height//3,
                             source.width*4//5, source.height*4//5))
        block = ImageEnhance.Brightness(block).enhance(.43)
        block = block.resize((self.size*2, self.size), RESAMPLE)
        for row in range(PANEL[1]//block.height+1):
            for col in range(-1, PANEL[0]//block.width+1):
                surface.alpha_composite(block, (col*block.width
                                        + (row % 2)*block.width//2,
                                        row*block.height))
        for part in self.parts:
            at = (x+part.x, y+part.y)
            shade = Image.new("RGBA", part.image.size, (10, 9, 6))
            shade.putalpha(part.image.getchannel("A").point(lambda a: a//2))
            surface.alpha_composite(shade.filter(ImageFilter.GaussianBlur(4)),
                                    (at[0]+3, at[1]+5))
            surface.alpha_composite(part.image, at)
        for lx, ly in self.lights:
            radius = round(self.size*.74)
            gradient = Image.radial_gradient("L").resize((2*radius, 2*radius))
            glow = Image.new("RGBA", gradient.size, (255, 170, 54))
            glow.putalpha(gradient.point(lambda v: round(70*(1-v/255)**2)))
            surface.alpha_composite(glow, (x+lx-radius, y+ly-radius))
        ImageDraw.Draw(surface).rectangle(
            (x, y, x+self.width-1, y+self.height-1), fill=(0, 0, 0, 0))
        return surface


class StudyCourt(MossCourt):
    """Use the game's live tile, actor, lighting and HUD rendering paths."""

    def prepare_exterior(self, maze: Maze) -> None:
        """Insert the projected temple behind the existing game sprites."""
        bitmap = self.study.paint(self.pieces, self.x, self.y)
        surface = pygame.image.frombytes(bitmap.tobytes(), PANEL, "RGBA")
        self.ground.blit(surface, (0, 0))
        self.lamps.extend((self.x+x, self.y+y) for x, y in self.study.lights)

    def prepare(self, maze: Maze, bounds: tuple[int, int]) -> None:
        """Choose the largest native scale that contains all the artwork."""
        assert bounds == PANEL and (maze.width, maze.height) == (11, 7)
        self.pieces = sources()
        actors = json.loads((UI_ART/"moss-actors.json").read_text())
        for size in sorted(map(int, actors), reverse=True):
            player_height = actors[str(size)]["player200"][3]
            study = Composition(maze, size, player_height, self.pieces)
            left, top, right, bottom = study.bounds
            width, height = right-left, bottom-top
            if width <= bounds[0] and height <= bounds[1]:
                self.study = study
                x = (bounds[0]-width)//2-left
                y = (bounds[1]-height)//2-top
                fit = size, study.row, x, y
                with patch("app.moss_court.board_fit", return_value=fit):
                    super().prepare(maze, bounds)
                print("Scene", width, height, "tile", size,
                      "player", player_height, "statues",
                      [m.image.height for m in study.parts
                       if m.name in ("orb", "mourner")])
                return
        raise ValueError("No native scale fits the complete temple.")


def main() -> None:
    """Capture the seed-42 opening frame from the normal Classic engine."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    app = Application(load(ROOT/"config.json", print), print)
    court = StudyCourt()
    court.apply_visuals(replace(court.settings, enabled=False))
    app.moss_court = court
    app.start(False)
    assert app.engine is not None
    before = app.engine.snapshot()
    canvas = pygame.Surface(SCREEN)
    app.draw_game(canvas)
    assert app.engine.snapshot() == before
    OUTPUT.parent.mkdir(exist_ok=True, parents=True)
    pygame.image.save(canvas, OUTPUT)
    pygame.display.quit()


if __name__ == "__main__":
    main()
