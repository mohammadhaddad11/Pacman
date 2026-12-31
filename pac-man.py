"""Launch Relic Run with exactly one JSON configuration path."""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from core.config import load  # noqa: E402


def warning(message: str) -> None:
    """Send a player-facing diagnostic to the console."""
    print(message, file=sys.stderr)


def main(args: list[str]) -> int:
    """Validate invocation and show a clear error for recoverable failures."""
    if len(args) != 1:
        warning("Usage: python3 pac-man.py config.json")
        return 2
    try:
        config = load(Path(args[0]), warning)
    except (OSError, ValueError, RecursionError) as error:
        warning(f"Could not load configuration: {error}")
        return 2
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    try:
        import pygame
        from app.application import Application
    except ImportError as error:
        warning(f"Install the project dependencies in your venv: {error}")
        return 1
    try:
        Application(config, warning).run()
    except (OSError, ValueError, pygame.error) as error:
        warning(f"Could not run Relic Run: {error}")
        return 1
    finally:
        pygame.display.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
