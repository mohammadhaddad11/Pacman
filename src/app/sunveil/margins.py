"""Build the outer masonry from unoccupied parts of each painted court."""
import pygame

Box = tuple[int, int, int, int]


def extend(screen: pygame.Surface, area: pygame.Rect,
           plate: pygame.Surface, moon: bool) -> pygame.Surface:
    """Continue paving, cornices and pier heads at the playfield scale."""
    result = pygame.Surface(screen.get_size()).convert()
    scale = area.width / plate.get_width()

    def piece(box: Box) -> pygame.Surface:
        """Sample a clean region at the same pitch as the backdrop."""
        return pygame.transform.smoothscale(
            plate.subsurface(box), (round(box[2]*scale), round(box[3]*scale)))

    def course(tile: pygame.Surface, y: int) -> None:
        """Lay a full-width row of matching stone."""
        for x in range(0, result.get_width(), tile.get_width()):
            result.blit(tile, (x, y))

    stone = piece((250, 300, 1200, 336))
    for y in range(0, result.get_height(), stone.get_height()):
        course(stone, y)
    result.fill((184, 184, 184), special_flags=pygame.BLEND_RGB_MULT)
    ledge = piece((470, 782, 190, 26) if moon else (441, 779, 114, 31))
    course(ledge, area.top-ledge.get_height())
    course(ledge, area.bottom)
    cap = piece((704, 779, 72, 37) if moon else (372, 778, 57, 38))
    pillars = ((188, 622, 785, 1040, 1204, 1637) if moon else
               (184, 789, 1037, 1643))
    for center in pillars:
        x = area.x+round(center*scale)-cap.get_width()//2
        result.blit(cap, (x, area.top-cap.get_height()))
    result.fill((174, 174, 174), (0, 0, result.get_width(), area.top),
                pygame.BLEND_RGB_MULT)
    return result
