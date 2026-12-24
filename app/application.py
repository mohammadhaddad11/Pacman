"""Route input, scene transitions and the fixed-step window loop."""
from enum import Enum
from time import perf_counter, sleep
from typing import Callable

import pygame

from app.board import Renderer
from app.graphics import HEIGHT, WIDTH, rule
from app.highscores import Score, Scores, valid_name
from app.moss_court import MossCourt
from app.screens import Screens
from classic.renderer import ClassicRenderer
from core.config import Config
from core.engine import STEP, Cheat, Engine, Phase
from core.maze import Direction, MazeError
from core.maze_adapter import ExternalMaze, FixtureMaze, MazeSource

OPTIONS = ("Classic Mode", "Adventure Mode", "Highscores",
           "Instructions", "Exit")
MOVE = {pygame.K_UP: Direction.UP, pygame.K_w: Direction.UP,
        pygame.K_RIGHT: Direction.RIGHT, pygame.K_d: Direction.RIGHT,
        pygame.K_DOWN: Direction.DOWN, pygame.K_s: Direction.DOWN,
        pygame.K_LEFT: Direction.LEFT, pygame.K_a: Direction.LEFT}
CHEATS = dict(zip((pygame.K_F1, pygame.K_F2, pygame.K_F3,
                   pygame.K_F4, pygame.K_F5, pygame.K_F6), Cheat))
RULES = (
    "Arrows or WASD     Move. Turns are buffered until the corridor opens.",
    "Escape or P         Pause. Use arrows and Enter to choose a menu item.",
    "Clear the small gems to advance. Your lives and score carry forward.",
    "Corner relics let you defeat enemies until the power timer expires.",
    "Running out of time costs one life and resets the clock.",
    "In Adventure, marked cells warn of attacks and traps. Keep moving.",
    "At the end, type up to ten letters, digits or spaces and press Enter.",
)


class Page(Enum):
    """Application screens around the simulation."""

    MENU = "menu"
    GAME = "game"
    SCORES = "scores"
    HELP = "help"
    ERROR = "error"


