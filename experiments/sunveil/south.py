"""Review one continuous southern facade without the assembled entrance."""
from dataclasses import replace
from pathlib import Path

import pygame

from app.graphics import image
from app.moss_lighting import centered
from core.maze import Maze
from app.sunveil.court import SunveilCourt
from app.sunveil.light import LitCourt


class SouthCourt(LitCourt):
    """Keep Sunveil lighting on a single registered backdrop."""

    def paint_backdrop(self, integrated: bool) -> None:
        """Load one plate at the native HD projection."""
        if not self.hd:
            super().paint_backdrop(integrated)
            return
        self.torch_points = [(475, -115), (889, -115), (552, 546), (812, 546)]
        self.ground.blit(image(Path(__file__).with_name('south-court.png')), (0, 0))

    def prepare_lighting(self, maze: Maze) -> None:
        """Retain the approved floor lighting without any entrance stamps."""
        if not self.hd:
            super().prepare_lighting(maze)
            return
        edges = tuple(e for e in maze.edges if set(e) != {(7, 5), (7, 6)})
        SunveilCourt.prepare_lighting(self, replace(maze, edges=edges))

    def torches(self, dest: pygame.Surface) -> None:
        """Retain the exact court illumination and follow the new braziers."""
        super().torches(dest.subsurface((0, 0, 1920, 794)))
        south = dest.subsurface((287, 794, 1364, 184))
        for x in (519, 845):
            n = (1 if 'torch' in self.disabled
                 else self.flicker(self.clock, x+287))
            centered(south, self.warm[n], (x, 86), pygame.BLEND_RGB_ADD)
            centered(south, self.flame[n], (x, 55+n*2), pygame.BLEND_RGB_ADD)
