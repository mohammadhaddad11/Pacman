"""Validate projected wall coverage without changing gameplay."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import pygame

from app.moss_boundary import edge_side
from app.wall_runs import N, E, S, W
from core.config import load
from core.maze_adapter import ExternalMaze
from app.sunveil.court import ROOT, connections, palette, placement


def validate() -> None:
    """Exercise every arm profile, exterior connection and new level seed."""
    source = ExternalMaze()
    config = load(Path('config.json'), lambda _: None)
    page = pygame.image.load(ROOT/'page.png')
    field = pygame.Rect(287, 276, 1364, 518)
    bits = ((N, 0, -1, S), (E, 1, 0, W), (S, 0, 1, N), (W, -1, 0, E))
    seen: set[int] = set()
    ends: set[str] = set()
    # A mocked adjacency alone cannot show a bad alpha edge in the art.
    for mask in range(1, 16):
        for n in range(42):
            for bit, x, y, _ in bits:
                if mask & bit:
                    for step in range(-10, 11):
                        u = 61 if x == 1 else 0 if x else 31+step
                        v = 36 if y == 1 else 0 if y else 18+step
                        assert page.get_at((n*62+u, mask*70+v)).a == 255
    for seed in [*range(1, 201), 31415]:
        with redirect_stdout(StringIO()):
            maze = source.make(config.levels[0], seed)
        nodes = connections(maze)
        assert nodes.keys() == palette(nodes).keys()
        assert palette(nodes) == palette(nodes)
        edges = [e for e in maze.edges if edge_side(e, maze) is None]
        assert sum(m.bit_count() for m in nodes.values()) == 4*len(edges)
        regions: dict[tuple[int, int], pygame.Rect] = {}
        for (x, y), mask in nodes.items():
            seen.add(mask)
            for bit, dx, dy, other in bits:
                if mask & bit:
                    assert nodes[x+dx, y+dy] & other
            if y == 0:
                assert nodes[x, 1] == N | S
                continue
            rect, profile = placement(x, y, mask, field)
            clip = rect.clip(field)
            assert clip and field.contains(clip)
            assert not any(clip.colliderect(r) for r in regions.values())
            regions[x, y] = clip
            if y == 1:
                assert clip.top == field.top and profile == 16
                ends.add('north')
            if y == 14:
                assert clip.bottom == field.bottom and profile == 17
                ends.add('south')
            if x == 0:
                assert clip.left == field.left
                ends.add('west')
            if x == 22:
                assert clip.right == field.right
                ends.add('east')
        for pos, rect in regions.items():
            x, y = pos
            if nodes[pos] & E:
                assert rect.right == regions[x+1, y].left
            if nodes[pos] & S:
                assert rect.bottom == regions[x, y+1].top
    assert len(ends) == 4
    print('201 seeds, all boundaries, generated masks', sorted(seen))


if __name__ == '__main__':
    validate()
