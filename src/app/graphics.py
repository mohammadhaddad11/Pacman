"""Desktop raster primitives and shared bitmap typography."""
import json
from pathlib import Path

import pygame

from assets import ROOT

RGB = tuple[int, int, int]
Box = tuple[int, int, int, int]
WIDTH, HEIGHT = 1100, 740
UI_ART = ROOT / "game"
INK = ("ivory", "muted", "gold", "mint", "red", "navy")


def image(path: Path, alpha: bool = True) -> pygame.Surface:
    """Load a prepared bitmap in the display's pixel format."""
    raster = pygame.image.load(str(path))
    return raster.convert_alpha() if alpha else raster.convert()


def rule(surface: pygame.Surface, box: Box, color: RGB) -> None:
    """Draw a flat rectangle of pixels."""
    surface.fill(color, box)


def frame(surface: pygame.Surface, box: Box, color: RGB) -> None:
    """Outline an interface panel or a grid effect."""
    x, y, w, h = box
    for edge in ((x, y, w, 1), (x, y+h-1, w, 1),
                 (x, y, 1, h), (x+w-1, y, 1, h)):
        rule(surface, edge, color)


class Text:
    """Draw cached bitmap glyphs with their baked advances."""

    def __init__(self) -> None:
        """Load the shared offline typography atlas."""
        table = json.loads((UI_ART / "type.json").read_text(encoding="utf-8"))
        self.advances: dict[int, list[int]] = {
            int(size): values for size, values in table.items()
        }
        self.pages = {size: image(UI_ART / f"type{size}.png")
                      for size in self.advances}

    def width(self, value: str, size: int, tracking: int = 0) -> int:
        """Measure a line using the same advance as rendering."""
        metrics = self.advances[size]
        return sum(metrics[glyph(char)] + tracking for char in value)

    def put(self, surface: pygame.Surface, value: str, x: int, y: int,
            size: int = 17, ink: str = "ivory", tracking: int = 0) -> None:
        """Copy one line of glyphs to the target image."""
        cell = size + 6
        top = INK.index(ink) * cell
        for char in value:
            i = glyph(char)
            if char != " ":
                surface.blit(self.pages[size], (x-2, y-2),
                             (i*cell, top, cell, cell))
            x += self.advances[size][i] + tracking


def glyph(char: str) -> int:
    """Map ASCII to a sprite slot, substituting a question mark."""
    return ord(char) - 32 if 32 <= ord(char) <= 126 else 31
