"""Compare ashlar renders with original reference pixels at both scales."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont


def compare(out: Path, scale: int) -> None:
    """Pair each view with its reference without resizing game pixels."""
    refs = out.parent.parent
    images = [Image.open(out/'Annotation.png'),
              Image.open(refs/'6.png').crop((34, 20, 665, 211)),
              Image.open(refs/'pac1.png').crop((925, 210, 1240, 455))]
    labels = ('Annotated construction', 'Reference sheet 6', 'Moss Court')
    names = ('Corner pair', 'Straight', 'Corner')
    suffix = '-5x' if scale == 5 else ''
    left = 710
    canvas = Image.new('RGB', (left+412*scale+40, sum(
        max(im.height, h*scale)+55 for im, h in zip(images, (138, 138, 256))
    )), (43, 40, 36))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype('segoeui.ttf', 18)
    y = 0
    for name, label, ref in zip(names, labels, images):
        art = Image.open(out/(name+suffix+'.png'))
        height = 256 if name == 'Corner' else 138
        assert art.size == (412*scale, height*scale)
        assert art.getchannel('A').getextrema() == (0, 255)
        h = max(ref.height, art.height)
        for x, title, im in ((20, label, ref),
                             (left, f'{name}  /  {scale}x', art)):
            draw.text((x, y+7), title, font=font, fill='#ede5d8')
            canvas.paste(im, (x, y+36+(h-im.height)//2), im.convert('RGBA'))
        y += h+55
    canvas.save(out/f'Comparison-{scale}x.png')


if __name__ == '__main__':
    for factor in (1, 5):
        compare(Path(sys.argv[1]), factor)
