"""Extend the display scenery while retaining the live Sunveil wall graph."""
from dataclasses import replace
from random import Random

import pygame

from app.graphics import image
from app.moss_lighting import ambient_shade, centered, ellipse
from core.maze import Maze
from app.sunveil.court import ROOT, Point, SunveilCourt, palette


def distribute(nodes: dict[Point, int]) -> dict[Point, int]:
    """Separate repeated painted faces and alternate adjacent garden pairs."""
    stones = palette(nodes)
    rng = Random(819)
    gardens = (7, 12, 28, 30, 33, 35, 37, 40)
    previous = -1
    for x, y in sorted(nodes, key=lambda p: (p[1], p[0])):
        n = stones[x, y]
        if n in gardens:
            if n == previous:
                n = rng.choice([a for a in gardens if a != previous])
                stones[x, y], stones[x+1, y] = n, n+1
            previous = n
        elif n < 7 or n in (16, 18, 20) or 21 <= n <= 27:
            nearby = [stones[p] % 7 for p in
                      ((x-1, y), (x-2, y), (x, y-1), (x, y-2))
                      if p in stones]
            if n % 7 in nearby:
                options = [i for i in range(7) if i not in nearby]
                stones[x, y] = rng.choice(options)+(21 if n >= 21 else 0)
    return stones


class OpenCourt(SunveilCourt):
    """Add a decorative south walk behind the two existing torch mounts."""

    shade_file = ROOT/'footing.png'
    choose = staticmethod(distribute)

    def paint_backdrop(self, integrated: bool) -> None:
        """Use the native floor atlas beneath the open facade."""
        if not self.hd:
            super().paint_backdrop(integrated)
            return
        self.torch_points = [(475, -115), (889, -115), (552, 546), (812, 546)]
        self.surround = image(ROOT/'threshold.png')
        self.ground.blit(self.surround, (0, 0))
        self.walk = pygame.Surface((240, 184)).convert()
        for row, (shift, tiles) in enumerate(((57, '012'), (12, '301'),
                                              (84, '130'))):
            for col, index in enumerate(tiles):
                area = self.rects['floor'+index][:4]
                self.walk.blit(self.atlas, (124*col-shift, 74*row), area)

    def prepare_lighting(self, maze: Maze) -> None:
        """Omit the invisible sill's shadow solely from the lighting pass."""
        if not self.hd:
            super().prepare_lighting(maze)
            return
        edges = tuple(e for e in maze.edges if set(e) != {(7, 5), (7, 6)})
        super().prepare_lighting(replace(maze, edges=edges))
        settings = self.settings.lighting.surfaces
        floor = self.walk.copy()
        ambient_shade(floor, settings)
        if settings.torches and settings.torch_intensity:
            light = ellipse(round(self.size*settings.torch_radius),
                            round(self.height*settings.torch_radius),
                            settings.torch_color, settings.torch_intensity,
                            additive=True)
            for x, y in self.lamps:
                centered(floor, light, (x-849, y-794+self.height//2),
                         pygame.BLEND_RGB_ADD)
        floor.blit(self.surround, (0, 0), (849, 794, 240, 184))
        self.ground.blit(floor, (849, 794))
