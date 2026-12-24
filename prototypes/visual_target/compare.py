"""Check wall continuity and export a matched lossless Pygame comparison."""
from PIL import Image, ImageChops, ImageDraw, ImageFont
import pygame

from court import Court, Pose
from layout import CH, CW, H, HERE, SIZE, V, project


def verify_walls(court: Court) -> None:
    """Sample the visible cap across every segment and centerline socket."""
    coverage = Image.new("L", SIZE)
    for _, key, x, y in court.layers:
        if key not in ("NE", "NW", "SE", "SW") and not key.startswith(
                ("east_", "south_")):
            continue
        alpha = Image.open(HERE / "replacement" / (key+".png")).getchannel("A")
        left = x-alpha.width//2
        coverage.paste(255, (left, y-alpha.height, left+alpha.width, y), alpha)
    for horizontal, segments in ((True, H), (False, V)):
        for x, y in segments:
            px, py = project(x, y)
            box = ((px, py-50, px+CW, py-33) if horizontal else
                   (px-16, py-42, px+17, py-42+CH))
            sample = coverage.crop(box)
            gaps = sample.point(lambda a: 255 if a < 128 else 0)
            assert not gaps.getbbox(), (x, y, gaps.getbbox())


def main() -> None:
    """Verify the historical rendering, then use the identical frozen pose."""
    pygame.display.init()
    try:
        board = Image.new("RGB", (2*SIZE[0], SIZE[1]+46), "#171d20")
        pen = ImageDraw.Draw(board)
        font = ImageFont.truetype("arial.ttf", 22)
        pose = Pose()
        for i, original in enumerate((True, False)):
            court = Court(original, walls_only=True)
            if not original:
                verify_walls(court)
            court.render(pose)
            data = pygame.image.tobytes(court.screen, "RGB")
            frame = Image.frombytes("RGB", SIZE, data)
            if original:
                old = Image.open(HERE / "moss-court.png").convert("RGB")
                assert ImageChops.difference(frame, old).getbbox() is None
            else:
                frame.save(court.directory / "moss-court.png")
            board.paste(frame, (i*SIZE[0], 46))
            pen.text((i*SIZE[0]+31, 10), ("Before", "After")[i],
                     font=font, fill="white")
        board.save(HERE / "comparison.png")
    finally:
        pygame.display.quit()


if __name__ == "__main__":
    main()
