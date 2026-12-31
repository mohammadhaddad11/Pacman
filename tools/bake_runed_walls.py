"""Extract the supplied wall artwork for isolated studies."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SPRITES = ROOT/"experiments/visual_target/aged_walls"
SOURCE = ROOT/"experiments/source_assets/lvl1/wall test2.png"

# Approximate silhouettes constrain color segmentation around the stone edges.
OUTLINES = {
    "east-west": [(99, 189), (101, 145), (114, 132), (204, 131),
                  (224, 138), (241, 131), (331, 131), (348, 139),
                  (366, 132), (459, 131), (473, 142), (476, 187),
                  (470, 261), (459, 277), (118, 278), (106, 270)],
    "north-south": [(712, 250), (712, 57), (722, 39), (734, 32),
                    (805, 33), (820, 46), (825, 68), (825, 250),
                    (820, 313), (811, 326), (728, 327), (717, 318)],
    "north-east": [(1107, 251), (1107, 59), (1115, 42), (1131, 32),
                   (1193, 33), (1207, 44), (1212, 64), (1212, 171),
                   (1290, 171), (1305, 176), (1324, 170), (1405, 170),
                   (1419, 180), (1424, 198), (1420, 302), (1410, 317),
                   (1129, 318), (1116, 308)],
    "north-west": [(105, 606), (106, 566), (116, 548), (129, 541),
                   (202, 540), (223, 549), (239, 542), (296, 541),
                   (297, 423), (307, 407), (322, 401), (391, 401),
                   (404, 411), (409, 429), (408, 608), (405, 673),
                   (395, 687), (122, 688), (111, 678)],
    "tee": [(582, 607), (582, 562), (593, 545), (608, 541), (691, 541),
            (710, 547), (714, 425), (725, 408), (740, 401), (803, 401),
            (818, 410), (826, 430), (826, 547), (841, 541), (939, 541),
            (952, 552), (957, 570), (955, 609), (951, 674), (940, 688),
            (602, 688), (587, 676)],
    "end-cap": [(1204, 591), (1205, 542), (1214, 526), (1231, 517),
                (1318, 517), (1333, 528), (1341, 549), (1340, 594),
                (1337, 675), (1326, 688), (1219, 688), (1211, 675)],
}


def extract() -> None:
    """Use seeded GrabCut on the opaque sheet, retaining original RGB."""
    import cv2
    import numpy as np

    image = Image.open(SOURCE).convert("RGB")
    SPRITES.mkdir(parents=True, exist_ok=True)
    offsets = {}
    cv2.setRNGSeed(42)
    for name, outline in OUTLINES.items():
        mask = Image.new("L", image.size)
        ImageDraw.Draw(mask).polygon(outline, fill=255)
        box = mask.filter(ImageFilter.MaxFilter(25)).getbbox()
        assert box
        rgb = image.crop(box)
        rough = np.asarray(mask.crop(box))
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))
        labels = np.full(rough.shape, cv2.GC_BGD, dtype=np.uint8)
        labels[cv2.dilate(rough, kernel) > 0] = cv2.GC_PR_BGD
        labels[rough > 0] = cv2.GC_PR_FGD
        labels[cv2.erode(rough, kernel) > 0] = cv2.GC_FGD
        cv2.grabCut(np.asarray(rgb), labels, None, None, None, 5,
                    cv2.GC_INIT_WITH_MASK)
        alpha = Image.fromarray(((labels % 2)*255).astype("uint8"))
        alpha = alpha.filter(ImageFilter.MedianFilter(3))
        alpha = alpha.filter(ImageFilter.GaussianBlur(.45))
        rgb.putalpha(alpha)
        trim = alpha.getbbox()
        assert trim
        rgb.crop(trim).save(SPRITES/f"{name}.png")
        offsets[name] = [box[0]+trim[0], box[1]+trim[1]]
    (SPRITES/"registration.json").write_text(json.dumps(offsets, indent=2))


if __name__ == "__main__":
    extract()
