"""Bake Sunveil lighting stamps and the recessed bronze entrance inlay."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from tools.bake_moss_boundaries import sources

ROOT = Path(__file__).parent
PLATE = Image.open(ROOT/'threshold.png')
WATER = ((327, 59, 146, 202, 70, 166), (1451, 59, 146, 202, 74, 166),
         (8, 573, 217, 374, 105, 314), (1681, 593, 224, 355, 106, 294))


def entry() -> None:
    """Build stone reveals, footing occlusion and a flush brass border."""
    layer = Image.new('RGBA', (240, 184))
    y, x = np.indices((184, 240))
    edge = 120-abs(x-120)
    strength = (100*np.exp(-abs(edge-34)/11)
                + 84*np.exp(-abs(edge-29)/31)*np.exp(-abs(y-156)/19))
    layer.putalpha(Image.fromarray(np.uint8(strength)))
    trim = Image.new('RGBA', (960, 736))
    pen = ImageDraw.Draw(trim)
    for dy, color, weight in ((0, '#251810db', 10), (2, '#d6a654bb', 4)):
        for sign in (-1, 1):
            for i in (-1, 1):
                pen.line([(480+sign*x, 434+i*y+dy) for x, y in
                          [(57, 0), (94, 19), (313, 19)]], color, weight)
            for cx in (139, 249):
                pen.line([(480+sign*(cx+x), 434+y+dy) for x, y in
                          [(-22, 0), (0, -12), (22, 0), (0, 12), (-22, 0)]],
                         color, weight)
        for radius in (63, 38):
            pen.line([(480+x*radius, 434+y*radius//2+dy) for x, y in
                      [(-1, 0), (0, -1), (1, 0), (0, 1), (-1, 0)]],
                     color, weight)
    fade = np.clip((abs(x-120)-63)/16, 0, 1)
    overlay = trim.resize(layer.size, Image.Resampling.LANCZOS)
    ink = np.asarray(overlay.getchannel('A'))*(.81-.77*fade)
    overlay.putalpha(Image.fromarray(np.uint8(ink)))
    layer.alpha_composite(overlay)
    # Reuse the original masonry course texture inside the recessed jamb.
    facade = sources()['north']
    stone = facade.crop((99, 57, 190, 337))
    column = ImageOps.mirror(facade.crop((0, 0, 95, 341)).resize(
        (58, 211), Image.Resampling.LANCZOS))
    front = np.asarray(column.getchannel('A').crop((39, 0, 84, 184)))
    cap = facade.crop((11, 5, 82, 23)).resize((39, 10))
    face = Image.new('RGBA', (45, 184))
    face.paste(cap, (0, 0))
    for i, (top, end, width) in enumerate(((0, 26, 40), (26, 63, 34),
                                           (63, 102, 34), (102, 139, 34),
                                           (139, 152, 39), (152, 184, 43))):
        h = end-top
        tile = stone.crop((0, i*37, 72, i*37+43)).resize((width-4, h))
        v, u = np.indices((h, width-4))
        light = (.55+.38*u/(width-4)-.24*np.exp(-v/4))
        light += .24*(v == 1)+.27*(u == width-6)-.28*(v == h-1)
        rgb = np.asarray(tile)[:, :, :3]*light[:, :, None]
        for j in range(width-4):
            offset = round(9*j/(width-4))
            strip = Image.fromarray(np.uint8(np.clip(rgb[:, j:j+1], 0, 255)))
            face.paste(strip, (4+j, top+offset))
    # Lay the textured return behind the exact silhouette of the torch pier.
    v, u = np.indices((184, 45))
    coverage = np.clip((v-u*.25+1)*1.4, 0, 1)
    opacity = np.asarray(face.getchannel('A'))*coverage
    opacity *= np.clip(1.1-front/245, 0, 1)
    face.putalpha(Image.fromarray(np.uint8(opacity)))
    layer.alpha_composite(face, (0, 0))
    layer.alpha_composite(ImageOps.mirror(face), (195, 0))
    # Preserve the painted front moldings and their irregular profiles.
    mask = np.asarray(layer)[:, :, 3]*np.clip((edge-4)/3, 0, 1)
    layer.putalpha(Image.fromarray(np.uint8(mask)))
    layer.save(ROOT/'reveals.png')


def water(plate: Image.Image = PLATE, output: Path = ROOT/'current.png',
          falls: tuple[tuple[int, ...], ...] = WATER,
          temple: bool = False) -> None:
    """Mask flowing highlights to blue water and expanding basin rings."""
    pitch = max(224, max(f[2] for f in falls))
    step = max(374, max(f[3] for f in falls))
    sheet = Image.new('RGB', (4*pitch, 16*step))
    for n, (x, y, w, h, cx, cy) in enumerate(falls):
        rgb = np.asarray(plate.crop((x, y, x+w, y+h)), float)
        v, u = np.indices((h, w))
        mask = np.clip((rgb[:, :, 2]-rgb[:, :, 0]-7)/27, 0, 1)
        radius = np.hypot(u-cx, (v-cy)*2.8)
        length = 51 if n < 2 else 94
        if temple:
            # Retain the source silhouettes, dry masonry and lily pads.
            mask *= .72*np.clip((rgb[:, :, 2]-rgb[:, :, 1])/13, 0, 1)
            length = (66, 65, 140, 88)[n]
            if n == 2:
                # Follow the curved rock spillway from the left screen edge.
                u = u-np.interp(v, [0, 51, 105, 205, 305, cy],
                                [0, 60, 105, 135, 156, cx])
        for k in range(16):
            phase = k*np.pi/8
            streak = np.sin(v*.117-phase*2+np.sin(u*.78)+u*.27)
            fine = np.sin(v*.213-phase*3+u*.97+np.sin(v*.08))
            fall = (np.maximum(streak, 0)**3*23 +
                    np.maximum(fine, 0)**5*17)
            rings = np.maximum(np.cos(radius*15/length-phase), 0)**6
            pool = rings*40*np.clip(1.3-radius/length, 0, 1)
            wave = mask*np.where(v < cy-3, fall, pool)
            data = np.uint8(wave[:, :, None]*[.66, .92, 1.0])
            sheet.paste(Image.fromarray(data), (n*pitch, k*step))
    sheet.save(output)


if __name__ == '__main__':
    entry()
    water()
    y, x = np.indices((110, 100))
    base = np.hypot(np.maximum(abs(x-51)-27, 0),
                    np.maximum(abs(y-59)-33, 0))
    shade = Image.new('RGBA', (100, 110), (14, 9, 11))
    shade.putalpha(Image.fromarray(np.uint8(161*np.exp(-base/7.3))))
    shade.save(ROOT/'contact.png')
