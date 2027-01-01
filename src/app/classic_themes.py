"""Load Classic's five world pairs and their level-specific art overrides."""
from functools import lru_cache
import json
from typing import TypedDict, cast

from app.graphics import UI_ART

Point = tuple[int, int]
Rect = tuple[int, int, int, int]


class SceneStyle(TypedDict, total=False):
    """Optional per-scene presentation settings."""

    player_scale: float
    enemy_scale: float
    sprite_pitch: int
    actor_scales: list[float]
    torch_gain: float
    gem_height: int
    overscan_top: int
    wall_rise: int
    wall_clip: Rect


class Ornaments(TypedDict):
    """Name the unprojected masters and the end of the wall top plane."""

    crest: str
    engravings: list[str]
    face_height: int


class Scene(SceneStyle):
    """Register a painted scene to an existing maze projection."""

    grid: Point
    bounds: Point
    fit: Rect
    background: str
    walls: str
    contact: str
    flow: str
    basins: list[Point]
    torches: list[Point]
    water: list[Rect]
    rates: list[float]


class Theme(TypedDict, total=False):
    """Art inputs for the shared renderer, with campaign defaults."""

    name: str
    tileset: str
    floor: list[str]
    decorations: bool
    actors: str
    slimes: list[str]
    ambient: list[str]
    background: str
    scene: Scene
    ornaments: Ornaments


@lru_cache(maxsize=1)
def campaign() -> tuple[Theme, ...]:
    """Resolve level overrides over world and campaign defaults."""
    data = json.loads((UI_ART/'classic-themes.json').read_text('utf-8'))
    return tuple(cast(Theme, data['defaults'] | world.get('defaults', {}) |
                      level) for world in data['worlds']
                 for level in world['levels'])


def classic_theme(level: int) -> Theme:
    """Use the final slot's defaults beyond the ten campaign entries."""
    themes = campaign()
    return themes[min(level, len(themes))-1]
