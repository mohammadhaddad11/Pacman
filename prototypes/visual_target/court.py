"""Run the isolated Moss Court Pygame CE visual target."""
import argparse
import json
import math
from dataclasses import dataclass, replace
from time import monotonic, sleep

import pygame

from layout import HERE, KIT, SIZE, clear, project


@dataclass(frozen=True)
class Pose:
    """Foot position, facing column and walking phase."""

    x: float = 1.65
    y: float = 4.23
    facing: int = 2
    phase: float = 0


def move(p: Pose, dx: float, dy: float, dt: float) -> Pose:
    """Advance the foot using the same collision path for keys and capture."""
    length = math.hypot(dx, dy)
    if not length:
        return replace(p, phase=0)
    step = 1.9 * min(.05, dt) / length
    x = p.x + dx*step if clear(p.x+dx*step, p.y) else p.x
    y = p.y + dy*step if clear(x, p.y+dy*step) else p.y
    facing = (2 if dx > 0 else 1) if dx else (0 if dy > 0 else 3)
    return Pose(x, y, facing, p.phase + 4*math.hypot(x-p.x, y-p.y))


class Court:
    """Present pre-baked bitmaps in ascending ground depth."""

    def __init__(self, original: bool = False,
                 walls_only: bool = False) -> None:
        """Load layers once and cache their screen anchors."""
        self.screen = pygame.display.set_mode(SIZE)
        pygame.display.set_caption("Moss Court")
        self.art = {f.stem: pygame.image.load(f).convert_alpha()
                    for f in KIT.glob("*.png")}
        walls = HERE / "replacement"
        self.directory = KIT if original else walls
        if not original and not walls_only:
            self.directory = HERE / "scenery"
        self.layers = json.loads(
            (self.directory / "layers.json").read_text("utf-8"))
        if not original:
            for key in {"ground"} | {row[1] for row in self.layers}:
                path = self.directory / (key+".png")
                if not path.is_file():
                    path = walls / (key+".png")
                if path.is_file():
                    self.art[key] = pygame.image.load(path).convert_alpha()

    def sprite(self, name: str, x: int, foot: int) -> None:
        """Place a sprite on its bottom-center anchor."""
        im = self.art[name]
        self.screen.blit(im, (x-im.get_width()//2, foot-im.get_height()))

    def actor(self, p: Pose) -> None:
        """Render the contact patch and directional pose at one foot anchor."""
        x, y = project(p.x, p.y)
        self.sprite("sole", x, y+11)
        self.sprite(f"hero{p.facing}{int(p.phase) % 2}", x, y)

    def render(self, p: Pose) -> None:
        """Insert the moving actor into the static depth order."""
        self.screen.blit(self.art["ground"], (0, 0))
        drawn = False
        for depth, key, x, y in self.layers:
            if not drawn and p.y < depth:
                self.actor(p)
                drawn = True
            self.sprite(key, x, y)
        if not drawn:
            self.actor(p)
        self.screen.blit(self.art["grade"], (0, 0))
        self.screen.blit(self.art["hud"], (0, 0))
        pygame.display.flip()


def capture(court: Court) -> None:
    """Record live game frames on a repeatable path around the center wall."""
    import imageio_ffmpeg

    output = HERE if court.directory == KIT else court.directory
    pygame.image.save(court.screen, output / "moss-court.png")
    writer = imageio_ffmpeg.write_frames(
        str(output / "occlusion.mp4"), SIZE, fps=30, codec="libx264",
        quality=8, macro_block_size=1, output_params=["-movflags", "faststart"]
    )
    writer.send(None)
    pose = Pose(1.5, 3.20)
    try:
        for dx, dy, frames in ((1, 0, 43), (0, 0, 14), (1, 0, 12),
                               (0, 1, 11), (0, 0, 15), (0, 0, 6),
                               (-1, 0, 48), (0, 0, 16)):
            for _ in range(frames):
                pygame.event.pump()
                pose = move(pose, dx, dy, 1/30)
                court.render(pose)
                writer.send(pygame.image.tobytes(court.screen, "RGB"))
    finally:
        writer.close()


def main() -> None:
    """Open the interactive prototype or export its review evidence."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--capture", action="store_true")
    versions = parser.add_mutually_exclusive_group()
    versions.add_argument("--original", action="store_true")
    versions.add_argument("--walls-only", action="store_true")
    args = parser.parse_args()
    pygame.display.init()
    try:
        court = Court(args.original, args.walls_only)
        pose = Pose()
        court.render(pose)
        if args.capture:
            capture(court)
            return
        last = monotonic()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                if (event.type == pygame.KEYDOWN
                        and event.key == pygame.K_ESCAPE):
                    return
            keys = pygame.key.get_pressed()
            dx = int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - int(
                keys[pygame.K_LEFT] or keys[pygame.K_a])
            dy = int(keys[pygame.K_DOWN] or keys[pygame.K_s]) - int(
                keys[pygame.K_UP] or keys[pygame.K_w])
            now = monotonic()
            pose = move(pose, dx, dy, now-last)
            last = now
            court.render(pose)
            sleep(max(0., 1/60 - (monotonic()-now)))
    finally:
        pygame.display.quit()


if __name__ == "__main__":
    main()
