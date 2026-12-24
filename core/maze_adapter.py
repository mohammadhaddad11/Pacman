"""Adapt the assigned package and provide an explicit static preview."""
from importlib import import_module
from typing import Protocol

from core.config import Level
from core.maze import Maze, MazeError


class MazeSource(Protocol):
    """Supply a maze for the specified dimensions and seed."""

    def make(self, level: Level, seed: int | None) -> Maze:
        """Return validated walls with the requested geometry."""
        ...


class ExternalMaze:
    """Read the installed A-Maze-ing package through its public interface."""

    def __init__(self) -> None:
        """Load the dependency or provide a peer-review diagnostic."""
        try:
            self.package = import_module("mazegenerator")
        except ImportError as error:
            raise MazeError(
                f"Cannot import the assigned mazegenerator package: {error}. "
                "Install the mazegenerator wheel (see README), "
                "or launch preview.json for fixture mode."
            ) from error

    def make(self, level: Level, seed: int | None) -> Maze:
        """Generate a braided maze and validate its returned masks."""
        # The provider treats zero as unseeded. Reserve a positive seed
        # outside the configurable range so configured zero is repeatable.
        if seed is None:
            seed = 0
        elif seed == 0:
            seed = 2**63
        try:
            generator = self.package.MazeGenerator(
                size=(level.width, level.height),
                perfect=False,
                entry_cell=(0, 0),
                exit_cell=(level.width - 1, level.height - 1),
                seed=seed,
            )
            return Maze.create(generator.maze, level.width, level.height)
        except (ValueError, TypeError, AttributeError,
                RuntimeError, IndexError) as error:
            raise MazeError(
                f"A-Maze-ing failed for {level.width}x{level.height}: {error}"
            ) from error


# Handcrafted reciprocal masks. Kept independent of randomness and the wheel.
FIXTURE = (
    "911555113",
    "828111282",
    "828444282",
    "a8011102a",
    "828444282",
    "8283b9282",
    "c44444446",
)


class FixtureMaze:
    """Serve one static 9 by 7 board for development and testing."""

    def make(self, level: Level, seed: int | None) -> Maze:
        """Return the fixed board regardless of campaign settings."""
        rows = ([int(c, 16) for c in row] for row in FIXTURE)
        return Maze.create(rows, 9, 7)
