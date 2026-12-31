"""Validate, save and describe keyboard review controls."""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Callable

import pygame

from core.engine import Cheat
from core.maze import Direction

DEFAULT_KEY = pygame.K_F3
MOVE = {pygame.K_UP: Direction.UP, pygame.K_w: Direction.UP,
        pygame.K_RIGHT: Direction.RIGHT, pygame.K_d: Direction.RIGHT,
        pygame.K_DOWN: Direction.DOWN, pygame.K_s: Direction.DOWN,
        pygame.K_LEFT: Direction.LEFT, pygame.K_a: Direction.LEFT}
DIGITS = (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5,
          pygame.K_6, pygame.K_7, pygame.K_8, pygame.K_9, pygame.K_0)
KEYPAD = (pygame.K_KP1, pygame.K_KP2, pygame.K_KP3, pygame.K_KP4,
          pygame.K_KP5, pygame.K_KP6, pygame.K_KP7, pygame.K_KP8,
          pygame.K_KP9, pygame.K_KP0)
SELECT_LEVEL = {pygame.K_9, pygame.K_KP9}
COMMANDS = (Cheat.SAFE, Cheat.SKIP, Cheat.FREEZE, Cheat.LIFE, Cheat.SPEED,
            Cheat.POWER, Cheat.TIMER, Cheat.RESTART, None, Cheat.RESET)
SHORTCUTS = dict(zip(DIGITS + KEYPAD, COMMANDS * 2))
SHORTCUT_NUMBER = {key: number for keys in (DIGITS, KEYPAD)
                   for number, key in zip((*range(1, 10), 0), keys)}
RESERVED = {*MOVE, *SHORTCUTS, pygame.K_ESCAPE, pygame.K_p,
            pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_BACKSPACE,
            pygame.K_F5, pygame.K_F8, pygame.K_F11}
AVAILABLE = {*range(pygame.K_a, pygame.K_z + 1),
             *range(pygame.K_F1, pygame.K_F12 + 1)} - RESERVED


def key_label(key: int) -> str:
    """Return a user-facing key name."""
    return pygame.key.name(key).upper()


def binding_error(key: int) -> str:
    """Explain why the selected key cannot be bound."""
    if key in RESERVED:
        return f"{key_label(key)} is already used by game controls."
    if key not in AVAILABLE:
        return "Choose an unused letter or a function key from F1 to F12."
    return ""


def load_key(path: Path, warn: Callable[[str], None]) -> int:
    """Restore a valid activation key or use the default."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        key = value.get("cheat_mode_key") if isinstance(value, dict) else None
        if type(key) is int and key in AVAILABLE:
            return key
        raise ValueError("invalid Cheat Mode key")
    except FileNotFoundError:
        pass
    except (OSError, ValueError, RecursionError) as error:
        warn(f"Could not load keybindings: {error}")
    return DEFAULT_KEY


def save_key(path: Path, key: int) -> None:
    """Replace the saved binding after the full write succeeds."""
    scratch = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", delete=False,
                                dir=path.parent) as stream:
            scratch = Path(stream.name)
            json.dump({"cheat_mode_key": key}, stream)
            stream.write("\n")
        scratch.replace(path)
    finally:
        if scratch is not None:
            scratch.unlink(missing_ok=True)
