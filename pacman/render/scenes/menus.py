"""Main menu, highscores, instructions and error screens."""
import textwrap

import pygame

from pacman.action import Action
from pacman.highscore import HighscoreTable
from pacman.render.scenes.base import (BLACK, GREY, WHITE, YELLOW,
                                       AppContext, Next, OptionList, Scene,
                                       draw_footer)
from pacman.render.text import Text

MAIN_OPTIONS = [("Start Game", Next.NEW_GAME),
                ("Highscores", Next.HIGHSCORES),
                ("Instructions", Next.INSTRUCTIONS),
                ("Exit", Next.QUIT)]


def draw_highscores(screen: pygame.Surface, text: Text,
                    table: HighscoreTable, left: int, right: int,
                    top: int, size: int, spacing: int) -> None:
    """Draw the top 10: rank and name aligned left, score aligned right."""
    entries = table.entries
    if not entries:
        text.draw(screen, "No scores yet", size, GREY,
                  ((left + right) // 2, top), anchor="midtop")
        return
    for rank, entry in enumerate(entries, start=1):
        y = top + (rank - 1) * spacing
        color = YELLOW if rank == 1 else WHITE
        text.draw(screen, f"{rank:>2}. {entry.name}", size, color,
                  (left, y), anchor="topleft")
        text.draw(screen, str(entry.score), size, color, (right, y),
                  anchor="topright")


class MainMenuScene(Scene):
    """Title, the four options, and the highscores beside them."""

    def __init__(self, ctx: AppContext) -> None:
        """Create the menu with 'Start Game' selected."""
        super().__init__(ctx)
        self.menu = OptionList([label for label, _ in MAIN_OPTIONS])

    def handle_key(self, action: Action | None, char: str) -> None:
        """Up/Down to move, Enter to open the chosen option."""
        chosen = self.menu.handle(action)
        if chosen is not None:
            self.next = MAIN_OPTIONS[chosen][1]

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the title, the options and the highscores."""
        text = self.ctx.text
        screen.fill(BLACK)
        text.draw(screen, "PAC-MAN", 90, YELLOW, (380, 75))
        self.menu.draw(screen, text, center_x=200, top=210)
        text.draw(screen, "HIGHSCORES", 34, YELLOW, (565, 190))
        draw_highscores(screen, text, self.ctx.highscores, left=440,
                        right=690, top=215, size=26, spacing=27)
        draw_footer(screen, text,
                    "Arrows / WASD to choose, Enter to select")


class HighscoresScene(Scene):
    """The full top 10."""

    def handle_key(self, action: Action | None, char: str) -> None:
        """Enter or Esc goes back to the main menu."""
        if action in (Action.CONFIRM, Action.BACK):
            self.next = Next.MAIN_MENU

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the title and the table."""
        text = self.ctx.text
        screen.fill(BLACK)
        text.draw(screen, "HIGHSCORES", 70, YELLOW, (380, 70))
        draw_highscores(screen, text, self.ctx.highscores, left=220,
                        right=540, top=130, size=34, spacing=36)
        draw_footer(screen, text, "Enter or Esc to go back")


class InstructionsScene(Scene):
    """Controls and rules (values come from the config)."""

    def handle_key(self, action: Action | None, char: str) -> None:
        """Enter or Esc goes back to the main menu."""
        if action in (Action.CONFIRM, Action.BACK):
            self.next = Next.MAIN_MENU

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the controls and rules."""
        text = self.ctx.text
        settings = self.ctx.config.settings
        screen.fill(BLACK)
        text.draw(screen, "INSTRUCTIONS", 64, YELLOW, (380, 55))
        lines = [
            ("CONTROLS", YELLOW),
            ("Arrows or WASD: move", WHITE),
            ("P or Esc: pause   Enter: select", WHITE),
            ("", WHITE),
            ("RULES", YELLOW),
            ("Eat every dot to clear the level.", WHITE),
            ("Big dots in the corners make the ghosts edible.", WHITE),
            ("Touching a ghost or running out of time costs a life.", WHITE),
            (f"{settings.level_count} levels, {settings.lives} lives, "
             f"{int(settings.level_max_time)} seconds per level.", WHITE),
            (f"Dot {settings.points_per_pacgum} pts, big dot "
             f"{settings.points_per_super_pacgum} pts, ghost "
             f"{settings.points_per_ghost} pts.", WHITE),
            ("", WHITE),
            ("CHEAT MODE (C during a game)", YELLOW),
            ("I invincible   F freeze ghosts   B speed boost", WHITE),
            ("N next level   L extra life   T more time   K lose life",
             WHITE),
        ]
        for index, (line, color) in enumerate(lines):
            text.draw(screen, line, 28, color, (380, 108 + index * 29))
        draw_footer(screen, text, "Enter or Esc to go back")


class ErrorScene(Scene):
    """Shows a problem (e.g. the maze generator failed) without quitting."""

    def __init__(self, ctx: AppContext, message: str) -> None:
        """Remember the message to show."""
        super().__init__(ctx)
        self.message = message

    def handle_key(self, action: Action | None, char: str) -> None:
        """Enter or Esc goes back to the main menu."""
        if action in (Action.CONFIRM, Action.BACK):
            self.next = Next.MAIN_MENU

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the title and the message, cut into lines."""
        text = self.ctx.text
        screen.fill(BLACK)
        text.draw(screen, "SOMETHING WENT WRONG", 52, YELLOW, (380, 150))
        for index, line in enumerate(textwrap.wrap(self.message, 60)[:8]):
            text.draw(screen, line, 28, WHITE, (380, 240 + index * 32))
        draw_footer(screen, text, "Enter or Esc to go back")
