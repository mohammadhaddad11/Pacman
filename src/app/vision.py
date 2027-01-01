"""Project the simulation's unobstructed sight segments onto the floor."""
from math import atan2, ceil, cos, pi, radians, sin

import pygame

from core.config import Config
from core.personalities import Sight
from core.engine import ActorView, EnemyState, Snapshot
from core.maze import Maze
from core.sight import Point, obstruction

PATROL = (64, 191, 178, 43)
PURSUIT = (249, 166, 59, 49)


def outline(maze: Maze, actor: ActorView, config: Config) -> list[Point]:
    """Sample the arc and both sides of every possible wall discontinuity."""
    r, c = origin = actor.row, actor.col
    dr, dc, _, _ = actor.direction.value
    axis = atan2(dr, dc)
    sight: Config | Sight = actor.sight or config
    half = radians(sight.enemy_fov/2)
    radius = sight.enemy_range
    steps = ceil(sight.enemy_fov/2)
    angles = {-half+2*half*i/steps for i in range(steps+1)}
    for y in range(max(0, ceil(r+.5-radius)),
                   min(maze.height+1, int(r+.5+radius)+1)):
        for x in range(max(0, ceil(c+.5-radius)),
                       min(maze.width+1, int(c+.5+radius)+1)):
            dy, dx = y-.5-r, x-.5-c
            if dy*dy+dx*dx > radius*radius:
                continue
            angle = (atan2(dy, dx)-axis+pi) % (2*pi)-pi
            for a in (angle-1e-6, angle, angle+1e-6):
                if -half < a < half:
                    angles.add(a)
    points = [origin]
    for angle in sorted(angles):
        dy = radius*sin(axis+angle)
        dx = radius*cos(axis+angle)
        hit = obstruction(maze, origin, (r+dy, c+dx))
        t = 1. if hit is None else hit
        points.append((r+dy*t, c+dx*t))
    return points


def draw_vision(dest: pygame.Surface, view: Snapshot, config: Config,
                x: int, y: int, width: int, height: int) -> None:
    """Supersample only the projected footprint, before walls and actors."""
    for enemy in view.enemies:
        if enemy.state in (EnemyState.RESPAWNING, EnemyState.FRIGHTENED):
            continue
        color = PURSUIT if enemy.state == EnemyState.CHASE else PATROL
        points = [(round(2*(x+(c+.5)*width)), round(2*(y+(r+.5)*height)))
                  for r, c in outline(view.maze, enemy, config)]
        left = min(px for px, _ in points)//2
        top = min(py for _, py in points)//2
        w = max(px for px, _ in points)//2-left+1
        h = max(py for _, py in points)//2-top+1
        layer = pygame.Surface((2*w, 2*h), pygame.SRCALPHA)
        layer.fill((*color[:3], 0))
        pygame.draw.polygon(layer, color, [(px-left*2, py-top*2)
                                           for px, py in points])
        dest.blit(pygame.transform.smoothscale(layer, (w, h)), (left, top))
