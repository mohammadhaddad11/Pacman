"""Apply small registered light buffers behind depth-sorted Sunveil sprites."""
import pygame

from app.graphics import image
from app.moss_lighting import centered, ellipse
from core.engine import Snapshot
from core.maze import Maze
from app.sunveil.court import ROOT
from app.sunveil.open_court import OpenCourt

FALLS = ((327, 59, 146, 202), (1451, 59, 146, 202),
         (8, 573, 217, 374), (1681, 593, 224, 355))


def draw_water(dest: pygame.Surface, flow: pygame.Surface,
               falls: tuple[tuple[int, int, int, int], ...],
               clock: float, rates: tuple[float, ...] = (16.,)*4) -> None:
    """Blit the four masked columns of LitCourt's looping water atlas."""
    pitch, step = flow.get_width()//4, flow.get_height()//16
    for i, (x, y, w, h) in enumerate(falls):
        k = (int(clock*rates[i])+5*i) % 16
        dest.blit(flow, (x, y), (pitch*i, step*k, w, h),
                  special_flags=pygame.BLEND_RGB_ADD)


class LitCourt(OpenCourt):
    """Keep exterior movement on the same pause-aware clock as the gems."""

    falls = FALLS
    flow_file = ROOT/'current.png'
    shade_file = ROOT/'contact.png'

    def prepare(self, maze: Maze, bounds: tuple[int, int]) -> None:
        """Cache light pools, moving reflections and grounded foot shadows."""
        super().prepare(maze, bounds)
        if not self.hd:
            return
        self.flow = image(self.flow_file).convert()
        self.warm = [ellipse(141, 133, (255, 119, 24), .066+i*.019, True)
                     for i in range(4)]
        self.flame = [ellipse(34, 46, (255, 145, 33), .07+i*.066, True)
                      for i in range(4)]
        self.reflection = ellipse(186, 161, (42, 148, 239), .093, True)
        self.splash = ellipse(99, 53, (54, 177, 229), .115, True)
        self.feet = {key: ellipse(rx, 9, (12, 7, 8), strength)
                     for key, rx, strength in [('player', 28, .49),
                                               ('brute', 34, .46),
                                               ('hop0', 32, .39),
                                               ('hop1', 30, .26),
                                               ('hop2', 28, .14)]}

    def prepare_lighting(self, maze: Maze) -> None:
        """Seat the stone returns on the unchanged walk after torch shading."""
        super().prepare_lighting(maze)
        if self.hd:
            self.ground.blit(image(ROOT/'reveals.png'), (849, 794))

    def draw(self, screen: pygame.Surface, view: Snapshot) -> None:
        """Schedule one background pass before the first sorted sprite."""
        self.pending = True
        super().draw(screen, view)

    def environment(self, dest: pygame.Surface) -> None:
        """Light adjacent surfaces while keeping pickups and actors clear."""
        add = pygame.BLEND_RGB_ADD
        if 'water' not in self.disabled:
            draw_water(dest, self.flow, self.falls, self.clock)
        for i, (x, y, w, h) in enumerate(self.falls):
            point = (x+w//2, y+h-(36 if i < 2 else 61))
            centered(dest, self.reflection, point, add)
            centered(dest, self.splash, point, add)
        if self.settings.lighting.surfaces.torches:
            self.torches(dest)

    def torches(self, dest: pygame.Surface) -> None:
        """Animate the registered light sources over the background."""
        add = pygame.BLEND_RGB_ADD
        for x, y in self.lamps:
            n = (1 if 'torch' in self.disabled
                 else self.flicker(self.clock, x))
            centered(dest, self.warm[n], (x, y+40), add)
            centered(dest, self.flame[n], (x, y-4+n*2), add)

    def stamp(self, dest: pygame.Surface, key: str, x: int, y: int) -> None:
        """Keep a soft penumbra around the tighter foot shadow."""
        if self.hd and self.pending:
            self.environment(dest)
            self.pending = False
        if self.hd and key in self.feet and key in self.contacts:
            centered(dest, self.feet[key], (x+1, y+1))
        super().stamp(dest, key, x, y)
