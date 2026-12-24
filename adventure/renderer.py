"""Compose baked dungeon sprites using ground-space painter ordering."""
import json
from pathlib import Path

import pygame

from adventure.themes import for_level
from app.board import Viewport
from app.graphics import Box, RGB, frame, image, rule
from core.engine import EnemyState, Snapshot
from core.maze import Direction, Maze

ART = Path(__file__).with_name("art")


class DungeonRenderer:
    """Render wall height, tile textures, monsters and hazard telegraphs."""

    def __init__(self) -> None:
        """Read the prepared sprite manifest and initialize stage caches."""
        data = json.loads((ART / "manifest.json").read_text(encoding="utf-8"))
        self.bounds: dict[str, dict[str, Box]] = {
            size: {name: tuple(rect) for name, rect in table.items()}
            for size, table in data["atlases"].items()
        }
        self.atlases: dict[int, pygame.Surface] = {}
        self.floor: pygame.Surface | None = None
        self.maze: Maze | None = None
        self.level = 0
        self.walls: list[tuple[int, str, int, int]] = []

    def label(self, level: int) -> tuple[str, str, RGB]:
        """Return stage text and accent from data."""
        theme = for_level(level)
        return theme.name, theme.subtitle, theme.color

    def stamp(self, target: pygame.Surface, size: int, name: str,
              x: int, y: int, anchor: str = "corner") -> None:
        """Draw a cached atlas rectangle at its declared ground anchor."""
        sx, sy, w, h = self.bounds[str(size)][name]
        if anchor != "corner":
            x -= w // 2
            y -= h if anchor == "feet" else h // 2
        target.blit(self.atlases[size], (x, y), (sx, sy, w, h))

    def load_stage(self, v: Viewport, view: Snapshot) -> None:
        """Cache painted floors and unique wall draw records for a stage."""
        size, dy = v.size, v.height
        if size not in self.atlases:
            self.atlases[size] = image(ART / f"atlas{size}.png")
        self.maze, self.level = view.maze, view.level
        w, h = size*view.maze.width, dy*view.maze.height
        self.floor = pygame.Surface((w, h)).convert()
        self.floor.fill((18, 22, 24))
        theme_index = (view.level - 1) % 10
        for r, c in view.maze.cells:
            noise = (r*43 + c*71 + r*c*29) % 19
            variant = 2 if noise == 3 else int(noise > 8)
            x, y = c*size, r*dy
            self.stamp(self.floor, size, f"{theme_index}_floor{variant}", x, y)
            if noise % 5 == 0:
                rule(self.floor, (x+2, y+dy-3, size-4, 2), (49, 45, 39))
        for r, row in enumerate(view.maze.masks):
            for c, mask in enumerate(row):
                if mask == 15:
                    x, y = c * size, r * dy
                    self.stamp(self.floor, size, f"{theme_index}_floor2", x, y)
                    rule(self.floor, (x+3, y+dy-7, size-6, 5), (34, 34, 33))
                    frame(self.floor, (x+4, y+3, size-8, dy-11), (54, 52, 45))
        walls = []
        for (r1, c1), (r2, c2) in view.maze.edges:
            x, y = v.point(r1, c1)
            if r1 == r2:
                walls.append((y, f"{theme_index}_wallh", x-2,
                              y-round(size*.26)))
            else:
                walls.append((y+dy, f"{theme_index}_wallv", x-size//14,
                              y-round(size*.24)))
        for r, c in sorted(view.maze.cells):
            if (r*43 + c*71 + r*c*29) % 37 == 2:
                x, y = v.point(r, c)
                walls.append((y+dy//3, f"{theme_index}_prop", x+size//5,
                              y+dy//3))
        self.walls = walls

    def draw(self, screen: pygame.Surface, view: Snapshot) -> None:
        """Render floors and effects, then sort walls and actors by depth."""
        v = Viewport.fit(view.maze, .76)
        if self.maze is not view.maze or self.level != view.level:
            self.load_stage(v, view)
        assert self.floor is not None
        screen.blit(self.floor, (v.x, v.y))
        theme = for_level(view.level)
        for row, col in view.gums:
            x, y = v.center(row, col)
            gem = f"gem{theme.gem}"
            self.stamp(screen, v.size, gem, x, y, "center")
        for row, col in view.supers:
            x, y = v.center(row, col)
            span = v.size // 4
            frame(screen, (x-span, y-span, span*2, span*2), (225, 177, 100))
            self.stamp(screen, v.size, "relic", x, y, "center")
        self.draw_marks(screen, v, view)
        drawables: list[tuple[int, str, int, int, str]] = [
            (depth, image_name, x, y, "feet" if "_prop" in image_name
             else "corner") for depth, image_name, x, y in self.walls
        ]
        animation = int(view.time * 9) % 3
        for slot, actor in enumerate((*view.enemies, view.player)):
            if actor.state is EnemyState.RESPAWNING:
                continue
            x, y = v.center(actor.row, actor.col)
            drawables.append((y, "shadow", x, y+3, "center"))
            if slot == 4:
                direction = tuple(Direction).index(actor.direction)
                key = f"player{direction}_{animation}"
            else:
                ice = "_ice" if actor.state is EnemyState.FRIGHTENED else ""
                key = f"{theme.roster[slot]}_{animation}{ice}"
                if actor.state is EnemyState.WARNING:
                    frame(screen, (x-10, y-8, 21, 17), (249, 181, 99))
            drawables.append((y, key, x, y+3, "feet"))
        drawables.sort(key=lambda item: item[0])
        for _, name, x, y, anchor in drawables:
            self.stamp(screen, v.size, name, x, y, anchor)

    @staticmethod
    def draw_marks(screen: pygame.Surface, v: Viewport,
                   view: Snapshot) -> None:
        """Draw warnings before their corresponding active ground effects."""
        colors = {"beam": (104, 238, 248), "charge": (251, 179, 128),
                  "curse": (223, 136, 255), "rune": (221, 150, 255),
                  "fire": (255, 138, 88), "dart": (149, 237, 200)}
        for mark in view.marks:
            color = colors.get(mark.kind, (253, 187, 132))
            for row, col in mark.cells:
                x, y = v.center(row, col)
                w, h = v.size//3, v.height//3
                frame(screen, (x-w, y-h, w*2, h*2), color)
                if mark.active:
                    rule(screen, (x-w, y-2, w*2, 5), color)
                    rule(screen, (x-2, y-h, 5, h*2), color)
                else:
                    rule(screen, (x-2, y-2, 5, 5), color)
