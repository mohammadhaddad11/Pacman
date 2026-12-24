"""Common board layout and the renderer contract."""
from dataclasses import dataclass
from typing import Protocol

import pygame

from app.graphics import RGB
from core.engine import Snapshot
from core.maze import Maze

BOARD = (267, 113, 798, 541)
SIZES = (26, 32, 38, 44, 50, 56, 62, 68, 74, 80)


@dataclass(frozen=True)
class Viewport:
    """Map grid corners and actor ground anchors to screen coordinates."""

    x: int
    y: int
    size: int
    height: int

    @classmethod
    def fit(cls, maze: Maze, squash: float) -> "Viewport":
        """Fit and center the board with room for the tallest artwork."""
        x, y, w, h = BOARD
        valid = [size for size in SIZES if size * maze.width <= w - 40
                 and round(size * squash) * maze.height <= h - 47]
        size = max(valid, default=SIZES[0])
        height = round(size * squash)
        return cls(x + (w - maze.width * size)//2,
                   y + (h - maze.height * height)//2 + 7, size, height)

    def point(self, row: float, col: float) -> tuple[int, int]:
        """Map a grid vertex to a screen point."""
        return self.x + round(col*self.size), self.y + round(row*self.height)

    def center(self, row: float, col: float) -> tuple[int, int]:
        """Map a cell center or an actor's interpolated ground pose."""
        return self.point(row + .5, col + .5)


class Renderer(Protocol):
    """Render a board with optional presentation-specific metadata."""

    def label(self, level: int) -> tuple[str, str, RGB]:
        """Return the visible stage name, subtitle, and accent."""
        ...

    def draw(self, screen: pygame.Surface, view: Snapshot) -> None:
        """Draw an immutable snapshot onto the board viewport."""
        ...
