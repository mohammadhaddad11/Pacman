"""Draw menu, gameplay HUD, highscore list and modal panels."""
from math import ceil

import pygame

from app.board import BOARD, Renderer
from app.graphics import UI_ART, WIDTH, Text, frame, image, rule
from app.highscores import Score
from core.engine import Phase, Snapshot

BG = (17, 25, 28)
PANEL = (23, 35, 38)
LINE = (56, 76, 75)
GRID = (11, 18, 21)


class Screens:
    """Own shared presentation assets and screen layout."""

    def __init__(self) -> None:
        """Load immutable interface art."""
        self.text = Text()
        self.plate = image(UI_ART / "plate.png", alpha=False)

    def base(self, screen: pygame.Surface, label: str, fixture: bool) -> None:
        """Draw the window shell and active view label."""
        screen.fill(BG)
        rule(screen, (0, 0, WIDTH, 5), (178, 144, 100))
        self.text.put(screen, "RELIC RUN", 35, 41, 21, "gold", 2)
        self.text.put(screen, label, 196, 45, 14, "muted", 2)
        if fixture:
            self.text.put(screen, "FIXTURE PREVIEW", 897, 45, 14, "gold", 2)
        rule(screen, (35, 81, 1030, 1), LINE)
        rule(screen, (35, 683, 1030, 1), LINE)

    def menu(self, screen: pygame.Surface, options: tuple[str, ...],
             selected: int, fixture: bool) -> None:
        """Draw both modes and the surrounding app navigation."""
        self.base(screen, "DUNGEON & ARCADE", fixture)
        screen.blit(self.plate, (442, 106))
        self.text.put(screen, "Relic", 34, 122, 58)
        self.text.put(screen, "Run", 34, 184, 58, "gold")
        self.text.put(screen, "A ten-stage maze chase", 37, 253, 17, "muted")
        for i, option in enumerate(options):
            self.option(screen, option, 35, 310+i*53, 365, selected == i)
        self.text.put(screen, "UP / DOWN  Select       ENTER  Open",
                      35, 706, 14, "muted", 1)
        self.text.put(screen, "ANCIENT GUARDIAN", 466, 611, 14, "mint", 3)

    def option(self, screen: pygame.Surface, option: str, x: int, y: int,
               width: int, selected: bool) -> None:
        """Render a keyboard-selectable menu row."""
        bg = (49, 68, 64) if selected else PANEL
        rule(screen, (x, y, width, 43), bg)
        frame(screen, (x, y, width, 43), (164, 141, 97) if selected else LINE)
        if selected:
            rule(screen, (x, y, 4, 43), (220, 183, 120))
            self.text.put(screen, ">", x+width-28, y+13, 17, "gold")
        self.text.put(screen, option, x+16, y+11, 21,
                      "ivory" if selected else "muted")

    def gameplay(self, screen: pygame.Surface, view: Snapshot,
                 renderer: Renderer, mode: str, fixture: bool) -> None:
        """Draw the board beside the shared score and stage HUD."""
        self.base(screen, mode.upper(), fixture)
        x, y, w, h = BOARD
        rule(screen, (x, y, w, h), GRID)
        frame(screen, (x, y, w, h), LINE)
        rule(screen, (35, 113, 212, 541), PANEL)
        frame(screen, (35, 113, 212, 541), LINE)
        title, tagline, accent = renderer.label(view.level)
        self.text.put(screen, f"STAGE {view.level:02} / {view.total:02}",
                      52, 135, 14, "gold", 2)
        rule(screen, (52, 164, 178, 2), accent)
        words = title.rsplit(" ", 1)
        if self.text.width(title, 27) > 181 and len(words) > 1:
            self.text.put(screen, words[0], 52, 181, 27)
            self.text.put(screen, words[1], 52, 213, 27)
        else:
            self.text.put(screen, title, 52, 192, 27)
        self.text.put(screen, tagline, 52, 252, 14, "muted")
        self.text.put(screen, "SCORE", 52, 296, 14, "muted", 2)
        self.text.put(screen, str(view.score), 52, 318, 37)
        self.text.put(screen, "LIVES", 52, 374, 14, "muted", 2)
        for i in range(min(6, view.lives)):
            bx = 53 + i*24
            color = (238, 124, 126)
            rule(screen, (bx, 398, 6, 7), color)
            rule(screen, (bx+8, 398, 6, 7), color)
            rule(screen, (bx+1, 402, 12, 6), color)
            rule(screen, (bx+4, 408, 6, 3), color)
            rule(screen, (bx+6, 411, 2, 2), color)
        if view.lives > 6:
            self.text.put(screen, f"+{view.lives-6}", 199, 400, 14, "red")
        self.text.put(screen, "TIME LEFT", 52, 442, 14, "muted", 2)
        seconds = ceil(view.remaining)
        self.text.put(screen, f"{seconds//60}:{seconds % 60:02}",
                      52, 463, 27, "red" if seconds <= 10 else "ivory")
        gems = f"{len(view.gums)} GEMS LEFT"
        self.text.put(screen, gems, 52, 518, 14, "mint")
        if view.power:
            self.text.put(screen, f"POWER  {view.power:.1f}S",
                          52, 552, 17, "gold")
        if view.cheats:
            self.text.put(screen, " / ".join(view.cheats), 52, 616, 14, "gold")
        renderer.draw(screen, view)
        if view.phase is Phase.PAUSE:
            hint = "UP / DOWN  Select       ENTER  Confirm       ESC  Resume"
        elif view.phase is Phase.PLAY:
            move = "Move" if view.started else "Start moving"
            hint = f"ARROWS / WASD  {move}       ESC  Pause"
        else:
            return
        self.text.put(screen, hint, 35, 706, 14, "muted", 1)

    def box(self, screen: pygame.Surface, heading: str, lines: tuple[str, ...],
            footer: str = "ESC  Back") -> None:
        """Draw a stacked information screen."""
        self.text.put(screen, heading, 76, 117, 37)
        for i, line in enumerate(lines):
            self.text.put(screen, line, 79, 195+32*i, 17, "ivory")
        self.text.put(screen, footer, 35, 706, 14, "muted", 1)

    def highscores(self, screen: pygame.Surface, entries: list[Score]) -> None:
        """Present the globally ranked top ten and each entry's mode."""
        self.box(screen, "Highscores", ())
        if not entries:
            self.text.put(screen, "No ranked runs yet.", 79, 199, 21, "muted")
            return
        for title, x in (("RANK", 89), ("COURIER", 210),
                         ("MODE", 542), ("SCORE", 834)):
            self.text.put(screen, title, x, 181, 14, "gold", 2)
        for i, entry in enumerate(entries):
            y = 210+i*43
            rule(screen, (77, y, 946, 36), PANEL)
            self.text.put(screen, f"{i+1:02}", 89, y+9, 17, "gold")
            self.text.put(screen, entry.name, 210, y+9, 17)
            self.text.put(screen, entry.mode, 542, y+9, 17, "muted")
            self.text.put(screen, str(entry.score), 834, y+9, 17, "mint")

    def modal(self, screen: pygame.Surface, title: str, detail: str) -> None:
        """Draw a modal panel over the current board."""
        rule(screen, (299, 206, 514, 312), (9, 15, 18))
        rule(screen, (289, 194, 514, 312), PANEL)
        frame(screen, (289, 194, 514, 312), (158, 135, 98))
        self.text.put(screen, title, 326, 225, 37)
        self.text.put(screen, detail, 327, 289, 17, "muted")
