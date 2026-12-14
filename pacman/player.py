"""The player (Pac-Man)."""
from dataclasses import dataclass

from pacman.grid import Direction, Grid, Position


@dataclass
class Player:
    """Pac-Man's state and movement.

    Pac-Man slides smoothly between cells: he is at the center of
    `position` when progress is 0, and has covered `progress` of the way
    to the next cell in `direction` otherwise (0 <= progress < 1).

    Attributes:
        position: The cell Pac-Man last left (or is standing in).
        direction: The direction Pac-Man is moving in (None = standing).
        next_direction: The last direction asked by the player; applied
            at the next cell center where it is open (buffered turn).
        progress: Fraction of the way to the next cell, from 0 to 1.
    """

    position: Position
    direction: Direction | None = None
    next_direction: Direction | None = None
    progress: float = 0.0

    @property
    def exact_position(self) -> tuple[float, float]:
        """Position in cells, including the part of the current step."""
        x, y = float(self.position[0]), float(self.position[1])
        if self.direction is not None:
            x += self.direction.dx * self.progress
            y += self.direction.dy * self.progress
        return (x, y)

    def advance(self, grid: Grid, dt: float,
                speed: float) -> list[Position]:
        """Move Pac-Man along the maze for dt seconds.

        Args:
            grid: The maze to move in.
            dt: Seconds since the last update.
            speed: Movement speed in cells per second.

        Returns:
            The cells Pac-Man arrived at during this update, in order,
            so the game can check them for dots.
        """
        arrived: list[Position] = []

        # Reversing is allowed at any time, even between two cells.
        if (self.direction is not None and self.progress > 0
                and self.next_direction == self.direction.opposite):
            self.position = self.direction.step(self.position)
            self.direction = self.next_direction
            self.progress = 1 - self.progress

        remaining = speed * dt
        while True:
            if self.progress == 0:
                # At a cell center: decide where to go (or stop).
                self.direction = self._choose_direction(grid)
            direction = self.direction
            if direction is None:
                return arrived
            distance_to_next = 1 - self.progress
            if remaining < distance_to_next:
                self.progress += remaining
                return arrived
            remaining -= distance_to_next
            self.position = direction.step(self.position)
            self.progress = 0.0
            arrived.append(self.position)

    def _choose_direction(self, grid: Grid) -> Direction | None:
        """Pick where to go from the center of the current cell.

        The buffered turn wins if it is open; otherwise keep going
        straight if possible; otherwise stop.
        """
        x, y = self.position
        if (self.next_direction is not None
                and grid.can_move(x, y, self.next_direction)):
            return self.next_direction
        if (self.direction is not None
                and grid.can_move(x, y, self.direction)):
            return self.direction
        return None
