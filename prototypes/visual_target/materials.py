"""Bake staggered flagstones and small rooted plants for the court."""
import math
import random

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from layout import CH, CW, OX, OY, SIZE


def paving(material: Image.Image) -> Image.Image:
    """Weather individual flagstones over a bounded mortar bed."""
    r = random.Random(204)
    width, height = 7*CW, 7*CH
    bed = Image.new("RGB", (width, height), "#403e39")
    height_map = Image.new("L", (width, height), 82)
    relief = ImageDraw.Draw(height_map)
    grain = ImageOps.grayscale(material).resize((127, 99))
    for row in range(28):
        y = row*23
        x = -r.randint(4, 43)
        while x < width:
            w = r.randint(29, 59)
            nick = r.randint(2, 6)
            pts = [(x+2, y+3), (x+nick, y+1), (x+w-5, y+1),
                   (x+w-1, y+4), (x+w-2, y+19), (x+w-6, y+22),
                   (x+4, y+21), (x+1, y+17)]
            v = r.randint(84, 112)
            tint = r.randint(-5, 6)
            stone = ImageOps.colorize(
                grain, (v-21+tint, v-22, v-20-tint),
                (v+27+tint, v+22, v+18-tint))
            tile = ImageDraw.Draw(bed)
            mask = Image.new("L", (w, 23))
            ImageDraw.Draw(mask).polygon([(a-x, b-y) for a, b in pts],
                                         fill=255)
            a, b = r.randrange(60), r.randrange(65)
            bed.paste(stone.crop((a, b, a+w, b+23)), (x, y), mask)
            relief.line(pts[:4], fill=113)
            relief.line(pts[4:7], fill=62)
            if r.random() < .18:
                path = [(x+w//3, y+1), (x+w//3+4, y+6),
                        (x+w//3+2, y+10), (x+w//3+6, y+12)]
                tile.line(path, fill=(v-19, v-21, v-24))
            if r.random() < .24:
                for _ in range(r.randrange(9, 37)):
                    mx, my = x+r.gauss(3, 5), y+r.gauss(18, 3)
                    tile.ellipse((mx, my, mx+1, my+1),
                                 fill=r.choice(("#48513b", "#5b6249")))
            x += w
    bed = Image.blend(bed, height_map.convert("RGB"), .12)
    noise = Image.new("L", (27, 18))
    noise.putdata([r.randint(55, 229) for _ in range(27*18)])
    var = noise.resize(bed.size, Image.Resampling.BICUBIC)
    bed = Image.composite(bed, ImageEnhance.Brightness(bed).enhance(.72), var)
    floor = Image.new("RGB", SIZE, "#171d20")
    floor.paste(bed, (OX, OY))
    return floor


def planting(seed: int) -> Image.Image:
    """Paint a small cluster of overlapping lanceolate leaves and florets."""
    r = random.Random(seed)
    im = Image.new("RGBA", (200, 160))
    d = ImageDraw.Draw(im)
    d.ellipse((19, 107, 178, 151), fill=(18, 25, 20, 104))
    im = im.filter(ImageFilter.GaussianBlur(7))
    d = ImageDraw.Draw(im)
    for j in range(36):
        ang = j*2.4
        length = r.uniform(29, 83)*(1-.009*j)
        ox, oy = 100+r.gauss(0, 9), 118+r.gauss(0, 5)
        dx = math.cos(ang)*length
        dy = math.sin(ang)*length*.52-r.uniform(15, 42)
        k = r.uniform(.10, .20)
        tip = ox+dx, oy+dy
        left = ox+.52*dx-dy*k, oy+.52*dy+dx*k-6
        right = ox+.54*dx+dy*k, oy+.54*dy-dx*k-5
        mid = ox+.56*dx, oy+.56*dy-8
        v = r.randint(0, 21) + j//2
        d.polygon([(ox, oy), left, tip, mid], fill=(55+v, 72+v, 39+v//2))
        d.polygon([(ox, oy), mid, tip, right], fill=(36+v, 55+v, 32+v//2))
        d.line([mid, tip], fill=(80+v, 94+v, 49+v//2))
    for _ in range(5):
        x, y = r.randint(52, 138), r.randint(55, 99)
        for i in range(5):
            a = i*math.tau/5
            px, py = x+4*math.cos(a), y+3*math.sin(a)
            d.ellipse((px-3, py-3, px+3, py+3), fill="#d9d2a9")
        d.ellipse((x-2, y-2, x+2, y+2), fill="#c3954b")
    return im.resize((92, 74), Image.Resampling.LANCZOS)