class Application:
    """Control screens and compose the engine with a selected renderer."""

    def __init__(self, config: Config, warn: Callable[[str], None]) -> None:
        """Load the scoreboard and create the graphical window."""
        self.config, self.warn = config, warn
        self.scores = Scores(config.highscore_filename, warn)
        self.fixture = config.maze_source == "fixture"
        pygame.display.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Relic Run")
        self.screens = Screens()
        self.running = True
        self.page = Page.MENU
        self.selected = 0
        self.pause_selected = 0
        self.engine: Engine | None = None
        self.renderer: Renderer = ClassicRenderer()
        self.mode = "Classic"
        self.name = self.message = ""
        self.moss_court = MossCourt()

    def start(self, adventure: bool) -> None:
        """Build the selected mode and load the assigned maze provider."""
        self.message = self.name = ""
        self.mode = "Adventure" if adventure else "Classic"
        try:
            source: MazeSource
            source = FixtureMaze() if self.fixture else ExternalMaze()
            if adventure:
                from adventure.encounters import campaign
                from adventure.renderer import DungeonRenderer
                self.renderer = DungeonRenderer()
                policies = campaign(self.config)
                self.engine = Engine(self.config, source, policies)
            else:
                self.renderer = ClassicRenderer()
                self.engine = Engine(self.config, source)
        except (MazeError, OSError, ValueError, pygame.error) as error:
            self.fail(error)
            return
        self.page = Page.GAME

    def fail(self, error: Exception) -> None:
        """Display the recoverable error and log its detailed cause."""
        self.message = str(error)
        self.warn(self.message)
        self.page = Page.ERROR

    def key(self, key: int, char: str = "") -> None:
        """Handle one key press in the current screen."""
        if self.page is Page.MENU:
            if key in (pygame.K_UP, pygame.K_DOWN):
                step = -1 if key == pygame.K_UP else 1
                self.selected = (self.selected + step) % len(OPTIONS)
            elif key == pygame.K_ESCAPE:
                self.running = False
            elif key == pygame.K_RETURN:
                if self.selected < 2:
                    self.start(bool(self.selected))
                elif self.selected == 2:
                    self.page = Page.SCORES
                elif self.selected == 3:
                    self.page = Page.HELP
                else:
                    self.running = False
        elif self.page is Page.GAME:
            self.game_key(key, char)
        elif key in (pygame.K_ESCAPE, pygame.K_RETURN):
            self.page = Page.MENU

    def game_key(self, key: int, char: str) -> None:
        """Handle play, pause, and end-of-run input."""
        game = self.engine
        assert game is not None
        if game.phase is Phase.PLAY:
            if key in (pygame.K_ESCAPE, pygame.K_p):
                self.pause_selected = 0
                game.pause()
            elif key in MOVE:
                game.direction(MOVE[key])
            elif key in CHEATS:
                game.cheat(CHEATS[key])
        elif game.phase is Phase.PAUSE:
            if key in (pygame.K_UP, pygame.K_DOWN):
                self.pause_selected = 1 - self.pause_selected
            elif key in (pygame.K_ESCAPE, pygame.K_p):
                game.pause()
            elif key == pygame.K_RETURN:
                if self.pause_selected:
                    self.page = Page.MENU
                else:
                    game.pause()
        elif key == pygame.K_ESCAPE:
            self.page = Page.MENU
        elif key == pygame.K_RETURN:
            self.submit(game)
        elif key == pygame.K_BACKSPACE:
            self.name = self.name[:-1]
        elif (len(self.name) < 10 and len(char) == 1 and char.isascii()
              and (char.isalnum() or char == " ")):
            self.name += char

    def submit(self, game: Engine) -> None:
        """Save a ranked final result or return from a practice run."""
        if self.fixture or game.assisted:
            self.page = Page.MENU
            return
        if not valid_name(self.name):
            self.message = "Enter 1 to 10 letters, digits or spaces."
            return
        try:
            self.scores.record(Score(self.name.strip(), game.score, self.mode))
        except (OSError, ValueError) as error:
            self.warn(f"Could not save highscore: {error}")
            self.message = "Could not save score. See console, then retry."
            return
        self.page = Page.MENU

    def draw(self) -> None:
        """Render current navigation, board, and modal state."""
        ui, screen = self.screens, self.screen
        if self.page is Page.MENU:
            ui.menu(screen, OPTIONS, self.selected, self.fixture)
        elif self.page is Page.SCORES:
            ui.base(screen, "HIGHSCORES", self.fixture)
            ui.highscores(screen, self.scores.entries)
        elif self.page is Page.HELP:
            ui.base(screen, "INSTRUCTIONS", self.fixture)
            lines: tuple[str, ...] = RULES
            if self.config.cheat_mode:
                lines += ("Review: F1 Safe   F2 Skip   F3 Freeze   F4 Life",
                          "F5 Speed   F6 Power")
            ui.box(screen, "How to play", lines)
        elif self.page is Page.ERROR:
            ui.base(screen, "LOAD ERROR", self.fixture)
            from textwrap import wrap
            ui.box(screen, "Unable to start", tuple(wrap(self.message, 94)))
        else:
            self.draw_game()

    def draw_game(self) -> None:
        """Draw the current board and any game overlay."""
        game = self.engine
        assert game is not None
        ui, screen = self.screens, self.screen
        view = game.snapshot()
        use_court = self.mode == "Classic" and view.level == 1
        ui.gameplay(screen, view, self.moss_court if use_court else
                    self.renderer, self.mode, self.fixture)
        if game.phase is Phase.PAUSE:
            ui.modal(screen, "Paused", "The stage clock is stopped.")
            ui.option(screen, "Resume", 326, 337, 434, not self.pause_selected)
            ui.option(screen, "Main menu", 326, 391, 434,
                      bool(self.pause_selected))
        elif game.phase in (Phase.WIN, Phase.LOSS):
            win = game.phase is Phase.WIN
            title = "Campaign cleared" if win else "Game over"
            detail = f"Final score  {game.score}"
            if win:
                detail += "    All stages complete."
            ui.modal(screen, title, detail)
            if self.fixture or game.assisted:
                ui.text.put(screen, "Practice run. Enter returns to menu.",
                            327, 357, 17, "gold")
            else:
                rule(screen, (326, 333, 433, 53), (13, 22, 25))
                ui.text.put(screen, self.name or "Enter player name",
                            341, 350, 21, "ivory" if self.name else "muted")
                ui.text.put(screen, self.message or "ENTER  Save    ESC  Menu",
                            328, 413, 14, "gold")

    def run(self) -> None:
        """Poll events, update at 120 Hz and present at up to 60 Hz."""
        previous = perf_counter()
        accumulated = 0.0
        while self.running:
            start = perf_counter()
            accumulated += min(0.1, start - previous)
            previous = start
            try:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.running = False
                    elif event.type == pygame.KEYDOWN:
                        self.key(event.key, event.unicode)
                while accumulated >= STEP and self.running:
                    if self.page is Page.GAME and self.engine is not None:
                        self.engine.update()
                    accumulated -= STEP
                if self.running:
                    self.draw()
                    pygame.display.flip()
            except (MazeError, pygame.error, OSError) as error:
                if self.page is Page.ERROR:
                    raise
                self.fail(error)
            sleep(max(0, 1/60 - (perf_counter() - start)))
