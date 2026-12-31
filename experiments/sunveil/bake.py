"""Build the Sunveil wall page offline from the original painted master."""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
ART = Image.open(ROOT/'original.png').convert('RGB')
GARDEN = Image.open(ROOT/'garden.png').convert('RGB')
PLAIN = Image.open(ROOT/'plain.png').convert('RGB')
CUTS = (187, 357, 525, 690, 855, 1021, 1189, 1352)
SIZE = 62, 37
HEIGHT = 70
TOP = Image.open(ROOT/'crowns.png').convert('RGB')
JOINTS = (0, 185, 356, 517, 685, 845, 1024)


def stone(index: int, mask: int) -> Image.Image:
    """Rectify a cap and its front, retaining the painted drip edge."""
    band, slot = divmod(index % 21, 7)
    y = (128, 422, 719)[band]
    left, right = CUTS[slot:slot+2]
    decorated = index in (7, 8, 12, 13, 15, 17, 19)
    master = GARDEN if index >= 21 else ART if decorated else PLAIN
    if master is PLAIN:
        y = 128
    image = master.crop((left, y, right, y+209))
    tile = Image.new('RGB', (62, HEIGHT))
    for lo, hi, v, end in ((0, 68, 0, 37), (68, 209, 37, HEIGHT)):
        crop = image.crop((0, lo, image.width, hi))
        tile.paste(crop.resize((62, end-v), Image.Resampling.LANCZOS), (0, v))
    src = np.asarray(tile, dtype=float)
    # Keep crown, overhang and return distinct. Use complete overhead faces
    # on through courses so front lips never appear inside the paving.
    if not decorated and index < 28:
        row, col = divmod((index*7+mask*5) % 24, 4)
        face = TOP.crop((384*col, JOINTS[row], 384*col+384, JOINTS[row+1]))
        cap = np.asarray(face.resize(SIZE, Image.Resampling.LANCZOS))
        if mask & 4:
            src[:37] = cap
        else:
            # Match the natural roll at the front of the same coping stone.
            blend = np.clip((35-np.arange(37))/14, 0, 1)[:, None, None]
            blend *= .59 if index < 21 else .11
            src[:37] += (cap-src[:37])*blend
    # Discard chroma spill at the cutout edge.
    for line in range(4, -1, -1):
        red, green, blue = src[line].T
        bad = (blue > green+14) & (red > green+14)
        src[line, bad] = src[line+1, bad]
    if master is PLAIN:
        bed = GARDEN.crop((left, 128, right, 337))
        crown = bed.crop((0, 0, bed.width, 68)).resize(
            SIZE, Image.Resampling.LANCZOS)
        if not mask & 4:
            profile = np.linspace(.28, .75, 37)[:, None, None]
            src[:37] += (np.asarray(crown)-src[:37])*profile
        elif index in (0, 4, 6):
            src[:37] += (np.asarray(crown)-src[:37])*.44
        src[37:] = np.asarray(bed.crop((0, 68, bed.width, 209)).resize(
            (62, HEIGHT-37), Image.Resampling.LANCZOS))*1.19
    if index in (15, 17, 19):
        face = GARDEN.crop((left, 196, right, 337)).resize(
            (62, HEIGHT-37), Image.Resampling.LANCZOS)
        src[37:] = np.asarray(face)*1.2
    if master is ART:
        src[:37] *= .91
    if master is GARDEN:
        src[37:] *= 1.19
    src[:37] *= .94
    if mask & 4:
        src = src[:37]
    h, w = src.shape[:2]
    j, i = np.indices((h, w))
    # Profile only the exposed sides. Interior joins always cover their pitch.
    l, r, t, b = i+0., 61.-i, j+0., h-1.-j
    rng = np.random.default_rng(415+index)
    for side, bit, coord in ((l, 8, j), (r, 2, j), (t, 1, i), (b, 4, i)):
        if mask & bit:
            side.fill(50.)
        else:
            side += np.interp(coord, np.linspace(0, coord.max(), 18),
                              rng.uniform(-.63, .63, 18))
    dx = np.minimum(l, r)
    dy = np.minimum(t, b)
    inset = np.clip((j-45)/4, 0, 1)*1.7
    margin = np.minimum(np.minimum(dx-inset, dy), .72*(dx+dy-4.1))
    alpha = np.clip((margin+.25)*255, 0, 255)
    warm = np.exp(-abs(l-1.7-inset)/1.2)*.32 + np.exp(-abs(t-1.5)/1.3)*.23
    falloff = 1-.36*np.exp(-abs(r-inset)/3)-.56*np.exp(-abs(b)/4)
    if mask & 4:
        falloff *= 1-.24*np.exp(-r/8)-.09*np.exp(-l/5)
        warm += .35*np.exp(-abs(l-2.4)/1.6)
    src = src*falloff[:, :, None]+warm[:, :, None]*[135, 93, 43]
    # Deepen occlusion in the narrow reveal under the coping.
    if h > 37:
        src[37:] *= (1-.19*np.exp(-abs(j[37:]-48)/3))[:, :, None]
    return Image.fromarray(np.uint8(np.clip(np.dstack((src, alpha)), 0, 255)))


def bake() -> None:
    """Build all possible connection profiles and reusable contact shadows."""
    page = Image.new('RGBA', (62*42, HEIGHT*18))
    for n in range(42):
        for mask in range(16):
            page.paste(stone(n, mask), (62*n, HEIGHT*mask))
        connection = stone(n, 5).resize((62, 43), Image.Resampling.LANCZOS)
        page.paste(connection, (62*n, HEIGHT*16))
        foot = stone(n, 5).resize((62, 31), Image.Resampling.LANCZOS)
        page.paste(foot, (62*n, HEIGHT*17))
    page.save(ROOT/'page.png')
    y, x = np.indices((110, 100))
    distance = np.hypot(np.maximum(abs(x-51)-26, 0),
                        np.maximum(abs(y-58)-32, 0))
    alpha = np.uint8(141*np.exp(-distance/7.8))
    shade = Image.new('RGBA', (100, 110), (17, 9, 17, 0))
    shade.putalpha(Image.fromarray(alpha))
    shade.save(ROOT/'shade.png')


if __name__ == '__main__':
    bake()
