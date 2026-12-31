"""Save review crops without changing any gameplay pixels."""
from pathlib import Path

from PIL import Image

for path in Path('artifacts/screenshots/sunveil').glob('sunveil-*.png'):
    frame = Image.open(path)
    frame.crop((240, 300, 1680, 900)).save(path.with_name('crop-'+path.name))
    frame.thumbnail((1056, 594))
    frame.save(path.with_name('small-'+path.name))
