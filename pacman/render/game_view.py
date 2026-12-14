"""Draw a running game: maze, dots, ghosts and Pac-Man.

The HUD above the maze and the cheat bar below it belong to the scene.
"""

import pygame

from pacman.game import Game
from pacman.grid import Direction, Grid
from pacman.render.ghost_view import GhostSprites, draw_ghosts
from pacman.render.maze_view import MazeView
from pacman.render.tiles import make_pacman_tile

HUD_HEIGHT = 40
# Strip below the maze for the cheat mode information.
FOOTER_HEIGHT = 44
MAX_CELL_SIZE = 40
MIN_CELL_SIZE = 12
# Mouth opening for each chomp frame, in degrees.
MOUTH_FRAMES = (70.0, 35.0, 5.0, 35.0)


def pick_cell_size(grid: Grid) -> int:
    """Choose the largest cell size that fits the maze on the screen.

    Uses the desktop size (not the current window's), so it works the
    same before and after the window is opened.

    Args:
        grid: The maze to show.

    Returns:
        A cell size in pixels between MIN_CELL_SIZE and MAX_CELL_SIZE.
    """
    desktop_w, desktop_h = pygame.display.get_desktop_sizes()[0]
    usable_w = int(desktop_w * 0.9)
    usable_h = int(desktop_h * 0.9) - HUD_HEIGHT - FOOTER_HEIGHT
    fit = min(usable_w // grid.width, usable_h // grid.height)
    return max(MIN_CELL_SIZE, min(MAX_CELL_SIZE, fit))


class PacmanSprites:
    """All Pac-Man images (4 directions x chomp frames), built once."""

    def __init__(self, cell_size: int) -> None:
        """Draw every Pac-Man image for the given cell size."""
        self.cell_size = cell_size
        radius = max(3, int(cell_size * 0.4))
        self.frames: dict[tuple[Direction, int], pygame.Surface] = {}
        for direction in Direction:
            for index, mouth in enumerate(MOUTH_FRAMES):
                self.frames[(direction, index)] = make_pacman_tile(
                    cell_size, radius, direction, mouth)

    def get(self, facing: Direction, progress: float,
            moving: bool) -> pygame.Surface:
        """Return the image to draw for this frame.

        The mouth opens and closes as Pac-Man moves through a cell; it
        stays half open when he is standing still.
        """
        if not moving:
            return self.frames[(facing, 1)]
        index = int(progress * len(MOUTH_FRAMES)) % len(MOUTH_FRAMES)
        return self.frames[(facing, index)]


class GameView:
    """Everything needed to draw one game, rebuilt when a level starts."""

    def __init__(self, game: Game) -> None:
        """Prepare the drawing for the game's current level."""
        self.game = game
        self.facing = Direction.RIGHT
        cell_size = pick_cell_size(game.grid)
        self.sprites = PacmanSprites(cell_size)
        self.ghost_sprites = GhostSprites(cell_size)
        self.maze = MazeView(game.grid, cell_size, top_offset=HUD_HEIGHT)

    def _prepare(self, grid: Grid) -> None:
        """Set up a new level's maze; rebuild sprites if the size changed."""
        cell_size = pick_cell_size(grid)
        if self.sprites.cell_size != cell_size:
            self.sprites = PacmanSprites(cell_size)
            self.ghost_sprites = GhostSprites(cell_size)
        self.maze = MazeView(grid, cell_size, top_offset=HUD_HEIGHT)

    @property
    def window_size(self) -> tuple[int, int]:
        """Window size needed for this level (HUD, maze and footer)."""
        maze_w, maze_h = self.maze.pixel_size
        return (maze_w, maze_h + HUD_HEIGHT + FOOTER_HEIGHT)

    def follow(self) -> None:
        """Keep up with the game: new level maze, Pac-Man's facing.

        Call once per frame after the game was updated.
        """
        if self.game.grid is not self.maze.grid:  # a new level started
            self._prepare(self.game.grid)
            self.facing = Direction.RIGHT
        if self.game.player.direction is not None:
            # When he stops at a wall he keeps facing the same way.
            self.facing = self.game.player.direction

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the maze, the remaining dots, the ghosts and Pac-Man."""
        game = self.game
        self.maze.draw(screen, game.pacgums, game.super_pacgums)
        draw_ghosts(screen, game, self.maze, self.ghost_sprites)
        player = game.player
        moving = player.direction is not None
        image = self.sprites.get(self.facing, player.progress, moving)
        screen.blit(image, self.maze.to_pixels(*player.exact_position))
