"""Register the entire painted southern panorama on the HD backdrop offline."""
from pathlib import Path

import pygame

ROOT = Path(__file__).parent


def bake() -> None:
    """Fit the back edge of the facade to the final maze row."""
    source = pygame.image.load(ROOT/'south-final.png')
    assert source.get_size() == (2172, 724)
    # One viewport, from the upper pavement joint through the foundations.
    south = pygame.transform.smoothscale(
        source.subsurface((0, 190, 2172, 295)), (1364, 184))
    pygame.image.save(south, ROOT/'south.png')
    old = pygame.image.load(ROOT/'threshold.png')
    plate = pygame.Surface(old.get_size(), pygame.SRCALPHA)
    for rect in ((0, 0, 1920, 794), (0, 794, 287, 184), (1651, 794, 269, 184)):
        plate.blit(old, rect[:2], rect)
    plate.blit(south, (287, 794))
    pygame.image.save(plate, ROOT/'south-court.png')


if __name__ == '__main__':
    bake()
