"""Short-lived corridor memory. No player state enters route selection."""
from collections import deque

from core.maze import Cell, Maze


def cycle_exit(trail: list[Cell], cell: Cell) -> Cell | None:
    """Identify the next edge of a repeating circuit at this junction."""
    path = trail+[cell]
    for period in range(2, len(path)//2+1, 2):
        if path[-period:] == path[-2*period:-period]:
            return path[-period]
    return None


def frontier(maze: Maze, cell: Cell, exits: list[Cell], trail: list[Cell],
             region: set[Cell] | None = None) -> Cell | None:
    """Find a first step to the closest fresh cell through known corridors."""
    seen = {cell}
    queue = deque((c, c) for c in exits)
    while queue:
        here, first = queue.popleft()
        if here in seen or (region is not None and here not in region):
            continue
        if here not in trail:
            return first
        seen.add(here)
        queue.extend((c, first) for c in maze.neighbors(here) if c not in seen)
    return None


def patrol_exits(cell: Cell, choices: list[Cell],
                 trail: list[Cell]) -> list[Cell]:
    """Exclude the looping exit and rank remaining routes by recent use."""
    if len(choices) < 2:
        return choices
    repeated = cycle_exit(trail, cell)
    return sorted((c for c in choices if c != repeated), key=trail.count)
