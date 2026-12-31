"""Validated development settings for the standalone Moss Court preview."""
from dataclasses import dataclass
import json
from math import isfinite
from pathlib import Path

from app.moss_boundary import BoundarySettings

SETTINGS_PATH = Path(__file__).resolve().parents[2] / "visual_settings.json"
Placement = tuple[float, float, int, int]
POSITIONS: dict[str, tuple[Placement, ...]] = {
    "waterfall": ((.06, -.035, 0, 0), (.94, -.035, 0, 0)),
    "rock": ((.15, -.12, 0, 0), (.83, -.12, 0, 0),
             (-.04, .83, 0, 0), (1.04, .86, 0, 0)),
    "pillar": ((.26, -.11, 0, 0), (.74, -.11, 0, 0)),
    "arch": ((.02, 1.22, 0, 0), (.98, 1.22, 0, 0)),
}


@dataclass(frozen=True)
class SurfaceLighting:
    """Moss Court effects cached into the floor and stone surfaces."""

    wall_shadows: bool = True
    wall_opacity: float = .29
    wall_softness: float = .48
    occlusion: bool = True
    occlusion_strength: float = .26
    ambient: bool = True
    brightness: float = .96
    torches: bool = True
    torch_radius: float = 1.65
    torch_intensity: float = .32
    torch_color: tuple[int, int, int] = (255, 172, 78)


@dataclass(frozen=True)
class Lighting:
    """Static surface lighting and reusable moving light or shadow stamps."""

    surfaces: SurfaceLighting = SurfaceLighting()
    contact_shadows: bool = True
    contact_opacity: float = .49
    contact_size: float = 1.
    gem_shadows: bool = True
    gem_glow: bool = True
    gem_intensity: float = .075


@dataclass(frozen=True)
class VisualSettings:
    """Presentation data kept separate from the gameplay config."""

    enabled: bool = True
    contain: bool = False
    anchor: tuple[float, float] = (.50, .32)
    density: float = .85
    brightness: float = .80
    opacity: float = .90
    rock: float = 1.
    pillar: float = 1.
    waterfall: float = 1.
    arch: float = 1.
    positions: dict[str, tuple[Placement, ...]] | None = None
    actors: tuple[float, ...] = (1., 1., 1., 1., 1.)
    margins: tuple[int, int] = (0, 0)
    lighting: Lighting = Lighting()
    boundary: BoundarySettings = BoundarySettings()


def number(value: object, default: float, lo: float, hi: float) -> float:
    """Clamp finite numeric values and replace malformed values."""
    if type(value) not in (float, int) or not isinstance(value, (float, int)):
        return default
    if value < lo:
        return lo
    if value > hi:
        return hi
    return float(value) if isfinite(value) else default


def section(data: object, name: str) -> dict[str, object]:
    """Return a JSON object or a safe empty table."""
    if isinstance(data, dict):
        item = data.get(name)
        if isinstance(item, dict):
            return dict(item)
    return {}


def placements(raw: object, default: tuple[Placement, ...]
               ) -> tuple[Placement, ...]:
    """Validate normalized coordinates and bounded pixel offsets."""
    if not isinstance(raw, list):
        return default
    entries: list[Placement] = []
    for item in raw[:12]:
        if isinstance(item, list) and len(item) == 4:
            entries.append((number(item[0], .5, -.3, 1.3),
                            number(item[1], .5, -.3, 1.3),
                            int(number(item[2], 0, -120, 120)),
                            int(number(item[3], 0, -120, 120))))
    return tuple(entries)


def switch(data: dict[str, object], name: str) -> bool:
    """Read an effect toggle with the enabled default."""
    value = data.get(name)
    return value if isinstance(value, bool) else True


def light_settings(data: object) -> Lighting:
    """Validate tightly bounded lighting values from the preview JSON."""
    light = section(data, "lighting")
    contact = section(light, "contact_shadows")
    walls = section(light, "wall_shadows")
    occlusion = section(light, "ambient_occlusion")
    ambient = section(light, "ambient")
    torch = section(light, "torch")
    gems = section(light, "gems")
    color = torch.get("color")
    red, green, blue = SurfaceLighting().torch_color
    if isinstance(color, list) and len(color) == 3:
        red = int(number(color[0], red, 0, 255))
        green = int(number(color[1], green, 0, 255))
        blue = int(number(color[2], blue, 0, 255))
    return Lighting(
        surfaces=SurfaceLighting(
            wall_shadows=switch(walls, "enabled"),
            wall_opacity=number(walls.get("opacity"), .29, 0, .65),
            wall_softness=number(walls.get("softness"), .48, .16, .85),
            occlusion=switch(occlusion, "enabled"),
            occlusion_strength=number(occlusion.get("strength"), .26, 0, .65),
            ambient=switch(ambient, "enabled"),
            brightness=number(ambient.get("brightness"), .96, .75, 1),
            torches=switch(torch, "enabled"),
            torch_radius=number(torch.get("radius"), 1.65, .5, 2.5),
            torch_intensity=number(torch.get("intensity"), .32, 0, .6),
            torch_color=(red, green, blue),
        ),
        contact_shadows=switch(contact, "enabled"),
        contact_opacity=number(contact.get("opacity"), .49, 0, .8),
        contact_size=number(contact.get("size"), 1., .55, 1.5),
        gem_shadows=switch(gems, "shadows"),
        gem_glow=switch(gems, "glow"),
        gem_intensity=number(gems.get("glow_intensity"), .075, 0, .25),
    )


def read(path: Path = SETTINGS_PATH) -> VisualSettings:
    """Load editable settings; a malformed root fails atomically."""
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("Visual settings must contain a JSON object.")
    env = section(data, "environment")
    dims = section(env, "sizes")
    pos = section(env, "positions")
    actors = section(data, "sprite_scales")
    edges = section(data, "maze_margins")
    boundary = section(data, "boundary")
    enabled = env.get("enabled", True)
    return VisualSettings(
        enabled=enabled if isinstance(enabled, bool) else True,
        contain=env.get("fit") == "contain",
        anchor=(number(env.get("anchor_x"), .50, 0, 1),
                number(env.get("anchor_y"), .32, 0, 1)),
        density=number(env.get("vegetation_density"), .85, 0, 1.5),
        brightness=number(env.get("background_brightness"), .8, .35, 1.2),
        opacity=number(env.get("opacity"), .9, 0, 1),
        rock=number(dims.get("rock"), 1, .5, 1.5),
        pillar=number(dims.get("pillar"), 1, .5, 1.5),
        waterfall=number(dims.get("waterfall"), 1, .5, 1.5),
        arch=number(dims.get("arch"), 1, .5, 1.5),
        positions={k: placements(pos.get(k), v) for k, v in POSITIONS.items()},
        actors=tuple(number(actors.get(k), 1., .65, 1.35) for k in
                     ("enemy_1", "enemy_2", "enemy_3", "enemy_4", "player")),
        margins=(int(number(edges.get("x_offset"), 0, -48, 48)),
                 int(number(edges.get("y_offset"), 0, -48, 48))),
        lighting=light_settings(data),
        boundary=BoundarySettings(
            enabled=switch(boundary, "enabled"),
            columns=switch(boundary, "columns"),
            foliage=switch(boundary, "foliage"),
            seed=int(number(boundary.get("variation_seed"), 7, 0, 9999)),
            arch_scale=number(boundary.get("arch_scale"), 1., .7, 1.),
        ),
    )
