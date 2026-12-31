"""Prepare miniature animation and effect bitmaps from the supplied artwork."""
import math
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageEnhance

from bake import RES, sheet, trim

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.moss_animation import (  # noqa: E402
    AMBIENT, BREATH_FRAMES, ELEMENTS, HOP_FRAMES, silhouette,
)

Sprite = tuple[Image.Image, int, int]
COLORS = ((171, 233, 89), (154, 220, 250), (255, 166, 57), (185, 122, 240))


def blob(w: int, h: int, rgb: tuple[int, int, int], alpha: int) -> Image.Image:
    """Produce a soft premultiplied-looking radial pool with zero outer alpha."""
    im = Image.new("RGBA", (w, h))
    for y in range(h):
        for x in range(w):
            radius = ((2*x+1)/w-1)**2+((2*y+1)/h-1)**2
            im.putpixel((x, y), (*rgb, round(alpha*max(0., 1-radius)**2)))
    return im


def polish(sprites: dict[str, Sprite]) -> None:
    """Bake foot-registered animation, small particles and flicker variants."""
    for key, (im, ax, ay) in list(sprites.items()):
        if key.startswith(("player", "brute")):
            factor = 1.20 if key.startswith("player") else 1.15
            sprites[key] = (im.resize((round(im.width*factor),
                                       round(im.height*factor)), RES),
                            round(ax*factor), round(ay*factor))
    for stage in range(6):
        scale = 1-stage*.069
        shade = blob(round(81*scale), round(24*scale), (14, 17, 21),
                     158-14*stage)
        sprites[f"shade{stage}"] = shade, shade.width//2, shade.height//2
    for k in range(4):
        im, ax, ay = sprites["light"]
        lit = im.copy()
        lit.putalpha(im.getchannel("A").point(lambda a: round(a*(.78+.15*k))))
        sprites[f"light{k}"] = lit, ax, ay
        im, ax, ay = sprites["fire"]
        fire = im.copy()
        flame = im.crop((0, 0, im.width, im.height//2))
        flame = ImageEnhance.Brightness(flame).enhance(.91+.07*k)
        fire.paste(flame, (0, 0))
        sprites[f"fire{k}"] = fire, ax, ay
    ring = Image.new("RGBA", (90, 27))
    pen = ImageDraw.Draw(ring)
    for box in ((4, 4, 85, 22), (5, 5, 84, 23)):
        for a in (14, 126, 243):
            pen.arc(box, a, a+67, fill=(234, 218, 252, 205), width=2)
    pen.polygon(((44, 18), (49, 22), (44, 26), (39, 22)), fill="#e7dafa")
    sprites["fright"] = ring, 45, 13
    sheet_im = sheet("Slime")
    edges = (0, 113, 225, 338, 480)
    for row, element in enumerate(ELEMENTS):
        frames = [trim(sheet_im.crop((c*384, round(edges[row]*1024/480),
                                      (c+1)*384,
                                      round(edges[row+1]*1024/480))))
                  for c in range(4)]
        w = 91
        h = round(w*frames[0].height/frames[0].width)
        for k in range(HOP_FRAMES+BREATH_FRAMES):
            if k < HOP_FRAMES:
                u = k/HOP_FRAMES
                sx, sy, wobble = silhouette(u)
                # Authored compressed, tall and recovering silhouettes.
                stops = ((0., 0), (.10, 1), (.28, 2), (.60, 2), (.81, 1),
                         (.91, 3), (1., 0))
                j = next(j for j in range(1, len(stops)) if u <= stops[j][0])
                a, i = stops[j-1]
                b, n = stops[j]
                mix = (u-a)/(b-a)
            else:
                u = (k-HOP_FRAMES)/(BREATH_FRAMES-1)-.5
                sx, sy, wobble = 1-.05*u, 1+.09*u, 0.
                i = n = 0
                mix = 0.
            size = round(w*sx), round(h*sy)
            im = Image.blend(frames[i].resize(size, RES),
                             frames[n].resize(size, RES), mix)
            sprites[f"{element}{k}"] = im, round(im.width*(.5+wobble)), im.height
        rgb = COLORS[row]
        for k in range(4):
            im = blob(114, 46, rgb, 52+12*k)
            sprites[f"{element}_glow{k}"] = im, 57, 23
        effects = [s[0] for s in AMBIENT[element]]
        if element in ("nature", "ice"):
            effects.append("droplet" if row == 0 else "mist")
        for effect in effects:
            for k in range(6):
                a = round(208*(1-k/6)**1.4)
                if effect in ("mist", "wisp", "smoke"):
                    im = blob(19+k*2, 11+k, rgb, round(a*.65))
                elif effect in ("crystal", "spark"):
                    im = Image.new("RGBA", (15, 15))
                    pen = ImageDraw.Draw(im)
                    pen.polygon(((7, 0), (9, 5), (14, 7), (9, 8), (7, 14),
                                 (5, 9), (0, 7), (5, 5)), fill=(*rgb, a))
                else:
                    im = blob(11, 11, rgb, a)
                    ImageDraw.Draw(im).ellipse((4, 3, 7, 7),
                                               fill=(251, 236, 198, a))
                sprites[element+"_"+effect+str(k)] = (
                    im, im.width//2, im.height//2)
    sprites["glint"] = sprites["ice_crystal0"]
