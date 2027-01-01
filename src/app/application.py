"""Route input, scene transitions and the fixed-step window loop."""
from dataclasses import replace
from enum import Enum
import os
from time import perf_counter, sleep
from typing import Callable

import pygame

from app.cheat_keys import (
    DEFAULT_KEY, MOVE, SELECT_LEVEL, SHORTCUT_NUMBER, SHORTCUTS,
    binding_error, key_label,
    load_key, save_key,
)
from app.dungeon import DungeonRenderer
from app.graphics import HEIGHT, WIDTH, rule
from app.highscores import Score, Scores, valid_name
from app.moss_court import MIN_COURT, MossCourt
from app.screens import BG, Screens
from app.visual_settings import SETTINGS_PATH, read
from core.config import Config
from core.engine import STEP, Engine, Phase
from core.maze import MazeError
from core.maze_adapter import ExternalMaze, FixtureMaze, MazeSource
from app.sunveil.temple import TempleCourt

OPTIONS = ("Classic Mode", "Adventure Mode", "Highscores",
           "Settings", "Instructions", "Exit")
SETTINGS = ("Change key", "Restore default (F3)", "Back")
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
    SETTINGS = "settings"


class Application:
    """Control screens and compose the engine with a selected renderer."""

    def __init__(self, config: Config, warn: Callable[[str], None]) -> None:
        """Load the scoreboard and create the graphical window."""
        self.config, self.warn = config, warn
        self.scores = Scores(config.highscore_filename, warn)
        score_path = config.highscore_filename
        self.key_path = score_path.with_name(
            score_path.name + ".keybindings.json"
        )
        self.cheat_key = load_key(self.key_path, warn)
        self.held: dict[int, bool] = {}
        self.settings_selected = 0
        self.binding_capture = False
        self.binding_message = ""
        self.level_pick = False
        self.cheat_message = ""
        self.cheat_message_until = 0.0
        self.panel_activity = 0.0
        self.panel_from = 0
        self.cheat_flash: int | None = None
        self.fixture = config.maze_source == "fixture"
        pygame.display.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.resizable = False
        self.fullscreen = False
        w, h = pygame.display.get_desktop_sizes()[0]
        self.window_size = min(1360, w-32), min(768, h-70)
        self.toggle_fullscreen()
        self.fixed_canvas = pygame.Surface((WIDTH, HEIGHT)).convert()
        pygame.display.set_caption("Relic Run")
        self.screens = Screens()
        self.running = True
        self.page = Page.MENU
        self.selected = 0
        self.pause_selected = 0
        self.engine: Engine | None = None
        self.renderer = DungeonRenderer(self.fixture)
        self.mode = "Classic"
        self.name = self.message = ""
        self.moss_court: MossCourt = TempleCourt()
        self.visual_dev = (os.getenv("RELIC_VISUAL_PREVIEW") == "1"
                           and SETTINGS_PATH.is_file())
        if self.visual_dev:
            self.reload_visuals()

    def start(self, adventure: bool) -> None:
        """Build the selected mode and load the assigned maze provider."""
        self.message = self.name = self.cheat_message = ""
        self.level_pick = False
        self.mode = "Adventure" if adventure else "Classic"
        try:
            source: MazeSource
            source = FixtureMaze() if self.fixture else ExternalMaze()
            if adventure:
                from adventure.encounters import campaign
                policies = campaign(self.config)
                self.engine = Engine(self.config, source, policies)
            else:
                self.engine = Engine(self.config, source)
                self.moss_court.sight_config = None
        except (MazeError, OSError, ValueError, pygame.error) as error:
            self.fail(error)
            return
        self.panel_activity = perf_counter()
        self.panel_from = 0
        self.page = Page.GAME

    def fail(self, error: Exception) -> None:
        """Display the recoverable error and log its detailed cause."""
        self.message = str(error)
        self.warn(self.message)
        self.page = Page.ERROR

    def key(self, key: int, char: str = "") -> None:
        """Handle one key press in the current screen."""
        if key == pygame.K_F11:
            self.toggle_fullscreen()
            return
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
                elif OPTIONS[self.selected] == "Settings":
                    self.settings_selected = 0
                    self.binding_message = ""
                    self.page = Page.SETTINGS
                elif OPTIONS[self.selected] == "Instructions":
                    self.page = Page.HELP
                else:
                    self.running = False
        elif self.page is Page.SETTINGS:
            self.settings_key(key)
        elif self.page is Page.GAME:
            self.game_key(key, char)
        elif key in (pygame.K_ESCAPE, pygame.K_RETURN):
            self.page = Page.MENU

    def keydown(self, key: int, char: str = "") -> None:
        """Require a fresh press for cheat actions and key assignment."""
        game = self.engine
        protected = (key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_F11)
                     or self.page is Page.SETTINGS
                     or (self.page is Page.GAME and game is not None
                         and game.phase in (Phase.PLAY, Phase.PAUSE)
                         and (key in (self.cheat_key, pygame.K_TAB)
                              or key in SHORTCUTS)))
        if self.held.get(key) or (protected and key in self.held):
            return
        self.held[key] = protected
        self.key(key, char)

    def keyup(self, key: int) -> None:
        """Release the key so it can trigger another action."""
        self.held.pop(key, None)

    def settings_key(self, key: int) -> None:
        """Navigate settings or capture a replacement activation key."""
        if self.binding_capture:
            if key == pygame.K_ESCAPE:
                self.binding_capture = False
                self.binding_message = ""
            else:
                self.binding_message = binding_error(key)
                if not self.binding_message:
                    self.apply_binding(key)
            return
        if key in (pygame.K_UP, pygame.K_DOWN):
            step = -1 if key == pygame.K_UP else 1
            self.settings_selected = (
                (self.settings_selected + step) % len(SETTINGS)
            )
        elif key == pygame.K_ESCAPE:
            self.page = Page.MENU
        elif key == pygame.K_RETURN:
            if self.settings_selected == 0:
                self.binding_capture = True
                self.binding_message = (
                    "Press an unused letter or F-key. Esc cancels."
                )
            elif self.settings_selected == 1:
                self.apply_binding(DEFAULT_KEY)
            else:
                self.page = Page.MENU

    def apply_binding(self, key: int) -> None:
        """Apply a setting after saving it successfully."""
        try:
            save_key(self.key_path, key)
        except OSError as error:
            self.warn(f"Could not save keybindings: {error}")
            self.binding_message = "Could not save the key. See console."
            return
        self.cheat_key = key
        self.binding_capture = False
        self.binding_message = f"Saved activation key {key_label(key)}."

    def panel_offset(self, now: float) -> int:
        """Ease down after five idle seconds and back up on a digit."""
        elapsed = max(0., now-self.panel_activity)
        rising = elapsed < 5.
        t = min(1., elapsed/.20 if rising else (elapsed-5.)/.32)
        fraction = t*t*(3-2*t)
        return round(self.panel_from*(1-fraction) if rising else 54*fraction)

    def cheat_feedback(self, message: str, number: int | None = None) -> None:
        """Keep brief feedback visible independently of simulation time."""
        self.cheat_flash = number
        self.cheat_message = message
        self.cheat_message_until = perf_counter() + 2.0

    def reload_visuals(self) -> None:
        """Keep the valid preview while its JSON file is being edited."""
        try:
            self.moss_court.apply_visuals(read())
        except (OSError, ValueError, RecursionError) as error:
            self.warn(f"Visual settings kept: {error}")

    def game_key(self, key: int, char: str) -> None:
        """Handle play, pause, and end-of-run input."""
        game = self.engine
        assert game is not None
        if self.visual_dev and self.mode == "Classic" and game.level == 0:
            if key == pygame.K_F5:
                self.reload_visuals()
                return
            if key == pygame.K_F8:
                settings = self.moss_court.settings
                self.moss_court.apply_visuals(
                    replace(settings, enabled=not settings.enabled)
                )
                return
        if key == self.cheat_key and game.phase in (Phase.PLAY, Phase.PAUSE):
            self.level_pick = False
            game.toggle_cheat_mode()
            self.moss_court.sight_config = None
            self.panel_activity = perf_counter()
            self.panel_from = 0
            state = "enabled" if game.cheat_enabled else "disabled"
            self.cheat_feedback(f"Cheat Mode {state}")
            return
        if game.phase is Phase.PLAY:
            if (game.cheat_enabled and self.mode == "Classic"
                    and key == pygame.K_TAB):
                game.assisted = True
                court = self.moss_court
                court.sight_config = (None if court.sight_config
                                      else self.config)
                self.panel_from = self.panel_offset(perf_counter())
                self.panel_activity = perf_counter()
                self.cheat_feedback("Vision on" if court.sight_config
                                    else "Vision off", 10)
                return
            if game.cheat_enabled and key in SHORTCUT_NUMBER:
                now = perf_counter()
                self.panel_from = self.panel_offset(now)
                self.panel_activity = now
            if self.level_pick and key == pygame.K_ESCAPE:
                self.level_pick = False
                self.cheat_message_until = 0.0
                return
            if self.level_pick and key in SHORTCUT_NUMBER:
                level = SHORTCUT_NUMBER[key] or 10
                if game.select_level(level-1):
                    self.cheat_feedback(f"Loaded level {level:02}", 9)
                return
            if key in (pygame.K_ESCAPE, pygame.K_p):
                self.pause_selected = 0
                game.pause()
            elif key in MOVE:
                game.direction(MOVE[key])
            elif game.cheat_enabled:
                if key in SELECT_LEVEL:
                    self.level_pick = True
                    self.cheat_message_until = 0.0
                elif (command := SHORTCUTS.get(key)) is not None:
                    self.cheat_feedback(game.cheat(command),
                                        SHORTCUT_NUMBER[key])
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
        if self.fixture or self.visual_dev or game.assisted:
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

    def resize_court(self, width: int, height: int) -> None:
        """Keep the window above the minimum for all configured boards."""
        size = max(width, MIN_COURT[0]), max(height, MIN_COURT[1])
        self.screen = pygame.display.set_mode(size, pygame.RESIZABLE)

    def toggle_fullscreen(self) -> None:
        """Switch display mode while preserving the active screen and run."""
        if self.fullscreen:
            if self.resizable:
                self.resize_court(*self.window_size)
            else:
                self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
            self.fullscreen = False
            return
        width, height = pygame.display.get_desktop_sizes()[0]
        if width < WIDTH or height < HEIGHT:
            return
        if self.resizable:
            self.window_size = self.screen.get_size()
        try:
            self.screen = pygame.display.set_mode((width, height),
                                                  pygame.FULLSCREEN)
        except pygame.error as error:
            self.warn(f"Could not open fullscreen: {error}")
            return
        self.fullscreen = True

    def sync_window(self) -> None:
        """Use native responsive sizing only for the Moss Court renderer."""
        court = (self.page is Page.GAME and self.mode == "Classic"
                 and self.engine is not None)
        if court == self.resizable:
            return
        self.resizable = court
        if self.fullscreen:
            return
        if court:
            self.resize_court(*self.window_size)
        else:
            self.window_size = self.screen.get_size()
            self.screen = pygame.display.set_mode((WIDTH, HEIGHT))

    def draw(self) -> None:
        """Render the responsive board or center the fixed-layout screen."""
        self.sync_window()
        ui, screen = self.screens, self.screen
        center = self.fullscreen and not self.resizable
        if center:
            screen = self.fixed_canvas
        if self.page is Page.MENU:
            ui.menu(screen, OPTIONS, self.selected, self.fixture)
        elif self.page is Page.SCORES:
            ui.base(screen, "HIGHSCORES", self.fixture)
            ui.highscores(screen, self.scores.entries)
        elif self.page is Page.HELP:
            ui.base(screen, "INSTRUCTIONS", self.fixture)
            lines = RULES + (
                "Cheat Mode can be toggled using F3 by default.",
                "This key can be changed in Settings.",
                f"Current activation key   {key_label(self.cheat_key)}",
                "1  Invincibility       2  Skip level       3  Freeze enemies",
                "4  Extra life     5  Double speed     6  Activate Super Gum",
                "7 Timer   8 Restart   0 Reset cheats   TAB Vision (Classic)",
                "9  Pick levels with 1-9 or 0 for 10 until you press Esc.",
                "Using a cheat makes the run permanently unranked.",
            )
            ui.box(screen, "How to play", lines)
        elif self.page is Page.SETTINGS:
            ui.base(screen, "SETTINGS", self.fixture)
            ui.box(screen, "Settings", (
                f"Cheat Mode Key   {key_label(self.cheat_key)}",
            ), "UP / DOWN  Select       ENTER  Confirm       ESC  Back")
            for index, option in enumerate(SETTINGS):
                ui.option(screen, option, 77, 243 + index*54, 500,
                          index == self.settings_selected)
            if self.binding_message:
                ui.text.put(screen, self.binding_message, 79, 420, 17, "gold")
        elif self.page is Page.ERROR:
            ui.base(screen, "LOAD ERROR", self.fixture)
            from textwrap import wrap
            ui.box(screen, "Unable to start", tuple(wrap(self.message, 94)))
        else:
            self.draw_game(screen)
        if center:
            width, height = self.screen.get_size()
            self.screen.fill(BG)
            self.screen.blit(screen, ((width-WIDTH)//2, (height-HEIGHT)//2))

    def draw_game(self, screen: pygame.Surface) -> None:
        """Draw the current board and any game overlay."""
        game = self.engine
        assert game is not None
        ui = self.screens
        view = game.snapshot()
        use_court = self.mode == "Classic"
        message, flash = "", None
        now = perf_counter()
        remaining = self.cheat_message_until - now
        slide = self.panel_offset(now) if game.cheat_enabled else 0
        if remaining > 0:
            message, flash = self.cheat_message, self.cheat_flash
        if self.level_pick:
            if not use_court:
                message = "Pick level 1-9     0 = Level 10     Esc exits"
            if flash != 10:
                flash = 9
        footer = None if game.cheat_enabled else message
        if use_court:
            if not game.cheat_enabled:
                self.moss_court.sight_config = None
            ui.court(screen, view, self.moss_court, self.config.power_seconds)
            if self.visual_dev:
                ui.caption(screen, "UNRANKED PREVIEW",
                           screen.get_width()-170, 48, 14, "gold")
        else:
            ui.gameplay(screen, view, self.renderer, self.mode, self.fixture,
                        footer)
        if game.cheat_enabled:
            toggles = {1: game.safe, 3: game.freeze, 5: game.fast,
                       7: game.frozen_remaining is not None}
            binding = key_label(self.cheat_key)
            if use_court:
                toggles[6] = view.power > 0
                toggles[10] = self.moss_court.sight_config is not None
                ui.cheat_strip(screen, binding, toggles, flash,
                               self.level_pick, slide)
            else:
                ui.text.put(screen, "CHEAT MODE ACTIVE", 451, 45, 14, "gold")
                ui.cheat_bar(screen, False, binding, toggles, flash, message)
        if use_court and message:
            bottom = self.moss_court.floor_bottom(screen, view.maze)
            ui.toast(screen, message, flash, remaining, bottom, slide)
        if game.phase is Phase.PAUSE:
            detail = "The stage clock is stopped."
            if use_court:
                title = self.moss_court.label(view.level)[0]
                detail = f"Classic   /   Level {view.level:02}   /   {title}"
            ui.modal(screen, "Paused", detail)
            if use_court:
                ui.text.put(screen, "Arrows / WASD   Move    F11   Fullscreen",
                            326, 439, 14, "muted")
                if self.visual_dev:
                    ui.text.put(screen, "F5   Reload     F8   Forest",
                                327, 312, 14, "muted")
                ui.text.put(screen, "Up / Down   Select      Enter   Confirm"
                            "      Esc   Resume", 326, 458, 14, "gold")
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
            if self.fixture or self.visual_dev or game.assisted:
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
                    elif event.type == pygame.VIDEORESIZE and self.resizable:
                        w, h = event.size
                        if not self.fullscreen and (w < MIN_COURT[0]
                                                    or h < MIN_COURT[1]):
                            self.resize_court(w, h)
                    elif event.type == pygame.KEYDOWN:
                        self.keydown(event.key, event.unicode)
                    elif event.type == pygame.KEYUP:
                        self.keyup(event.key)
                    elif event.type == pygame.WINDOWFOCUSLOST:
                        self.held.clear()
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
