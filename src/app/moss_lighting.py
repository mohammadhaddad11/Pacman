"""Software light and shadow stamps for the elevated Moss Court board."""
from functools import lru_cache

import pygame

from app.graphics import RGB
from app.visual_settings import Lighting, SurfaceLighting

Point = tuple[int, int]


def falloff(distance_squared: float) -> float:
    """Fade smoothly from the center to zero at unit radius."""
    remaining = max(0., 1. - distance_squared)
    return remaining * remaining


def ellipse(rx: int, ry: int, color: RGB, intensity: float,
            additive: bool = False) -> pygame.Surface:
    """Keep per-frame opacity changes private to each stamp."""
    return _stamp(rx, ry, color, intensity, additive).copy()


@lru_cache(maxsize=96)
def _stamp(rx: int, ry: int, color: RGB, intensity: float,
           additive: bool) -> pygame.Surface:
    """Cache soft stamps by dimensions and light settings across stages."""
    rx, ry = max(1, rx), max(1, ry)
    size = 2*rx+1, 2*ry+1
    rows = []
    xs = [(x/rx)**2 for x in range(-rx, rx+1)]
    r, g, b = color
    for y in range(-ry, 1):
        data = bytearray()
        dy = (y/ry)**2
        for dx in xs:
            weight = intensity*falloff(dx+dy)
            if additive:
                data.extend((round(r*weight), round(g*weight),
                             round(b*weight)))
            else:
                data.extend((r, g, b, round(255*weight)))
        rows.append(data)
    pixels = b"".join(rows + rows[-2::-1])
    if additive:
        return pygame.image.frombytes(pixels, size, "RGB").convert()
    return pygame.image.frombytes(pixels, size, "RGBA").convert_alpha()


@lru_cache(maxsize=16)
def wall_shadow(length: int, unit: int, horizontal: bool,
                settings: SurfaceLighting) -> pygame.Surface:
    """Generate a directional cast with tighter occlusion at the base."""
    reach = max(1, round(unit*settings.wall_softness))
    tight = max(1, round(unit*.14))
    radius = max(reach if settings.wall_shadows else 0, tight)
    half = length//2
    reach_along = half+radius
    width, height = ((reach_along, radius) if horizontal
                     else (radius, reach_along))
    cast_shift = reach*.32 if settings.wall_shadows else 0.
    cast_opacity = settings.wall_opacity if settings.wall_shadows else 0.
    base_opacity = settings.occlusion_strength if settings.occlusion else 0.
    # Cast to the foreground for horizontal edges and right for verticals.
    size = 2*width+1, 2*height+1
    data = bytearray(size[0]*size[1]*4)
    for y in range(-height, height+1):
        for x in range(-width, width+1):
            along, across = (x, y) if horizontal else (y, x)
            end = max(0, abs(along)-half)
            cast = falloff((end**2+((across-cast_shift)*1.45)**2)/reach**2)
            base = falloff((end**2+across**2)/tight**2)
            opacity = 1-(1-cast*cast_opacity)*(1-base*base_opacity)
            data[((y+height)*size[0]+x+width)*4+3] = round(255*opacity)
    return pygame.image.frombytes(bytes(data), size, "RGBA").convert_alpha()


def centered(dest: pygame.Surface, bitmap: pygame.Surface, point: Point,
             blend: int = 0) -> None:
    """Composite a cached stamp around its floor or light anchor."""
    x, y = point
    dest.blit(bitmap, (x-bitmap.get_width()//2, y-bitmap.get_height()//2),
              special_flags=blend)


def ambient_shade(surface: pygame.Surface, settings: SurfaceLighting) -> None:
    """Apply the stone ambient level while preserving wall transparency."""
    if settings.ambient and settings.brightness < 1:
        shade = round(255*settings.brightness)
        surface.fill((shade, shade, shade),
                     special_flags=pygame.BLEND_RGB_MULT)


def contact_stamps(size: int, row: int,
                   settings: Lighting) -> dict[str, pygame.Surface]:
    """Create small stamps that follow interpolated actor and gem anchors."""
    stamps: dict[str, pygame.Surface] = {}
    if settings.contact_shadows and settings.contact_opacity:
        for key, scale in (("player", .30), ("brute", .36)):
            factor = settings.contact_size
            stamps[key] = ellipse(round(size*scale*factor),
                                  round(row*.24*factor), (0, 0, 0),
                                  settings.contact_opacity)
        for height in range(6):
            factor = settings.contact_size*(1-height*.055)
            stamps[f"hop{height}"] = ellipse(
                round(size*.35*factor), round(row*.25*factor), (0, 0, 0),
                settings.contact_opacity*(1-height*.085),
            )
    if settings.gem_shadows:
        stamps["gem_shadow"] = ellipse(round(size*.14), round(row*.13),
                                       (0, 0, 0), .27)
    if settings.gem_glow and settings.gem_intensity:
        for key, color in (("gem", (147, 227, 76)), ("relic", (255, 196, 84))):
            stamps[f"{key}_halo"] = ellipse(round(size*.23), round(row*.41),
                                            color, settings.gem_intensity)
    return stamps
