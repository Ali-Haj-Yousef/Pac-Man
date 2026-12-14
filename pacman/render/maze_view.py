"""Draw the maze (thin walls, solid blocks) and its dots with pygame."""

from typing import Iterable
import pygame

from pacman.grid import Direction, Grid, Position
from pacman.render.tiles import (BLOCK_COLOR, WALL_COLOR, make_dot_tile,
                                 make_rect)


class MazeView:
    """Draws the static maze once, then the remaining dots every frame."""

    def __init__(self, grid: Grid, cell_size: int,
                 top_offset: int = 0) -> None:
        """Prepare the images and draw the maze background.

        Args:
            grid: The maze to draw.
            cell_size: Size of one cell in pixels.
            top_offset: Pixels left free above the maze (for the HUD).
        """
        self.grid = grid
        self.cell_size = cell_size
        self.top_offset = top_offset
        self.wall_thickness = max(1, cell_size // 14)
        length = cell_size + self.wall_thickness
        self.h_wall = make_rect(length, self.wall_thickness, WALL_COLOR)
        self.v_wall = make_rect(self.wall_thickness, length, WALL_COLOR)
        gap = max(1, cell_size // 16)
        self.block = make_rect(cell_size - gap, cell_size - gap, BLOCK_COLOR)
        self.pacgum_tile = make_dot_tile(cell_size, max(1, cell_size // 12))
        self.super_tile = make_dot_tile(cell_size, max(2, cell_size // 5))
        self.background = self._build_background()

    @property
    def pixel_size(self) -> tuple[int, int]:
        """Size of the maze area in pixels (without the HUD)."""
        return (self.grid.width * self.cell_size + self.wall_thickness,
                self.grid.height * self.cell_size + self.wall_thickness)

    def to_pixels(self, x: float, y: float) -> Position:
        """Convert a cell position to the screen pixel of its top-left.

        Positions can be fractional for characters between two cells.

        Args:
            x: Cell column (e.g. 3.5 = halfway between columns 3 and 4).
            y: Cell row.

        Returns:
            The (pixel_x, pixel_y) position on the screen.
        """
        return (round(x * self.cell_size),
                round(y * self.cell_size) + self.top_offset)

    def _build_background(self) -> pygame.Surface:
        """Draw blocks and walls onto one surface. Called once per level."""
        background = pygame.Surface(self.pixel_size)
        background.fill((0, 0, 0))
        size = self.cell_size
        for y in range(self.grid.height):
            for x in range(self.grid.width):
                px, py = x * size, y * size
                if self.grid.is_blocked(x, y):
                    offset = self.wall_thickness
                    background.blit(self.block, (px + offset, py + offset))
                    continue
                if self.grid.has_wall(x, y, Direction.UP):
                    background.blit(self.h_wall, (px, py))
                if self.grid.has_wall(x, y, Direction.DOWN):
                    background.blit(self.h_wall, (px, py + size))
                if self.grid.has_wall(x, y, Direction.LEFT):
                    background.blit(self.v_wall, (px, py))
                if self.grid.has_wall(x, y, Direction.RIGHT):
                    background.blit(self.v_wall, (px + size, py))
        return background

    def draw(self, screen: pygame.Surface, pacgums: Iterable[Position],
             super_pacgums: Iterable[Position]) -> None:
        """Draw the maze and the remaining dots onto the screen.

        Args:
            screen: The window surface.
            pacgums: Cell positions of the remaining pacgums.
            super_pacgums: Cell positions of the remaining super-pacgums.
        """
        screen.blit(self.background, (0, self.top_offset))
        for x, y in pacgums:
            screen.blit(self.pacgum_tile, self.to_pixels(x, y))
        for x, y in super_pacgums:
            screen.blit(self.super_tile, self.to_pixels(x, y))
