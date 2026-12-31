"""Bake frontal stone faces, floor tiles, and light masks offline."""
from dataclasses import dataclass
from math import ceil, floor

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from app.projection import project

Rect = tuple[float, float, float, float]


@dataclass(frozen=True)
class Baked:
    """A prepared bitmap and its offset from projected ground zero."""

    sprite: Image.Image
    x: int
    y: int


def bounds(scale: int, rect: Rect, z: float = 0) -> tuple[int, int, int, int]:
    """Snap projected parallel edges to contiguous pixel bounds."""
    r, c, rr, cc = rect
    x, y = project(r, c, z)
    right, bottom = project(rr, cc, z)
    return (floor(x*scale), floor(y*scale),
            ceil(right*scale), ceil(bottom*scale))


def tile(scale: int, material: Image.Image) -> Baked:
    """Project one floor surface into a rectangular ground tile."""
    l, t, r, b = bounds(scale, (0, 0, 1.012, 1.012))
    dims = r-l, b-t
    texture = ImageOps.fit(material, dims, Image.Resampling.LANCZOS)
    return Baked(texture, l, t)


def prism(scale: int, rect: Rect, height: float,
          materials: tuple[Image.Image, Image.Image],
          ground: float = 0, cap_only: bool = False) -> Baked:
    """Bake the cap, subtle bevels and south face of one stone prism."""
    cap, front = materials
    l, t, r, lip = bounds(scale, rect, height)
    _, _, _, foot = bounds(scale, rect, ground)
    width, top_h = r-l, lip-t
    wall_h = 0 if cap_only else max(1, foot-lip)
    art = Image.new("RGBA", (width, top_h+wall_h))
    texture = ImageOps.fit(cap, (width, top_h), Image.Resampling.LANCZOS)
    art.paste(texture, (0, 0))
    if wall_h:
        dims = width, wall_h
        texture = ImageOps.fit(front, dims, Image.Resampling.LANCZOS)
        art.paste(texture, (0, top_h))
    d = ImageDraw.Draw(art)
    shallow = 2 if width > 9 else 1
    edge = (66, 66, 54)
    d.line((0, 0, 0, top_h-1), fill=edge, width=shallow)
    d.line((width-1, 0, width-1, top_h-1), fill=edge, width=shallow)
    if wall_h:
        d.line((0, top_h, width-1, top_h), fill=(164, 147, 112))
        bevel = ImageEnhance.Brightness(texture).enhance(.54)
        sliver = bevel.crop((0, 1, shallow, wall_h))
        art.paste(sliver, (0, top_h+1))
        d.line((0, top_h+wall_h-1, width-1, top_h+wall_h-1),
               fill=(39, 45, 37))
    return Baked(art, l, t)


def wall_shadow(scale: int, rect: Rect) -> Baked:
    """Bake one softly feathered wall shadow in the ground plane."""
    r, c, rr, cc = rect
    l, t, right, bottom = bounds(scale, (r, c-.035, rr+.25, cc+.10))
    pad = max(5, round(scale*.095))
    alpha = Image.new("L", (right-l+2*pad, bottom-t+2*pad))
    ImageDraw.Draw(alpha).rectangle(
        (pad, pad, pad+right-l-1, pad+bottom-t-1), fill=131
    )
    art = Image.new("RGBA", alpha.size, (6, 12, 9))
    art.putalpha(alpha.filter(ImageFilter.GaussianBlur(pad/2)))
    return Baked(art, l-pad, t-pad)
