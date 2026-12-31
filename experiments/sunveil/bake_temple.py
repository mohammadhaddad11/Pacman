"""Bake the supplied empty court and material variants for HD Sunveil."""
import numpy as np
from PIL import Image

from experiments.sunveil.bake_light import water
from app.sunveil.court import ROOT

STUDY = ROOT.parents[1]/"experiments/sunveil"
from app.sunveil.temple import CASCADES, TempleCourt


def bake() -> None:
    """Register the artwork behind the HUD and mask reflections."""
    source = ROOT.parents[1]/'experiments/source_assets/lvl1/desired output blocks/back.png'
    plate = Image.open(source).convert('RGB').resize(
        (1920, 1080), Image.Resampling.LANCZOS).crop((0, 68, 1920, 1046))
    plate.save(ROOT/'temple.png')
    bake_water(plate)

    # Fit the contact shadow to the shorter face.
    sy, sx = np.indices((110, 100))
    dist = np.hypot(np.maximum(abs(sx-51)-26, 0),
                    np.maximum(abs(sy-58)-27, 0))
    shade = Image.new('RGBA', (100, 110), (19, 10, 9))
    shade.putalpha(Image.fromarray(np.uint8(144*np.exp(-dist/6.2))))
    shade.save(TempleCourt.shade_file)

    bake_stone()


def bake_water(plate: Image.Image) -> None:
    """Align LitCourt ripples to the four impact points in the HD plate."""
    hits = ((387, 208), (1530, 206), (161, 866), (1789, 858))
    falls = tuple((*rect, x-rect[0], y-rect[1])
                  for rect, (x, y) in zip(CASCADES, hits))
    water(plate, TempleCourt.flow_file, falls, temple=True)


def bake_stone() -> None:
    """Register wall-only samples from the supplied 1672x941 target."""
    samples = Image.open(STUDY/'stone-samples.png')
    page = Image.open(ROOT/'page.png').convert('RGBA')
    data = np.array(page)

    def patch(row: int, index: int, height: int) -> Image.Image:
        """Select one intact cap or recessed face, preserving baked light."""
        x, y = 51*index, 32*row
        w, h = ((51, 31), (51, 31), (51, 31), (51, 30),
                (49, 27), (51, 30))[row]
        return samples.crop((x, y, x+w, y+h)).resize(
            (62, height), Image.Resampling.LANCZOS)

    # Undo the game's ambient multiplication for already-lit samples.
    restore = [min(255, round(i*255/245)) for i in range(256)]
    for n in range(42):
        for mask in range(18):
            h = 43 if mask == 16 else 31 if mask == 17 else 37
            u, v = n*62, mask*70
            block = data[v:v+70, u:u+62]
            through = mask >= 16 or mask & 4
            if n in (15, 17, 19):
                row, index = 5, n % 5
            elif through:
                row = int(mask >= 16 or bool(mask & 1))
                index = (n*3+mask) % 8
            else:
                row = 2 if mask == 1 else 3
                index = (n*5+mask) % 8
            crown = patch(row, index, h).point(restore*3)
            # Keep the existing paired trailing foliage across stone joints.
            src = block[:h, :, :3].astype(float)
            r, g, b = src.transpose(2, 0, 1)
            foliage = np.clip((2*g-r-b-12)/20, 0, 1)
            if row == 5:
                foliage.fill(0)
            rgb = np.asarray(crown, float)
            block[:h, :, :3] = rgb+(src-rgb)*foliage[:, :, None]
            if not through:
                face = Image.fromarray(block[37:]).resize(
                    (62, 25), Image.Resampling.LANCZOS)
                block[37:62] = np.asarray(face)
                face_rgb = patch(4, (n*3+mask) % 8, 25).point(restore*3)
                src = block[37:62, :, :3].astype(float)
                r, g, b = src.transpose(2, 0, 1)
                foliage = np.clip((2*g-r-b-12)/20, 0, 1)
                rgb = np.asarray(face_rgb, float)
                block[37:62, :, :3] = rgb+(src-rgb)*foliage[:, :, None]
                block[62:] = 0
    Image.fromarray(data).save(TempleCourt.page_file)


if __name__ == '__main__':
    bake()
