"""Game rules and state. No pygame here: everything is testable headless.

The GUI calls update(dt, action) every frame and only reads the public
attributes to draw. Time only comes from dt, and randomness only from
the rng passed in, so tests are fast and reproducible.
"""

import math
import random
from dataclasses import dataclass
from enum import Enum, auto
from typing import Callable

from pacman.action import Action, to_direction
from pacman.cheats import MAX_CHEAT_LIVES, TIME_BONUS, Cheats
from pacman.ghost import Ghost, GhostMode, Personality
from pacman.ghost_ai import choose_direction
from pacman.grid import Grid, Position
from pacman.player import Player

# Returns the maze for a level number (1, 2, ...). The real one calls
# Grid.generate (seed 42 for level 1, random after); tests pass their own.
LevelProvider = Callable[[int], Grid]

# Frightened ghosts are slower, so that they can be caught.
FRIGHTENED_SPEED_FACTOR = 0.6
# Pac-Man and a ghost touch when closer than this (in cells).
TOUCH_DISTANCE = 0.5
# Longest distance anyone may cover between two collision checks, so
# that Pac-Man and a ghost can never pass through each other.
MAX_STEP = 0.25


class GameStatus(Enum):
    """Where the game is. The GUI picks the screen to show from this."""

    PLAYING = auto()
    LEVEL_WON = auto()
    GAME_OVER = auto()
    VICTORY = auto()


@dataclass(frozen=True)
class GameSettings:
    """Rule values, filled from the config file (see pacman/config.py)."""

    lives: int = 3
    level_count: int = 10
    level_max_time: float = 90.0
    player_speed: float = 6.0
    ghost_speed: float = 4.0
    frightened_time: float = 7.0
    ghost_respawn_delay: float = 5.0
    points_per_pacgum: int = 10
    points_per_super_pacgum: int = 50
    points_per_ghost: int = 200
    # Number of pacgums per level; 0 means one in every corridor cell.
    pacgum_count: int = 0


