"""The game itself (with the HUD) and the pause menu drawn over it."""
import math
from typing import Callable

import pygame

from pacman.action import CHEAT_ACTIONS, Action
from pacman.game import Game, GameStatus
from pacman.render.game_view import FOOTER_HEIGHT, HUD_HEIGHT, GameView
from pacman.render.scenes.base import (BLACK, GREY, WHITE, YELLOW,
                                       AppContext, Next, OptionList, Scene)

# Seconds a message ("LEVEL 1 COMPLETE!", "GAME OVER") stays on screen.
BANNER_TIME = 1.5


class PlayScene(Scene):
    """Runs a Game: input, update, maze, Pac-Man and the HUD."""

    def __init__(self, ctx: AppContext, game: Game) -> None:
        """Start showing a new game."""
        super().__init__(ctx)
        self.game = game
        self.view = GameView(game)
        self.pending: Action | None = None
        self.banner = ""
        self.banner_left = 0.0
        self.after_banner: Callable[[], None] = self._noop
        self.lives_seen = game.lives
        self._show_banner("READY!", self._noop)

    def window_size(self) -> tuple[int, int]:
        """Maze + HUD; changes when a level has another maze size."""
        return self.view.window_size

    def handle_key(self, action: Action | None, char: str) -> None:
        """P or Esc pauses, cheats act at once, moves wait for update."""
        if action in (Action.PAUSE, Action.BACK):
            self.next = Next.PAUSE
        elif action in CHEAT_ACTIONS:
            self.game.apply_cheat(action)
        elif action is not None:
            self.pending = action

    def update(self, dt: float) -> None:
        """Advance the game, or wait while a message is shown."""
        if self.banner_left > 0:
            self.banner_left -= dt
            if self.banner_left <= 0:
                self.banner = ""
                self.after_banner()
            self.view.follow()
            return
        if self.game.status == GameStatus.PLAYING:
            self.game.update(dt, self.pending)
            self.pending = None
        if self.game.status == GameStatus.LEVEL_WON:
            self._show_banner(f"LEVEL {self.game.level} COMPLETE!",
                              self._next_level)
        elif self.game.status == GameStatus.GAME_OVER:
            self._show_banner("GAME OVER", self._end)
        elif self.game.lives < self.lives_seen:
            self._show_banner("LIFE LOST - READY!", self._noop)
        self.lives_seen = self.game.lives
        self.view.follow()

    def _show_banner(self, message: str,
                     then: Callable[[], None]) -> None:
        """Show a message for BANNER_TIME seconds, then call then()."""
        self.banner = message
        self.banner_left = BANNER_TIME
        self.after_banner = then

    def _next_level(self) -> None:
        """After 'level complete': next level, or the end after the last."""
        self.game.next_level()
        if self.game.status == GameStatus.VICTORY:
            self._end()
        else:
            self._show_banner("READY!", self._noop)

    def _end(self) -> None:
        """Go to the game over / victory screen."""
        self.next = Next.END

    def _noop(self) -> None:
        """Placeholder until a banner is shown."""

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the game, the HUD and the current message, if any."""
        screen.fill(BLACK)
        self.view.draw(screen)
        self._draw_hud(screen)
        self._draw_cheat_bar(screen)
        if self.banner:
            width, height = screen.get_size()
            self.ctx.text.draw(screen, self.banner, 54, YELLOW,
                               (width // 2, (height // 2) - 80))

    def _draw_cheat_bar(self, screen: pygame.Surface) -> None:
        """Below the maze: the cheat keys and which ones are on."""
        cheats = self.game.cheats
        text = self.ctx.text
        width, height = screen.get_size()
        middle = height - FOOTER_HEIGHT // 2
        if not cheats.enabled:
            text.draw(screen, "P: pause    C: cheat mode", 22, GREY,
                      (width // 2, middle))
            return
        invincible, freeze, speed = (
            "ON" if flag else "off"
            for flag in (cheats.invincible, cheats.freeze, cheats.speed))
        lines = (f"I invincible {invincible}   F freeze {freeze}   "
                 f"B speed {speed}",
                 "N next level   L +life   T +time   K lose life   C off")
        for line, offset in zip(lines, (-9, 10)):
            text.draw(screen, line, 20, YELLOW, (width // 2, middle + offset))

    def _draw_hud(self, screen: pygame.Surface) -> None:
        """Score, level, lives and time in the strip above the maze."""
        game = self.game
        text = self.ctx.text
        width = screen.get_width()
        middle = HUD_HEIGHT // 2
        text.draw(screen, f"SCORE {game.score}", 28, WHITE,
                  (10, middle), anchor="midleft")
        text.draw(screen,
                  f"LEVEL {game.level}/{game.settings.level_count}", 28,
                  YELLOW, (width // 2, middle))
        # Rounded up, so the HUD shows 1 until the time is really over.
        seconds = math.ceil(game.time_left)
        text.draw(screen, f"LIVES {game.lives}   TIME {seconds}", 28,
                  WHITE, (width - 10, middle), anchor="midright")


class PauseScene(Scene):
    """The frozen game, darkened, with Resume / Main Menu."""

    def __init__(self, ctx: AppContext, play: PlayScene) -> None:
        """Pause the given game (it is simply not updated meanwhile)."""
        super().__init__(ctx)
        self.play = play
        self.menu = OptionList(["Resume", "Main Menu"])

    def window_size(self) -> tuple[int, int]:
        """Same window as the paused game."""
        return self.play.window_size()

    def handle_key(self, action: Action | None, char: str) -> None:
        """P or Esc resumes; Enter chooses an option."""
        if action in (Action.PAUSE, Action.BACK):
            self.next = Next.RESUME
            return
        chosen = self.menu.handle(action)
        if chosen == 0:
            self.next = Next.RESUME
        elif chosen == 1:
            self.next = Next.MAIN_MENU

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the game, a dark transparent layer, then the menu."""
        self.play.draw(screen)
        shade = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 170))
        screen.blit(shade, (0, 0))
        width, height = screen.get_size()
        self.ctx.text.draw(screen, "PAUSED", 70, YELLOW,
                           (width // 2, height // 2 - 80))
        self.menu.draw(screen, self.ctx.text, center_x=width // 2,
                       top=height // 2, spacing=50, size=38)
        self.ctx.text.draw(screen, "P or Esc to resume", 22, GREY,
                           (width // 2, height // 2 + 110))
