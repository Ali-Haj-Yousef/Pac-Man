"""What every screen (scene) shares.

A scene never creates another scene: it sets `self.next` to a `Next`
value and app.py builds the next scene. This keeps every screen
transition in one place and avoids circular imports between scenes.
"""

from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path
from typing import Callable

import pygame

from pacman.action import Action
from pacman.config import Config
from pacman.game import Game
from pacman.highscore import HighscoreTable
from pacman.render.text import Color, Text

MENU_SIZE = (760, 560)

BLACK: Color = (0, 0, 0)
WHITE: Color = (255, 255, 255)
GREY: Color = (150, 150, 160)
YELLOW: Color = (255, 220, 0)
RED: Color = (230, 60, 60)


class Next(Enum):
    """Where to go next; app.py turns this into a scene."""

    MAIN_MENU = auto()
    NEW_GAME = auto()
    HIGHSCORES = auto()
    INSTRUCTIONS = auto()
    PAUSE = auto()
    RESUME = auto()
    END = auto()
    QUIT = auto()


@dataclass
class AppContext:
    """Things every scene may need, created once in pac-man.py."""

    config: Config
    highscores: HighscoreTable
    highscore_path: Path
    new_game: Callable[[], Game]
    text: Text


class Scene:
    """Base class of every screen."""

    def __init__(self, ctx: AppContext) -> None:
        """Remember the shared context; no transition requested yet."""
        self.ctx = ctx
        self.next: Next | None = None

    def window_size(self) -> tuple[int, int]:
        """Window size this scene needs (menus all use MENU_SIZE)."""
        return MENU_SIZE

    def handle_key(self, action: Action | None, char: str) -> None:
        """React to a key press.

        Args:
            action: The logical action of the key, or None if unmapped.
            char: The character the key types ('' for keys like arrows),
                used for name entry.
        """

    def update(self, dt: float) -> None:
        """Advance time-based things by dt seconds (default: nothing)."""

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the whole scene."""
        raise NotImplementedError


class OptionList:
    """A vertical menu: Up/Down to move, Enter to choose."""

    def __init__(self, options: list[str]) -> None:
        """Create the list with the first option selected."""
        self.options = options
        self.selected = 0

    def handle(self, action: Action | None) -> int | None:
        """Move the selection; return the chosen index on Enter."""
        if action == Action.UP:
            self.selected = (self.selected - 1) % len(self.options)
        elif action == Action.DOWN:
            self.selected = (self.selected + 1) % len(self.options)
        elif action == Action.CONFIRM:
            return self.selected
        return None

    def draw(self, screen: pygame.Surface, text: Text, center_x: int,
             top: int, spacing: int = 55, size: int = 40) -> None:
        """Draw the options; the selected one is yellow with arrows."""
        for index, option in enumerate(self.options):
            selected = index == self.selected
            label = f"> {option} <" if selected else option
            color = YELLOW if selected else WHITE
            text.draw(screen, label, size, color,
                      (center_x, top + index * spacing))


def draw_footer(screen: pygame.Surface, text: Text, hint: str) -> None:
    """Draw a small grey hint at the bottom of the window."""
    width, height = screen.get_size()
    text.draw(screen, hint, 22, GREY, (width // 2, height - 25))
