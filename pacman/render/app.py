"""The window and main loop: sends keys to the current scene, updates and
draws it, and switches scenes when one asks for it (scene.next)."""

import sys

import pygame

from pacman.game import GameStatus
from pacman.grid import MazeGenerationError
from pacman.render.keys import action_for_key
from pacman.render.scenes.base import AppContext, Next, Scene
from pacman.render.scenes.end import EndScene
from pacman.render.scenes.menus import (ErrorScene, HighscoresScene,
                                        InstructionsScene, MainMenuScene)
from pacman.render.scenes.play import PauseScene, PlayScene

FPS = 60
# Longest step allowed in one frame (e.g. after the window froze).
MAX_DT = 0.1


class App:
    """Owns the current scene and the paused game, if any."""

    def __init__(self, ctx: AppContext) -> None:
        """Start on the main menu."""
        self.ctx = ctx
        self.scene: Scene = MainMenuScene(ctx)
        # The game in progress, kept while paused so it can be resumed.
        self.play: PlayScene | None = None
        self.running = True
        # Set by run_app; stays None in scripted runs (no sound).

    def switch(self, target: Next) -> None:
        """Build the scene a scene asked for (the only place doing so)."""
        ctx = self.ctx
        if target == Next.QUIT:
            self.running = False
        elif target == Next.MAIN_MENU:
            self.play = None
            self.scene = MainMenuScene(ctx)
        elif target == Next.HIGHSCORES:
            self.scene = HighscoresScene(ctx)
        elif target == Next.INSTRUCTIONS:
            self.scene = InstructionsScene(ctx)
        elif target == Next.NEW_GAME:
            self.play = PlayScene(ctx, ctx.new_game())
            self.scene = self.play
        elif target == Next.PAUSE and self.play is not None:
            self.scene = PauseScene(ctx, self.play)
        elif target == Next.RESUME and self.play is not None:
            self.play.next = None
            self.scene = self.play
        elif target == Next.END and self.play is not None:
            game = self.play.game
            won = game.status == GameStatus.VICTORY
            self.play = None
            self.scene = EndScene(ctx, game.score, won)

    def handle_events(self) -> None:
        """Send key presses to the scene; closing the window quits."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                action = action_for_key(event.key)
                # While typing a name, M is just a letter.
                self.scene.handle_key(action, event.unicode)

    def frame(self, screen: pygame.Surface, dt: float) -> pygame.Surface:
        """Run one frame; return the screen (it changes on a resize)."""
        self.handle_events()
        try:
            self.scene.update(dt)
            if self.scene.next is not None:
                target, self.scene.next = self.scene.next, None
                self.switch(target)
        except MazeGenerationError as error:
            print(f"Error: {error}", file=sys.stderr)
            self.play = None
            self.scene = ErrorScene(self.ctx, str(error))
        size = self.scene.window_size()
        if screen.get_size() != size:
            screen = pygame.display.set_mode(size)
        self.scene.draw(screen)
        pygame.display.flip()
        return screen


def run_app(ctx: AppContext) -> None:
    """Open the window and run until Exit or the window is closed."""
    # Only display and fonts: pygame.init() would also start audio,
    # which prints errors on machines without a sound card.
    pygame.display.init()
    pygame.font.init()
    try:
        app = App(ctx)
        screen = pygame.display.set_mode(app.scene.window_size())
        pygame.display.set_caption("Pac-Man")
        clock = pygame.time.Clock()
        while app.running:
            # Seconds since the last frame, capped so a frozen window
            # doesn't make the game jump forward.
            dt = min(clock.tick(FPS) / 1000, MAX_DT)
            screen = app.frame(screen, dt)
    finally:
        pygame.quit()
