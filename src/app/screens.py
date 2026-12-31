"""Draw menu, gameplay HUD, highscore list and modal panels."""
from math import ceil

import pygame

from app.board import Renderer
from app.graphics import UI_ART, WIDTH, Text, frame, image, rule
from app.highscores import Score
from core.engine import Phase, Snapshot

BG = (17, 25, 28)
PANEL = (23, 35, 38)
LINE = (56, 76, 75)
CHEAT_LABELS = ("Reset", "Invincible", "Skip", "Freeze Foes", "+Life",
                "2x Speed", "Super Gum", "Hold Time", "Restart",
                "Level Select")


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
        self.text.put(screen, "RELIC RUN", 35, 41, 21, "ivory")
        self.text.put(screen, label, 196, 45, 14, "muted", 2)
        if fixture:
            self.text.put(screen, "FIXTURE PREVIEW", 897, 45, 14, "gold", 2)
        rule(screen, (35, 81, 1030, 1), LINE)
        rule(screen, (35, 683, 1030, 1), LINE)

    def menu(self, screen: pygame.Surface, options: tuple[str, ...],
             selected: int, fixture: bool) -> None:
        """Draw both modes and the surrounding app navigation."""
        self.base(screen, "", fixture)
        screen.blit(self.plate, (442, 106))
        self.text.put(screen, "Relic", 34, 122, 58)
        self.text.put(screen, "Run", 34, 184, 58, "gold")
        for i, option in enumerate(options):
            self.option(screen, option, 35, 310+i*53, 365, selected == i)
        self.text.put(screen, "UP / DOWN  Select       ENTER  Open",
                      35, 706, 14, "muted", 1)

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

    def court(self, screen: pygame.Surface, view: Snapshot,
              renderer: Renderer, feedback: str | None = "") -> None:
        """Reserve one compact HUD row and a short controls footer."""
        w, h = screen.get_size()
        screen.fill(BG)
        renderer.draw(screen, view)
        self.text.put(screen, renderer.label(view.level)[0], 18, 13, 27)
        self.text.put(screen, f"Classic  /  {view.level:02}/{view.total:02}",
                      18, 44, 14, "muted")
        seconds = ceil(view.remaining)
        fields = (("SCORE", str(view.score)), ("LIVES", str(view.lives)),
                  ("TIME", f"{seconds//60}:{seconds % 60:02}"),
                  ("GEMS", str(len(view.gums))),
                  ("POWER", f"{view.power:.1f}s" if view.power else "-"))
        step = min(124, (w-246)//5)
        for i, (label, value) in enumerate(fields):
            x = w-step*(5-i)
            self.text.put(screen, label, x, 14, 14, "muted")
            self.text.put(screen, value, x, 35, 21)
        rule(screen, (0, 67, w, 1), LINE)
        rule(screen, (0, h-34, w, 1), LINE)
        if view.phase is Phase.PLAY:
            hint = "Arrows / WASD  Move     Esc  Pause     F11  Fullscreen"
        elif view.phase is Phase.PAUSE:
            hint = "Up / Down  Select     Enter  Confirm     Esc  Resume"
        else:
            hint = ""
        if feedback is not None:
            self.text.put(screen, feedback or hint, 18, h-24, 14,
                          "gold" if feedback else "muted")

    def gameplay(self, screen: pygame.Surface, view: Snapshot,
                 renderer: Renderer, mode: str, fixture: bool,
                 feedback: str | None = "") -> None:
        """Draw the same compact fantasy HUD around either mode."""
        self.base(screen, mode, fixture)
        renderer.draw(screen, view)
        title, perspective, accent = renderer.label(view.level)
        self.text.put(screen, title, 35, 97, 27)
        stage = f"{view.level:02}/{view.total:02}"
        if fixture:
            stage += f"   /   {perspective}"
        self.text.put(screen, stage, 35, 132, 14, "muted")
        seconds = ceil(view.remaining)
        fields = (
            ("SCORE", str(view.score), 450),
            ("LIVES", str(view.lives), 595),
            ("TIME", f"{seconds//60}:{seconds % 60:02}", 710),
            ("GEMS", str(len(view.gums)), 844),
        )
        for label, value, x in fields:
            self.text.put(screen, label, x, 96, 14, "muted")
            self.text.put(screen, value, x, 119, 21)
        if view.power:
            self.text.put(screen, "POWER", 977, 96, 14, "gold")
            self.text.put(screen, f"{view.power:.1f}s", 977, 119, 21, "gold")
        rule(screen, (35, 159, 34, 2), accent)
        if view.phase is Phase.PAUSE:
            hint = "UP / DOWN  Select       ENTER  Confirm       ESC  Resume"
        elif view.phase is Phase.PLAY:
            move = "Move" if view.started else "Start moving"
            hint = f"ARROWS / WASD  {move}       ESC  Pause"
        else:
            hint = ""
        if feedback is not None:
            self.text.put(screen, feedback or hint, 35, 706, 14,
                          "gold" if feedback else "muted", 1)

    def cheat_status(self, screen: pygame.Surface, court: bool) -> None:
        """Draw the active indicator inside the existing header."""
        x, y = (165, 16) if court else (451, 45)
        self.text.put(screen, "CHEAT MODE ACTIVE", x, y, 14, "gold")

    def cheat_bar(self, screen: pygame.Surface, court: bool, binding: str,
                  toggles: dict[int, bool], flash: int | None,
                  message: str) -> None:
        """Fit the shortcuts and transient feedback in the existing footer."""
        left = 18 if court else 35
        height = screen.get_height()
        y = height - (32 if court else 42)
        hide = f"{binding} Hide"
        cells = []
        for number, label in enumerate(CHEAT_LABELS):
            text = f"{number} {label}"
            if number in toggles:
                enabled = toggles[number]
                width = self.text.width(f"{text} OFF", 14)
                cells.append((f"{text} {'ON' if enabled else 'OFF'}", width,
                              "mint" if enabled else "muted"))
            else:
                width = self.text.width(text, 14)
                cells.append((text, width, "gold" if flash == number
                              else "ivory"))
        cells.append((hide, self.text.width(hide, 14), "gold"))
        used = sum(width for _, width, _ in cells)
        gap = min(24, (screen.get_width() - 2*left - used)//(len(cells)-1))
        x = left
        for text, width, ink in cells:
            self.text.put(screen, text, x, y, 14, ink)
            x += width + gap
        if message:
            self.text.put(screen, message, left,
                          height - (17 if court else 21), 14, "gold")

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