class Game:
    """One game, from level 1 until victory or game over."""

    # Set by _start_level (once per level), declared here for typing.
    grid: Grid
    start: Position
    time_left: float
    player: Player
    pacgums: set[Position]
    super_pacgums: set[Position]
    ghosts: list[Ghost]
    frightened_left: float

    def __init__(self, settings: GameSettings, make_grid: LevelProvider,
                 rng: random.Random) -> None:
        """Start a new game at level 1.

        Args:
            settings: Rule values (lives, points, time limit...).
            make_grid: Function returning the maze for a level number.
            rng: Random generator used for all game randomness.
        """
        self.settings = settings
        self.make_grid = make_grid
        self.rng = rng
        self.score = 0
        self.lives = settings.lives
        self.level = 1
        self.cheats = Cheats()  # kept from one level to the next
        self.status = GameStatus.PLAYING
        self._start_level(1)

    def _start_level(self, level: int) -> None:
        """Load the maze for a level and place the player, ghosts and dots.

        Score and lives are kept (they carry over between levels).
        """
        self.level = level
        self.grid = self.make_grid(level)
        self.time_left = self.settings.level_max_time
        self.start = self._find_player_start()
        self.player = Player(position=self.start)
        self.super_pacgums = set(self.grid.corners())
        self.pacgums = self._place_pacgums()
        self.ghosts = [
            Ghost(corner, personality)
            for corner, personality in zip(self.grid.corners(),
                                           Personality)]
        self.frightened_left = 0.0
        self.status = GameStatus.PLAYING

    def _place_pacgums(self) -> set[Position]:
        """Choose the cells that get a pacgum.

        Every open cell except the corners and the start, or only
        `pacgum_count` random ones if the config asks for fewer.
        """
        free = sorted(set(self.grid.open_cells())
                      - self.super_pacgums - {self.start})
        count = self.settings.pacgum_count
        if 0 < count < len(free):
            return set(self.rng.sample(free, count))
        return set(free)

    def next_level(self) -> None:
        """Go to the next level after LEVEL_WON, or to VICTORY after the last.

        Does nothing if the current level is not won.
        """
        if self.status != GameStatus.LEVEL_WON:
            return
        if self.level >= self.settings.level_count:
            self.status = GameStatus.VICTORY
        else:
            self._start_level(self.level + 1)

    def _lose_life(self) -> None:
        """Take one life; restart everyone, or end the game at 0.

        Eaten dots stay eaten. Used when a ghost catches Pac-Man and when
        the timer runs out.
        """
        self.lives -= 1
        if self.lives <= 0:
            self.status = GameStatus.GAME_OVER
            return
        self.player = Player(position=self.start)
        self.time_left = self.settings.level_max_time
        self.frightened_left = 0.0
        for ghost in self.ghosts:
            ghost.reset()

    def _find_player_start(self) -> Position:
        """Return the cell where the player starts: the maze center.

        For even widths the center falls inside the '42' pattern; the
        middle column of the pattern (one cell to the left) is always
        open. Tested on 3393 mazes: the left cell was open every time.
        The last fallback is only a safety net and should never be used.
        """
        x, y = self.grid.width // 2, self.grid.height // 2
        for candidate in ((x, y), (x - 1, y)):
            if not self.grid.is_blocked(*candidate):
                return candidate
        return self.grid.open_cells()[0]

    def update(self, dt: float, action: Action | None) -> None:
        """Advance the game by dt seconds.

        Args:
            dt: Seconds since the last update.
            action: The player's input this frame, or None.
        """
        if self.status != GameStatus.PLAYING:
            return
        self.time_left = max(0.0, self.time_left - dt)
        if self.time_left == 0:
            self._time_up()
            return
        direction = to_direction(action)
        if direction is not None:
            self.player.next_direction = direction
        # Move in small steps so that no collision can be skipped.
        fastest = max(
            self.settings.player_speed * self.cheats.speed_factor,
            self.settings.ghost_speed)
        steps = max(1, math.ceil(dt * fastest / MAX_STEP))
        for _ in range(steps):
            if not self._step(dt / steps):
                return

    def _time_up(self) -> None:
        """Running out of time costs a life, like being caught."""
        if self.cheats.invincible:
            self.time_left = self.settings.level_max_time
        else:
            self._lose_life()

    def _step(self, dt: float) -> bool:
        """One small step of the game.

        Returns:
            False if the rest of the frame must be skipped (level won or
            a life lost).
        """
        self._count_down_frightened(dt)
        arrived = self.player.advance(
            self.grid, dt,
            self.settings.player_speed * self.cheats.speed_factor)
        self._eat(arrived)
        if self.status != GameStatus.PLAYING:
            return False
        self._move_ghosts(dt)
        return self._check_collisions()

    def _eat(self, cells: list[Position]) -> None:
        """Eat the dots on the cells Pac-Man arrived at."""
        for cell in cells:
            if cell in self.pacgums:
                self.score += self.settings.points_per_pacgum
                self.pacgums.remove(cell)
            elif cell in self.super_pacgums:
                self.score += self.settings.points_per_super_pacgum
                self.super_pacgums.remove(cell)
                self._frighten_ghosts()
            if not (self.pacgums or self.super_pacgums):
                self.status = GameStatus.LEVEL_WON
                return

    def _frighten_ghosts(self) -> None:
        """Make the ghosts edible (or restart the time if they are)."""
        self.frightened_left = self.settings.frightened_time
        for ghost in self.ghosts:
            ghost.frighten()

    def _count_down_frightened(self, dt: float) -> None:
        """Calm the ghosts down when the frightened time is over."""
        if self.frightened_left <= 0:
            return
        self.frightened_left = max(0.0, self.frightened_left - dt)
        if self.frightened_left == 0:
            for ghost in self.ghosts:
                ghost.calm_down()

    def _move_ghosts(self, dt: float) -> None:
        """Run the ghosts' timers and move those that are free."""
        for ghost in self.ghosts:
            if not ghost.tick(dt) or self.cheats.freeze:
                continue
            speed = self.settings.ghost_speed
            if ghost.mode == GhostMode.FRIGHTENED:
                speed *= FRIGHTENED_SPEED_FACTOR
            ghost.advance(
                self.grid, dt, speed,
                lambda g: choose_direction(g, self.grid, self.player,
                                           self.rng))

    def _check_collisions(self) -> bool:
        """Eat or be eaten when Pac-Man touches a ghost.

        Returns:
            False if Pac-Man lost a life.
        """
        x, y = self.player.exact_position
        for ghost in self.ghosts:
            if ghost.mode == GhostMode.EATEN:
                continue
            ghost_x, ghost_y = ghost.exact_position
            if math.hypot(ghost_x - x, ghost_y - y) >= TOUCH_DISTANCE:
                continue
            if ghost.mode == GhostMode.FRIGHTENED:
                self.score += self.settings.points_per_ghost
                ghost.eat(self.settings.ghost_respawn_delay)
            elif not self.cheats.invincible:
                self._lose_life()
                return False
        return True

    def apply_cheat(self, action: Action) -> None:
        """Run a cheat key. Does nothing unless a level is being played,
        and (except for the on/off key) unless cheat mode is on.

        Args:
            action: One of the actions in CHEAT_ACTIONS.
        """
        if self.status != GameStatus.PLAYING:
            return
        if action == Action.TOGGLE_CHEATS:
            self.cheats.toggle_mode()
        if not self.cheats.enabled:
            return
        if action == Action.CHEAT_INVINCIBLE:
            self.cheats.invincible = not self.cheats.invincible
        elif action == Action.CHEAT_FREEZE:
            self.cheats.freeze = not self.cheats.freeze
        elif action == Action.CHEAT_SPEED:
            self.cheats.speed = not self.cheats.speed
        elif action == Action.CHEAT_NEXT_LEVEL:
            self.status = GameStatus.LEVEL_WON
        elif action == Action.CHEAT_EXTRA_LIFE:
            self.lives = min(MAX_CHEAT_LIVES, self.lives + 1)
        elif action == Action.CHEAT_MORE_TIME:
            self.time_left += TIME_BONUS
        elif action == Action.CHEAT_LOSE_LIFE:
            self._lose_life()
