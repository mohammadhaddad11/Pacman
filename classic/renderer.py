"""Clean, high-contrast arcade visuals using the shared board geometry."""
import pygame

from app.board import Viewport
from app.graphics import RGB, frame, rule
from core.engine import EnemyState, Snapshot
from core.maze import Maze

COLORS = ((251, 124, 142), (120, 213, 238), (239, 156, 101), (186, 156, 247))


class ClassicRenderer:
    """Draw the original geometric courier and four sentinels."""

    def __init__(self) -> None:
        """Start with no cached maze layer."""
        self.maze: Maze | None = None
        self.background: pygame.Surface | None = None

    def label(self, level: int) -> tuple[str, str, RGB]:
        """Return the arcade stage identity."""
        return f"Grid {level:02}", "CLASSIC CIRCUIT", (139, 222, 219)

    def draw(self, screen: pygame.Surface, view: Snapshot) -> None:
        """Draw cached walls, gems, and moving actors."""
        v = Viewport.fit(view.maze, .87)
        if self.maze is not view.maze or self.background is None:
            self.background = self.build(v, view.maze)
            self.maze = view.maze
        screen.blit(self.background, (v.x-5, v.y-5))
        for row, col in view.gums:
            x, y = v.center(row, col)
            rule(screen, (x-2, y-2, 5, 5), (147, 204, 200))
        for row, col in view.supers:
            x, y = v.center(row, col)
            rule(screen, (x-6, y-6, 13, 13), (64, 47, 32))
            frame(screen, (x-6, y-6, 13, 13), (230, 178, 103))
            rule(screen, (x-2, y-2, 5, 5), (252, 217, 147))
        for slot, enemy in enumerate(view.enemies):
            if enemy.state is EnemyState.RESPAWNING:
                continue
            x, y = v.center(enemy.row, enemy.col)
            rgb = ((111, 179, 245) if enemy.state is EnemyState.FRIGHTENED
                   else COLORS[slot])
            s = max(6, v.size // 6)
            rule(screen, (x-s, y-s+2, 2*s, 2*s-2), rgb)
            rule(screen, (x-s+3, y-s, 2*s-6, 2*s+3), rgb)
            rule(screen, (x-4, y-2, 3, 3), (27, 34, 49))
            rule(screen, (x+2, y-2, 3, 3), (27, 34, 49))
        x, y = v.center(view.player.row, view.player.col)
        s = max(6, v.size // 5)
        rgb = (254, 222, 160) if view.power else (195, 250, 209)
        for dy in range(-s, s+1):
            radius = s - abs(dy)
            rule(screen, (x-radius, y+dy, radius*2+1, 1), rgb)
        dr, dc, _, _ = view.player.direction.value
        rule(screen, (x+dc*3-1, y+dr*3-1, 3, 3), (35, 81, 78))

    @staticmethod
    def build(v: Viewport, maze: Maze) -> pygame.Surface:
        """Rasterize each unique maze edge into an opaque board bitmap."""
        w, h = v.size*maze.width, v.height*maze.height
        surface = pygame.Surface((w+10, h+10)).convert()
        surface.fill((12, 23, 30))
        for r, c in maze.cells:
            box = (5+c*v.size, 5+r*v.height, v.size, v.height)
            rule(surface, box, (17, 33, 43) if (r+c) % 2 else (18, 36, 45))
        for (r1, c1), (r2, c2) in maze.edges:
            x, y = 5+c1*v.size, 5+r1*v.height
            dx, dy = (c2-c1)*v.size, (r2-r1)*v.height
            rule(surface, (x-2, y-2, dx+5, dy+5), (34, 93, 114))
            rule(surface, (x, y, dx+1, dy+1), (84, 154, 166))
        return surface
