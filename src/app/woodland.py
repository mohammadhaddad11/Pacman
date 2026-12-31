"""Ground-only modular decorations around the Moss Court footprint."""
import json
from random import Random
from typing import Callable

import pygame

from app.graphics import UI_ART, image
from app.visual_settings import POSITIONS, VisualSettings


class Woodland:
    """Blit optional landscaping outside the playfield only."""

    def __init__(self) -> None:
        """Load the offline woodland atlas when first needed."""
        self.sheet = image(UI_ART/"woodland.png")
        self.parts: dict[str, tuple[int, int, int, int]] = json.loads(
            (UI_ART/"woodland.json").read_text(encoding="utf-8")
        )

    def paint(self, target: pygame.Surface, field: pygame.Rect,
              settings: VisualSettings, unit: int) -> None:
        """Paint the margin bands without covering the maze floor."""
        w, h = target.get_size()
        bands = (pygame.Rect(0, 0, w, field.top),
                 pygame.Rect(0, field.bottom, w, h-field.bottom),
                 pygame.Rect(0, field.top, field.left, field.height),
                 pygame.Rect(field.right, field.top, w-field.right,
                             field.height))
        opacity = round(4*settings.opacity)
        if not opacity:
            return

        def copy(key: str, x: int, y: int) -> None:
            ax, ay, sw, sh = self.parts[key]
            target_box = pygame.Rect(x, y, sw, sh)
            for band in bands:
                clipped = target_box.clip(band)
                if clipped.width and clipped.height:
                    src = (ax+clipped.x-x, ay+clipped.y-y,
                           clipped.width, clipped.height)
                    target.blit(self.sheet, clipped.topleft, src)

        earth = f"earth/{round(settings.brightness*10)}"
        for y in range(0, h, 80):
            for x in range(-56 if y % 160 else 0, w, 112):
                copy(earth, x, y)

        def stamp(kind: str, x: int, foot: int, size: float) -> None:
            levels = (24, 32, 40, 52, 64, 80, 100, 124, 148)
            scale = min(levels, key=lambda item: abs(item-size))
            key = f"{kind}/{scale}/{opacity}"
            _, _, width, height = self.parts[key]
            foot = max(height, min(h, foot))
            x = max(width//2, min(w-(width+1)//2, x))
            copy(key, x-width//2, foot-height)

        rng = Random(244)
        plants = ("fern", "leaf", "flowers", "bracken", "vine")
        for i in range(round(settings.density*60)):
            edge = i % 4
            offset = rng.uniform(7, 32)
            if edge < 2:
                x = rng.randrange(w)
                foot = round(field.top-offset if edge == 0 else
                             field.bottom+offset+16)
            else:
                foot = rng.randrange(field.top, field.bottom+1)
                x = round(field.left-offset if edge == 2 else
                          field.right+offset)
            stamp(rng.choice(plants), x, foot, rng.uniform(.33, .72)*unit)

        positions = settings.positions if settings.positions is not None else (
            POSITIONS
        )
        for name, factor in (("rock", settings.rock),
                             ("pillar", settings.pillar),
                             ("arch", settings.arch),
                             ("waterfall", settings.waterfall)):
            for col, row, dx, dy in positions[name]:
                x = field.left+round(col*field.width)+dx
                foot = field.top+round(row*field.height)+dy
                foot = max(14, min(h-2, foot))
                if name == "waterfall":
                    self.water_source(stamp, x, foot, unit*factor)
                else:
                    stamp(name, x, foot, unit*factor)

    @staticmethod
    def water_source(stamp: Callable[[str, int, int, float], None],
                     x: int, foot: int, size: float) -> None:
        """Place a rocky spillway and a small receiving pool."""
        stamp("pool", x, foot+5, size*.64)
        stamp("rock", x, foot-round(size*.58), size*.43)
        stamp("waterfall", x, foot, size*.65)
