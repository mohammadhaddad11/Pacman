"""Fit the elevated frontal dungeon into the shared game viewport."""
from dataclasses import dataclass
from typing import Protocol

import pygame

from app.graphics import RGB
from app.projection import SQUASH
from core.engine import Snapshot
from core.maze import Maze

BOARD = (25, 148, 1050, 536)
SIZES = (32, 38, 44, 50, 56, 62, 68, 74, 80, 88, 96)
LEGACY_SIZES = (26, 32, 38, 44, 50, 56, 62, 68, 74, 80)


@dataclass(frozen=True)
class Viewport:
    """Project maze positions independently from the simulation."""

    x: int
    y: int
    size: int
    height: int

    @classmethod
    def fit(cls, maze: Maze, reference: bool) -> "Viewport":
        """Center the ground, reserving space outside the playable edges."""
        x, y, w, h = BOARD
        sizes = SIZES if reference else LEGACY_SIZES
        squash = SQUASH if reference else .76
        margin = 228 if reference else 80
        size = max((s for s in sizes if s*maze.width <= w-margin
                    and round(s*squash)*maze.height <= h-131),
                   default=sizes[0])
        height = round(size*squash)
        return cls(x+(w-maze.width*size)//2,
                   y+(h-maze.height*height)//2+12, size, height)

    def point(self, row: float, col: float) -> tuple[int, int]:
        """Project a vertex without skewing rows or columns."""
        return self.x+round(col*self.size), self.y+round(row*self.height)

    def center(self, row: float, col: float) -> tuple[int, int]:
        """Project an actor's interpolated ground anchor."""
        return self.point(row+.5, col+.5)


class Renderer(Protocol):
    """Draw the shared dungeon for either mode."""

    def label(self, level: int) -> tuple[str, str, RGB]:
        """Return the display name, subtitle and accent."""
        ...

    def draw(self, screen: pygame.Surface, view: Snapshot) -> None:
        """Paint an immutable view of the scene."""
        ...
