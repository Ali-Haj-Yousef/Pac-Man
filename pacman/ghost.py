"""A ghost: its state and smooth movement. The decisions are in ghost_ai."""
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Callable

from pacman.grid import Direction, Grid, Position


class GhostMode(Enum):
    """What a ghost is doing."""

    CHASE = auto()       # normal: hunts Pac-Man
    FRIGHTENED = auto()  # after a super-pacgum: flees and can be eaten
    EATEN = auto()       # gone, waiting to come back to its corner


class Personality(Enum):
    """How a ghost chases (one of each in a game)."""

    CHASER = auto()    # goes straight for Pac-Man
    AMBUSHER = auto()  # aims a few cells ahead of him
    WANDERER = auto()  # unpredictable: sometimes chases, sometimes roams
    SHY = auto()       # chases from far away, goes home when close


# Picks the direction to take from the center of the ghost's cell.
Chooser = Callable[["Ghost"], Direction | None]


@dataclass
class Ghost:
    """One ghost.

    Position, direction and progress mean the same as for Player: the
    ghost has covered `progress` of the way from `position` to the next
    cell in `direction`.

    Attributes:
        home: The corner cell where it starts and respawns.
        personality: How it behaves while chasing.
        position: The cell the ghost last left (or is standing in).
        direction: Where it is moving (None = standing).
        progress: Fraction of the way to the next cell, from 0 to 1.
        mode: Chasing, frightened or eaten.
        respawn_timer: Seconds left before an eaten ghost comes back.
    """

    home: Position
    personality: Personality
    position: Position = field(init=False)
    direction: Direction | None = field(init=False)
    progress: float = field(init=False)
    mode: GhostMode = field(init=False)
    respawn_timer: float = field(init=False)

    def __post_init__(self) -> None:
        """Start in the home corner."""
        self.reset()

    def reset(self) -> None:
        """Go back to the corner, calm."""
        self.position = self.home
        self.direction = None
        self.progress = 0.0
        self.mode = GhostMode.CHASE
        self.respawn_timer = 0.0

    @property
    def exact_position(self) -> tuple[float, float]:
        """Position in cells, including the part of the current step."""
        x, y = float(self.position[0]), float(self.position[1])
        if self.direction is not None:
            x += self.direction.dx * self.progress
            y += self.direction.dy * self.progress
        return (x, y)

    def frighten(self) -> None:
        """Become edible and turn around (eaten ghosts are not affected)."""
        if self.mode == GhostMode.EATEN:
            return
        self.mode = GhostMode.FRIGHTENED
        if self.direction is not None and self.progress > 0:
            self.position = self.direction.step(self.position)
            self.direction = self.direction.opposite
            self.progress = 1 - self.progress

    def calm_down(self) -> None:
        """End of the frightened time."""
        if self.mode == GhostMode.FRIGHTENED:
            self.mode = GhostMode.CHASE

    def eat(self, respawn_delay: float) -> None:
        """Pac-Man ate it: disappear for respawn_delay seconds."""
        self.mode = GhostMode.EATEN
        self.respawn_timer = respawn_delay
        self.position = self.home
        self.direction = None
        self.progress = 0.0

    def tick(self, dt: float) -> bool:
        """Run the respawn timer of an eaten ghost.

        Args:
            dt: Seconds since the last update.

        Returns:
            True if the ghost is free to move.
        """
        if self.mode == GhostMode.EATEN:
            self.respawn_timer -= dt
            if self.respawn_timer <= 0:
                self.reset()
            return False
        return True

    def advance(self, grid: Grid, dt: float, speed: float,
                choose: Chooser) -> None:
        """Move along the maze for dt seconds.

        Args:
            grid: The maze to move in.
            dt: Seconds since the last update.
            speed: Movement speed in cells per second.
            choose: Called at each cell center to pick the way.
        """
        remaining = speed * dt
        while remaining > 0:
            if self.progress == 0:
                self.direction = choose(self)
                x, y = self.position
                if (self.direction is not None
                        and not grid.can_move(x, y, self.direction)):
                    self.direction = None
            if self.direction is None:
                return
            distance_to_next = 1 - self.progress
            if remaining < distance_to_next:
                self.progress += remaining
                return
            remaining -= distance_to_next
            self.position = self.direction.step(self.position)
            self.progress = 0.0
