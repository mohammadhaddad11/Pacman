"""Lay out the open Sunveil court offline from the supplied Moss Court kit."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps

from core.maze import Maze
from experiments.visual_target.full_hd_court import Composition, RESAMPLE
from tools.bake_moss_boundaries import sources

HERE = Path(__file__).resolve().parent


def bake() -> None:
    """Anchor each facade at the unchanged outer edge of the playable field."""
    pieces = sources()
    template = Maze(((0,)*11,)*7, frozenset(), ())
    layout = Composition(template, 124, 145, pieces)
    layout.parts = [p for p in layout.parts
                    if p.name not in ('stairs', 'coping')
                    and not (p.name == 'torch' and p.y > 0)]
    layout.lights = [(475, -115), (889, -115)]
    sides = False
    for part in layout.parts:
        name = part.name
        sides |= name == 'side'
        w, h = part.image.size
        foot = part.y+h
        if sides:
            if name == 'rail':
                continue
            west = part.x < 0
            w = 329 if west else 312
            part.x = 10-w if west else layout.width-10
            if name in ('NW', 'NE', 'side'):
                h = foot+332
            elif name in ('basin', 'fallA', 'fallB'):
                h = 730-part.y
                foot = 730
            elif name in ('mourner', 'orb'):
                h = 466
        elif part.y > 0:
            h, foot = (222 if name.startswith('window') else 210), 724
        elif name in ('north', 'ivywall'):
            h = 329
        elif name == 'torch':
            part.x += -32 if part.x < 682 else 32
            continue
        else:
            h = {'fallA': 262, 'banner': 241, 'gate': 290}[name]
            new_w = round(w*h/part.image.height)
            part.x += (w-new_w)//2
            w = new_w
        part.y = foot-h
        bitmap = pieces[name].resize((w, h), RESAMPLE)
        if sides and west and name in ('side', 'transition'):
            bitmap = ImageOps.mirror(bitmap)
        if name == 'basin':
            bitmap = part.image.resize((w, h), RESAMPLE)
        part.image = bitmap
    plate = layout.paint(pieces, 287, 276)
    # The transparent reveal admits the actual game floor under the jambs.
    y, x = np.indices((184, 240))
    d = 106-abs(x-120)
    shadow = Image.new('RGBA', (240, 184), (16, 11, 11))
    a = .68*np.exp(-np.maximum(d, 0)/15)+.21*(y/184)**2
    a += .26*np.exp(-y/10)*np.exp(-np.maximum(d, 0)/50)
    shadow.putalpha(Image.fromarray(np.uint8(255*np.minimum(a, 1))))
    plate.paste(shadow, (849, 794))
    column = pieces['north'].crop((0, 0, 95, 341)).resize((58, 211), RESAMPLE)
    torch = pieces['torch'].resize((50, 117), RESAMPLE)
    for sign in (-1, 1):
        cx = 969+sign*130
        pillar = column if sign == 1 else ImageOps.mirror(column)
        plate.alpha_composite(pillar, (cx-29, 794))
        soot = Image.new('RGBA', torch.size, (13, 7, 4))
        soot.putalpha(torch.getchannel('A'))
        plate.alpha_composite(soot.filter(ImageFilter.GaussianBlur(4)),
                              (cx-22, 805))
        plate.alpha_composite(torch, (cx-25, 794))
        halo = Image.new('RGBA', (190, 190), (255, 155, 40))
        halo.putalpha(Image.radial_gradient('L').resize(halo.size).point(
            lambda v: round(79*(1-v/255)**2)))
        plate.alpha_composite(halo, (cx-95, 727))
    plate.save(HERE/'threshold.png')
    y, x = np.indices((110, 100))
    dist = np.hypot(np.maximum(abs(x-52)-26, 0),
                    np.maximum(abs(y-59)-32, 0))
    stamp = Image.new('RGBA', (100, 110), (18, 12, 14))
    stamp.putalpha(Image.fromarray(np.uint8(148*np.exp(-dist/6.6))))
    stamp.save(HERE/'footing.png')


if __name__ == '__main__':
    bake()
