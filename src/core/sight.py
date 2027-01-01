"""Evaluate sight through the same grid edges used for movement."""
from math import cos, floor, hypot, radians

from core.config import Config
from core.personalities import Sight
from core.maze import Cell, Direction, Maze

Point = tuple[float, float]


def tile(point: Point) -> Cell:
    """Map a continuous center coordinate to its nearest cell."""
    return floor(point[0]+.5), floor(point[1]+.5)


def visible(maze: Maze, start: Point, facing: Direction, end: Point,
            config: Config | Sight) -> bool:
    """Trace cell boundaries in order, blocking corner peeks on either edge."""
    dy, dx = end[0]-start[0], end[1]-start[1]
    distance = hypot(dy, dx)
    fy, fx, _, _ = facing.value
    if (distance > config.enemy_range or
            dy*fy+dx*fx+1e-10 < distance*cos(radians(config.enemy_fov/2))):
        return False
    return obstruction(maze, start, end) is None


def obstruction(maze: Maze, start: Point, end: Point) -> float | None:
    """Return the first blocked fraction of the sight segment, if any."""
    dy, dx = end[0]-start[0], end[1]-start[1]
    cell, goal = tile(start), tile(end)
    vertical = Direction.DOWN if dy > 0 else Direction.UP
    horizontal = Direction.RIGHT if dx > 0 else Direction.LEFT
    while cell != goal:
        r, c = cell
        ty = ((r+vertical.value[0]*.5-start[0])/dy
              if r != goal[0] else float('inf'))
        tx = ((c+horizontal.value[1]*.5-start[1])/dx
              if c != goal[1] else float('inf'))
        if abs(tx-ty) < 1e-9:
            for first, second in ((vertical, horizontal),
                                  (horizontal, vertical)):
                via = maze.step(cell, first)
                if via == cell or maze.step(via, second) == via:
                    return min(tx, ty)
            cell = vertical.from_cell(horizontal.from_cell(cell))
        else:
            nxt = maze.step(cell, vertical if ty < tx else horizontal)
            if nxt == cell:
                return min(tx, ty)
            cell = nxt
    return None
