"""Ghost images (built once per cell size) and how to draw the ghosts."""
import pygame

from pacman.game import Game
from pacman.ghost import Ghost, GhostMode, Personality
from pacman.grid import Direction
from pacman.render.maze_view import MazeView
from pacman.render.tiles import Color, make_ghost_tile

GHOST_COLORS: dict[Personality, Color] = {
    Personality.CHASER: (230, 40, 40),      # red
    Personality.AMBUSHER: (255, 150, 200),  # pink
    Personality.WANDERER: (0, 220, 230),    # cyan
    Personality.SHY: (255, 165, 50),        # orange
}
FRIGHTENED_COLOR: Color = (40, 60, 220)
FLASH_COLOR: Color = (235, 235, 255)
# The ghosts flash during the last seconds of the frightened time.
FLASH_TIME = 2.0
FLASHES_PER_SECOND = 5


class GhostSprites:
    """Every ghost image for one cell size."""

    def __init__(self, cell_size: int) -> None:
        """Draw all the images."""
        radius = max(3, int(cell_size * 0.4))
        self.normal = {
            (personality, look): make_ghost_tile(
                cell_size, radius, color, look)
            for personality, color in GHOST_COLORS.items()
            for look in Direction}
        self.frightened = make_ghost_tile(
            cell_size, radius, FRIGHTENED_COLOR, None)
        self.flash = make_ghost_tile(cell_size, radius, FLASH_COLOR, None)
        # Only the eyes: marks the corner where an eaten ghost will return.
        self.eyes = make_ghost_tile(cell_size, radius, None, Direction.UP)

    def get(self, ghost: Ghost, frightened_left: float) -> pygame.Surface:
        """Return the image for a ghost in its current state."""
        if ghost.mode == GhostMode.EATEN:
            return self.eyes
        if ghost.mode == GhostMode.FRIGHTENED:
            flashing = frightened_left < FLASH_TIME
            if flashing and int(frightened_left * FLASHES_PER_SECOND) % 2:
                return self.flash
            return self.frightened
        look = ghost.direction or Direction.LEFT
        return self.normal[(ghost.personality, look)]


def draw_ghosts(screen: pygame.Surface, game: Game, maze: MazeView,
                sprites: GhostSprites) -> None:
    """Draw every ghost of the game over the maze."""
    for ghost in game.ghosts:
        image = sprites.get(ghost, game.frightened_left)
        screen.blit(image, maze.to_pixels(*ghost.exact_position))
