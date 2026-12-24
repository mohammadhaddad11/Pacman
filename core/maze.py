"""Validate wall masks and expose wall-safe graph operations."""
from collections import deque
from dataclasses import dataclass
from enum import Enum
from typing import Iterable

Cell = tuple[int, int]
Edge = tuple[Cell, Cell]


class Direction(Enum):
    """Cardinal movement ordered by the external wall bit encoding."""

    UP = (-1, 0, 1, 4)
    RIGHT = (0, 1, 2, 8)
    DOWN = (1, 0, 4, 1)
    LEFT = (0, -1, 8, 2)

    def from_cell(self, cell: Cell) -> Cell:
        """Return the adjacent grid coordinate."""
        dr, dc, _, _ = self.value
        return cell[0] + dr, cell[1] + dc


class MazeError(ValueError):
    """A maze could not be loaded or is unsuitable for play."""


@dataclass(frozen=True)
class Maze:
    """A validated, immutable maze and its precomputed topology."""

    masks: tuple[tuple[int, ...], ...]
    cells: frozenset[Cell]
    edges: tuple[Edge, ...]

    @property
    def width(self) -> int:
        """Return the column count."""
        return len(self.masks[0])

    @property
    def height(self) -> int:
        """Return the row count."""
        return len(self.masks)

    @property
    def center(self) -> Cell:
        """Return the first walkable cell closest to the geometric center."""
        top, bottom = (self.height - 1) // 2, self.height // 2
        left, right = (self.width - 1) // 2, self.width // 2
        preferred = bottom, right
        candidates = (preferred, (bottom, left), (top, right), (top, left))
        return next((cell for cell in candidates if cell in self.cells),
                    preferred)

    @property
    def corners(self) -> tuple[Cell, ...]:
        """Return clockwise spawn positions starting at the upper left."""
        return ((0, 0), (0, self.width - 1),
                (self.height - 1, self.width - 1), (self.height - 1, 0))

    @classmethod
    def create(cls, rows: Iterable[Iterable[int]],
               width: int, height: int) -> "Maze":
        """Check dimensions, borders, wall agreement and reachability."""
        masks = tuple(tuple(row) for row in rows)
        if len(masks) != height or any(len(row) != width for row in masks):
            raise MazeError("Maze dimensions do not match the request.")
        if any(not isinstance(mask, int) or not 0 <= mask <= 15
               for row in masks for mask in row):
            raise MazeError("Maze contains an invalid wall mask.")
        cells = frozenset((r, c) for r in range(height) for c in range(width)
                          if masks[r][c] != 15)
        edges = set()
        for r in range(height):
            for c in range(width):
                corners = (((r, c), (r, c+1)), ((r, c+1), (r+1, c+1)),
                           ((r+1, c), (r+1, c+1)), ((r, c), (r+1, c)))
                for direction, edge in zip(Direction, corners):
                    _, _, bit, opposite = direction.value
                    nr, nc = direction.from_cell((r, c))
                    closed = bool(masks[r][c] & bit)
                    inside = 0 <= nr < height and 0 <= nc < width
                    match = bool(masks[nr][nc] & opposite) if inside else True
                    if closed != match:
                        raise MazeError(
                            f"Conflicting walls at row {r}, col {c}."
                        )
                    if closed:
                        edges.add(edge)
        maze = cls(masks, cells, tuple(sorted(edges)))
        if not {maze.center, *maze.corners} <= cells:
            raise MazeError("The maze has a blocked player or enemy spawn.")
        if len(maze.distances(maze.center)) != len(cells):
            raise MazeError("The maze has unreachable corridors.")
        return maze

    def step(self, cell: Cell, direction: Direction) -> Cell:
        """Return the reachable next cell or the unchanged cell."""
        _, _, bit, _ = direction.value
        return cell if self.masks[cell[0]][cell[1]] & bit else (
            direction.from_cell(cell)
        )

    def neighbors(self, cell: Cell) -> tuple[Cell, ...]:
        """Return open cardinal neighbors."""
        return tuple(other for direction in Direction
                     if (other := self.step(cell, direction)) != cell)

    def distances(self, start: Cell) -> dict[Cell, int]:
        """Return shortest wall-safe distances from the origin."""
        distance = {start: 0}
        queue = deque([start])
        while queue:
            cell = queue.popleft()
            for other in self.neighbors(cell):
                if other not in distance:
                    distance[other] = distance[cell] + 1
                    queue.append(other)
        return distance

    def ray(self, start: Cell, direction: Direction) -> tuple[Cell, ...]:
        """Trace a straight corridor up to its first closed edge."""
        cells = []
        while (other := self.step(start, direction)) != start:
            cells.append(other)
            start = other
        return tuple(cells)
