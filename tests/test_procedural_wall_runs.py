"""Check procedural wall coverage and caching in the approved scene."""
from dataclasses import replace
from itertools import combinations
from pathlib import Path

import pygame
import pytest

from app.graphics import UI_ART, image
from app.hd_court import FullHDCourt
from app.moss_boundary import edge_side
from app.procedural_wall_runs import (
    ProceduralWallRuns, StoneComponents, cap_courses, paired_segments,
)
from core.config import load
from core.engine import Engine
from core.maze_adapter import ExternalMaze


@pytest.mark.parametrize('seed', (42, 137, 31415))
def test_procedural_walls_follow_assigned_maze(
        seed: int, monkeypatch: pytest.MonkeyPatch) -> None:
    """Match every interior edge and retain the static atlas across frames."""
    pytest.importorskip('mazegenerator')
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('RELIC_PROCEDURAL_WALL_PREVIEW', '1')
    monkeypatch.delenv('RELIC_ORIGINAL_INTERIOR', raising=False)
    pygame.display.init()
    pygame.display.set_mode((1100, 740))
    try:
        game = Engine(replace(load(Path('config.json'), lambda _: None),
                              seed=seed), ExternalMaze())
        state = game.snapshot()
        maze = state.maze
        court = FullHDCourt()
        canvas = pygame.Surface((1920, 1080))
        court.draw(canvas, state)
        assert court.hd and (court.size, court.height) == (124, 74)
        field = pygame.Rect(court.x, court.y, maze.width * 124,
                            maze.height * 74)
        assert pygame.Rect(0, 0, *court.bounds).contains(field)
        raster = image(UI_ART/'procedural-wall-review.png')
        edges = {((c, r), (cc, rr)) for (r, c), (rr, cc) in maze.edges
                 if edge_side(((r, c), (rr, cc)), maze) is None}
        planes = ProceduralWallRuns(edges, (court.x, court.y), field, raster)
        pieces = [p.rect for p in planes.footprints()]
        assert all(not a.colliderect(b) for a, b in combinations(pieces, 2))

        for c in range(maze.width + 1):
            for r in range(maze.height + 1):
                for cc, rr in ((c+1, r), (c, r+1)):
                    if cc > maze.width or rr > maze.height:
                        continue
                    point = court.point((r+rr)/2, (c+cc)/2)
                    occupied = any(box.collidepoint(point) for box in pieces)
                    assert occupied == (((c, r), (cc, rr)) in edges)
        assert not any(box.collidepoint(court.point(r+.5, c+.5))
                       for box in pieces for r, c in maze.cells)
        atlas, scenery = court.interior, court.scenery
        assert atlas.get_width() == field.width
        court.draw(canvas, state)
        assert court.interior is atlas and court.scenery is scenery
        assert game.snapshot() == state
    finally:
        pygame.display.quit()


def test_capstone_pairs_share_each_cut_and_keep_the_span() -> None:
    """Align the cap rows while letting adjacent pairs vary in length."""
    first, second = cap_courses(17, 255, 68, 84, (17, 255))
    assert first == second
    assert first[0][0] == 17 and first[-1][1] == 255
    assert all(a < b for a, b in first)
    assert all(b == c for (_, b), (c, _) in zip(first, first[1:]))
    widths = [b-a for a, b in first]
    assert min(widths) >= 44 and max(widths)-min(widths) >= 8

    local_first, local_second = cap_courses(17, 245, 68, 84, (54, 165))
    assert local_first[0][0] == local_second[0][0] == 17
    assert local_first[-1][1] == local_second[-1][1] == 245
    assert {(a, b) for a, b in local_first if 64 < (a+b)//2 < 155} == {
        (a, b) for a, b in local_second if 64 < (a+b)//2 < 155}


def test_paired_caps_absorb_short_remainders_on_both_axes() -> None:
    """Keep seams a minimum distance apart through many run lengths."""
    for step, minimum in ((68, 44), (41, 27)):
        for size in range(minimum, 380):
            pairs = paired_segments(12, 12+size, step, size*9)
            assert pairs[0][0] == 12 and pairs[-1][1] == 12+size
            assert min(b-a for a, b in pairs) >= minimum
            assert all(b == c for (_, b), (c, _) in zip(pairs, pairs[1:]))


def test_coping_runs_continue_across_a_tee() -> None:
    """Pass through a tee without restarting the cap course at its pad."""
    source = pygame.Surface((1, 1))
    edges = {((0, 1), (1, 1)), ((1, 1), (2, 1)), ((1, 1), (1, 2))}
    runs = ProceduralWallRuns(edges, (100, 100), pygame.Rect(0, 0, 500, 500),
                              source, StoneComponents(source, {}, True))
    original = list(runs.footprints())
    caps = list(runs.cap_footprints(original))
    assert len(original) == 4 and len(caps) == 2
    assert max(cap.rect.w for cap in caps) == 2*124+72
    assert sum(p.rect.w*p.rect.h for p in caps) == sum(
        p.rect.w*p.rect.h for p in original)
    assert not caps[0].rect.colliderect(caps[1].rect)
