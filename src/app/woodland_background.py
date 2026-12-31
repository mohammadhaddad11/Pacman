"""Place the supplied scenery behind the board using cached pixel buffers."""
from functools import lru_cache
from math import ceil
from operator import add
from pathlib import Path

import pygame

from app.graphics import UI_ART

SOURCE = UI_ART / "woodland-background.png"
BLEND = 16
Axes = tuple[int, int, int]


def placement(source: tuple[int, int], viewport: tuple[int, int],
              contain: bool, anchor: tuple[float, float]
              ) -> tuple[tuple[int, int], tuple[int, int]]:
    """Project a single uniform scale and align the backdrop in the panel."""
    w, h = viewport
    sw, sh = source
    scale = (min if contain else max)(w/sw, h/sh)
    snap = round if contain else ceil
    size = max(1, snap(sw*scale)), max(1, snap(sh*scale))
    origin = round((w-size[0])*anchor[0]), round((h-size[1])*anchor[1])
    return size, origin


def samples(before: int, after: int) -> list[Axes]:
    """Map destination pixel centers to adjacent source samples."""
    result = []
    for i in range(after):
        at = min(before-1., max(0., (i+.5)*before/after-.5))
        first = int(at)
        result.append((first, min(first+1, before-1),
                       round((at-first)*BLEND)))
    return result


def resample(rgb: bytes, source: tuple[int, int],
             target: tuple[int, int]) -> bytes:
    """Resample RGB data in software, outside the per-frame draw path."""
    sw, sh = source
    w, h = target
    if source == target:
        return rgb
    columns = [(first*3, other*3, mix)
               for first, other, mix in samples(sw, w)]

    @lru_cache(maxsize=3)
    def scanline(row: int) -> bytes:
        start = row*sw*3
        data = rgb[start:start+sw*3]
        if w == sw:
            return data
        return bytes(
            (data[a+c]*(BLEND-f) + data[b+c]*f + BLEND//2)//BLEND
            for a, b, f in columns for c in range(3)
        )

    low = [bytes(v*(BLEND-f)//BLEND for v in range(256))
           for f in range(BLEND+1)]
    high = [bytes((v*f+BLEND-1)//BLEND for v in range(256))
            for f in range(BLEND+1)]
    rows = []
    for first, other, mix in samples(sh, h):
        if first == other or mix == 0:
            rows.append(scanline(first))
        elif mix == BLEND:
            rows.append(scanline(other))
        else:
            rows.append(bytes(map(add, scanline(first).translate(low[mix]),
                                  scanline(other).translate(high[mix]))))
    return b"".join(rows)


class WoodlandBackground:
    """Cache a fitted raster while gameplay continues on the same board."""

    def __init__(self, path: Path = SOURCE) -> None:
        """Read the unchanged woodland image into a portable RGB buffer."""
        source = pygame.image.load(str(path))
        self.size = source.get_size()
        self.rgb = pygame.image.tobytes(source, "RGB")
        self.fitted: tuple[int, int] = (0, 0)
        self.surface: pygame.Surface | None = None

    def paint(self, target: pygame.Surface, contain: bool,
              anchor: tuple[float, float]) -> None:
        """Copy the backdrop behind the live scene at its chosen alignment."""
        dims, origin = placement(self.size, target.get_size(), contain, anchor)
        if self.surface is None or dims != self.fitted:
            data = resample(self.rgb, self.size, dims)
            self.surface = pygame.image.frombytes(data, dims, "RGB").convert()
            self.fitted = dims
        target.blit(self.surface, origin)
