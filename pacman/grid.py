"""Maze grid used by the whole game.

The maze is made of cells. Walls are thin lines on the sides of cells,
stored as bits in each cell: N=1, E=2, S=4, W=8 (bit set = wall).
A cell with all four walls (value 15) is a solid block (the '42' pattern).

The cells come from the assigned mazegenerator package, used as-is.
This is the only module that imports it.
"""
import contextlib
import io
from enum import Enum

from mazegenerator import MazeGenerator

Position = tuple[int, int]

CLOSED_CELL = 15
MIN_SIZE = 2


class MazeGenerationError(Exception):
    """Raised when the maze cannot be generated."""


class Direction(Enum):
    """The four movement directions: (column step, row step, wall bit)."""

    UP = (0, -1, 1)
    RIGHT = (1, 0, 2)
    DOWN = (0, 1, 4)
    LEFT = (-1, 0, 8)

    @property
    def dx(self) -> int:
        """Column offset of one step in this direction."""
        return self.value[0]

    @property
    def dy(self) -> int:
        """Row offset of one step in this direction."""
        return self.value[1]

    @property
    def wall_bit(self) -> int:
        """Bit that marks a wall on this side of a cell."""
        return self.value[2]

    @property
    def opposite(self) -> "Direction":
        """The direction pointing the other way (UP <-> DOWN...)."""
        return _OPPOSITES[self]

    def step(self, position: Position) -> Position:
        """Return the cell one step from position in this direction."""
        return (position[0] + self.dx, position[1] + self.dy)


_OPPOSITES = {
    Direction.UP: Direction.DOWN,
    Direction.DOWN: Direction.UP,
    Direction.LEFT: Direction.RIGHT,
    Direction.RIGHT: Direction.LEFT,
}


class Grid:
    """A maze of cells with walls between them."""

    def __init__(self, cells: list[list[int]]) -> None:
        """Create a grid from wall bits (used directly by tests).

        Args:
            cells: cells[y][x] holds the wall bits of the cell at
                column x, row y.
        """
        self._cells = cells
        self._height = len(cells)
        self._width = len(cells[0]) if cells else 0

    @classmethod
    def generate(cls, width: int, height: int, seed: int) -> "Grid":
        """Generate a maze with the mazegenerator package.

        Args:
            width: Maze width in cells (at least MIN_SIZE).
            height: Maze height in cells (at least MIN_SIZE).
            seed: Seed for a reproducible maze; 0 or less means random.

        Returns:
            The generated Grid.

        Raises:
            MazeGenerationError: If the size is too small or the
                package fails.
        """
        if width < MIN_SIZE or height < MIN_SIZE:
            raise MazeGenerationError(
                f"maze size must be at least {MIN_SIZE}x{MIN_SIZE}, "
                f"got {width}x{height}")
        try:
            # The package prints warnings to stdout; keep them quiet.
            with contextlib.redirect_stdout(io.StringIO()):
                generator = MazeGenerator(size=(width, height),
                                          perfect=False, seed=seed)
            return cls(generator.maze)
        except Exception as error:
            raise MazeGenerationError(
                f"maze generator failed: {error}") from error

    @property
    def width(self) -> int:
        """Number of cell columns."""
        return self._width

    @property
    def height(self) -> int:
        """Number of cell rows."""
        return self._height

    def in_bounds(self, x: int, y: int) -> bool:
        """Return True if (x, y) is inside the maze."""
        return 0 <= x < self._width and 0 <= y < self._height

    def is_blocked(self, x: int, y: int) -> bool:
        """Return True if the cell is a solid block or outside the maze."""
        if not self.in_bounds(x, y):
            return True
        return self._cells[y][x] == CLOSED_CELL

    def has_wall(self, x: int, y: int, direction: Direction) -> bool:
        """Return True if the cell has a wall on the given side.

        Cells outside the maze count as fully walled.
        """
        if not self.in_bounds(x, y):
            return True
        return bool(self._cells[y][x] & direction.wall_bit)

    def can_move(self, x: int, y: int, direction: Direction) -> bool:
        """Return True if one step from (x, y) in direction is allowed.

        The package always closes the outer border and the walls around
        the '42' blocks, so checking the wall is enough.
        """
        return not self.has_wall(x, y, direction)

    def neighbors(self, x: int, y: int) -> list[Position]:
        """Return the cells reachable in one step from (x, y)."""
        return [(x + d.dx, y + d.dy) for d in Direction
                if self.can_move(x, y, d)]

    def open_cells(self) -> list[Position]:
        """Return every cell that is not a solid block, row by row."""
        return [(x, y) for y in range(self._height)
                for x in range(self._width) if not self.is_blocked(x, y)]

    def corners(self) -> list[Position]:
        """Return the 4 corner cells (top-left, then clockwise)."""
        right = self._width - 1
        bottom = self._height - 1
        return [(0, 0), (right, 0), (right, bottom), (0, bottom)]
