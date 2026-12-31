"""Lay out full-size review renders beside the supplied reference crops."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

LABELS = ('Dressed limestone', 'Fractured fieldstone', 'Moss-grown ashlar')
CROPS = ((57, 44, 657, 236), (51, 154, 625, 235),
         (34, 20, 665, 211))


def panel(path: Path, labels: list[str], images: list[Image.Image],
          cols: int) -> None:
    """Compose at source pixel size on a neutral background."""
    gap, title = 20, 34
    w = max(im.width for im in images)+2*gap
    h = max(im.height for im in images)+title+gap
    rows = (len(images)+cols-1)//cols
    result = Image.new('RGB', (cols*w, rows*h), (48, 45, 40))
    draw = ImageDraw.Draw(result)
    font = ImageFont.truetype('segoeui.ttf', 18)
    for i, (label, im) in enumerate(zip(labels, images)):
        x, y = (i % cols)*w+gap, (i//cols)*h
        draw.text((x, y+6), label, fill=(240, 234, 222), font=font)
        result.paste(im, (x, y+title), im)
    result.save(path)


def main() -> None:
    """Create native, full-resolution and compact reference comparisons."""
    output = Path(sys.argv[1])
    refs = output.parent
    hi: list[Image.Image] = []
    reference = []
    for i, file in enumerate(('3', '5', '6')):
        crop = Image.open(refs/f'{file}.png').convert('RGBA').crop(CROPS[i])
        if file == '5':
            crop = Image.open(refs/'5.png').convert('RGBA').crop(
                (44, 52, 631, 238))
        reference.append(crop)
        im = Image.open(output/f'{i+1:02d}-high.png').convert('RGBA')
        assert im.size == (2060, 690)
        hi.append(im)
        panel(output/f'{i+1:02d}-high-comparison.png',
              [f'Reference sheet {file} · original crop', LABELS[i]],
              [crop, im], 1)
    native = [Image.open(output/f'{i:02d}-native.png').convert('RGBA')
              for i in range(1, 4)]
    assert all(im.size == (412, 138) for im in native)
    ref = Image.open(refs/'2.png').convert('RGBA')
    panel(output/'Native scale comparison.png',
          ['Supplied sheet 2 · 1:1 pixels', *LABELS], [ref, *native], 2)
    for im in hi:
        im.thumbnail((630, 220), Image.Resampling.LANCZOS)
    comparisons = [item for pair in zip(reference, hi) for item in pair]
    text = [item for i, label in enumerate(LABELS)
            for item in (f'Reference sheet {(3, 5, 6)[i]}', label)]
    panel(output/'Reference comparison.png', text, comparisons, 2)


if __name__ == '__main__':
    main()
