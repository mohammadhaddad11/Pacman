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
        self.hud = self.text.hud_copy()
        self.icons = image(UI_ART / "court-icons.png")
        self.indicators = image(UI_ART / "indicators.png")
        self.star = image(UI_ART / "score-star.png")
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

    def caption(self, screen: pygame.Surface, value: str, x: int, y: int,
                size: int, ink: str = "ivory") -> None:
        """Seat native glyphs on a narrow shadow without a backing panel."""
        self.hud.put(screen, value, x+1, y+2, size, "navy")
        self.hud.put(screen, value, x, y, size, ink)

    def court(self, screen: pygame.Surface, view: Snapshot,
              renderer: Renderer, duration: int) -> None:
        """Keep the required Classic counters over the upper masonry."""
        w = screen.get_width()
        screen.fill(BG)
        renderer.draw(screen, view)
        pad = max(20, w//56)
        x = pad
        for _ in range(1 if view.lives > 5 else view.lives):
            screen.blit(self.icons, (x, 9), (0, 0, 24, 24))
            x += 29
        if view.lives > 5 or not view.lives:
            count = str(view.lives)
            self.caption(screen, count, x, 8, 21)
            x += self.hud.width(count, 21)+6
        self.caption(screen, f"LV {view.level:02}", x+12, 12, 17, "gold")
        seconds = ceil(view.remaining)
        timer = f"{seconds//60}:{seconds % 60:02}"
        self.caption(screen, timer, (w-self.hud.width(timer, 27))//2, 4, 27)
        if view.power:
            self.power_meter(screen, view.power, duration)
        score = str(view.score)
        gems = str(len(view.gums))
        x = w-pad-self.hud.width(score, 21)
        self.caption(screen, score, x, 8, 21, "gold")
        screen.blit(self.star, (x-31, 9))
        x -= 60+self.hud.width(gems, 21)
        self.caption(screen, gems, x, 8, 21)
        screen.blit(self.icons, (x-30, 9), (24, 0, 24, 24))

    def power_meter(self, screen: pygame.Surface, remaining: float,
                    duration: int) -> None:
        """Align the sword and live charge directly below the clock."""
        value = f"{max(.1, remaining):.1f}s"
        x = (screen.get_width()-151-self.hud.width(value, 17))//2
        screen.blit(self.indicators, (x, 38), (96, 48, 24, 24))
        screen.blit(self.indicators, (x+30, 43), (124, 48, 112, 14))
        width = max(8, round(106*min(1., remaining/duration)))
        screen.blit(self.indicators, (x+33, 46), (124, 64, width-4, 8))
        screen.blit(self.indicators, (x+29+width, 46), (226, 64, 4, 8))
        self.caption(screen, value, x+151, 40, 17)

    def level_prompt(self, screen: pygame.Surface, x: int, y: int) -> None:
        """Keep the numeric mapping and exit key visible while picking."""
        if screen.get_height()-y < 68:
            self.caption(screen, "Levels 1-9", x+36, y+2, 14)
            self.caption(screen, "0 = 10    Esc exits", x+16, y+19, 14, "gold")
            return
        self.caption(screen, "Pick level 1-9", x+19, y+4, 17)
        screen.blit(self.indicators, (x+17, y+23), (248, 0, 32, 26))
        self.hud.put(screen, "0", x+28, y+26, 17, "gold")
        self.caption(screen, "= Level 10", x+57, y+28, 14, "gold")
        self.caption(screen, "Esc to exit", x+38, y+51, 14, "muted")

    def toast(self, screen: pygame.Surface, message: str, number: int | None,
              remaining: float, floor_bottom: int, slide: int) -> None:
        """Fade the latest action as a single unit clear of the maze."""
        title, status = message, ""
        ink = "muted" if number == 0 else "mint"
        if number in (None, 1, 3, 5, 6, 7, 10):
            title = {None: "Cheat Mode", 1: "Invincibility", 3: "Enemy Freeze",
                     5: "2x Speed", 6: "Super Gum", 7: "Timer Freeze",
                     10: "Vision"}[number]
            off = message.endswith((" off", " disabled"))
            status = "Deactivated" if off else "Activated"
            ink = "muted" if off else "mint"

        w, h = screen.get_size()
        panel_top = h-92+slide
        gap = panel_top-floor_bottom
        height = 36 if gap >= 44 else 24 if gap >= 26 else 20
        # When the floor reaches the panel, use the empty bottom margin.
        y = (panel_top-height-min(8, (gap-height)//2)
             if gap >= 22 else h-height)
        font = 17 if height == 36 else 14
        x = 42 if height == 36 else 28
        end = x+self.hud.width(title, font)
        width = end+12+(self.hud.width(status, 14)+12 if status else 0)
        toast = pygame.Surface((width, height), pygame.SRCALPHA)
        # Reuse the approved translucent panel corners without its divider.
        half = height//2
        for dst, src in ((0, 76), (half, 148-half)):
            toast.blit(self.indicators, (0, dst), (0, src, 18, half))
            toast.blit(self.indicators, (18, dst),
                       (920-width+18, src, width-18, half))
        icon = self.star if number is None else self.indicators.subsurface(
            (288 if number == 10 else number*24, 24, 24, 24))
        size = 24 if height == 36 else 16
        if size != 24:
            icon = pygame.transform.smoothscale(icon, (size, size))
        toast.blit(icon, ((x-size)//2, (height-size)//2))
        self.hud.put(toast, title, x, (height-font)//2-1, font,
                     "ivory" if status else ink)
        if status:
            self.hud.put(toast, status, end+12, half-8, 14, ink)
        fade = min(1., max(0., remaining/.45))
        toast.set_alpha(round(255*fade*fade*(3-2*fade)))
        screen.blit(toast, ((w-width)//2, y))

    def cheat_strip(self, screen: pygame.Surface, binding: str,
                    toggles: dict[int, bool], flash: int | None,
                    picking: bool, slide: int = 0) -> None:
        """Group shortcuts on one transparent panel above the bottom edge."""
        w, h = screen.get_size()
        names = ("Reset", "Invincible", "Skip", "Freeze", "+Life",
                 "2x Speed", "Power", "Timer", "Restart", "Levels")
        extra = 144 if picking else 0
        pitch = min(80, (w-extra-140)//11)
        base = 120+11*pitch
        left = (w-base-extra)//2
        y = h-92+slide
        edge = left+base
        # Preserve the panel's rounded ends and stretch only the flat center.
        end = edge+extra
        cut = min(base-16, 904)
        screen.blit(self.indicators, (left, y), (0, 76, cut, 72))
        if end-16 > left+cut:
            screen.blit(self.indicators, (left+cut, y),
                        (150, 76, end-16-left-cut, 72))
        screen.blit(self.indicators, (end-16, y), (904, 76, 16, 72))
        if picking:
            self.level_prompt(screen, edge, y)
        title = f"{binding} Cheats"
        self.caption(screen, title, left+52-self.hud.width(title, 14)//2,
                     y+28-round(16*slide/54), 14, "gold")
        for number in range(11):
            x = left+112+pitch//2+number*pitch
            enabled = toggles.get(number, False)
            active = enabled or (number not in toggles and number == flash)
            tab = number == 10
            self.caption(screen, "TAB" if tab else str(number),
                         x-26 if tab else x-21, y+13, 14 if tab else 17,
                         "gold" if enabled else "muted")
            screen.blit(self.indicators, (x+4 if tab else x-5, y+11),
                        (288 if tab else number*24,
                         24 if active else 0, 24, 24))
            label = "Vision" if tab else names[number]
            self.caption(screen, label, x-self.hud.width(label, 14)//2,
                         y+38, 14, "gold" if active else "ivory")
            if enabled:
                rule(screen, (x-12, y+60, 24, 2), (225, 180, 95))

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
