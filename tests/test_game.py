"""Tests for the game rules, on small hand-made mazes."""
import random

import pytest

from pacman.action import Action
from pacman.game import Game, GameSettings, GameStatus
from pacman.grid import Direction, Grid

# 3x3 maze with no inner walls (wall bits: N=1, E=2, S=4, W=8):
#   +---+---+---+
#   |           |
#   +   +   +   +
#   |           |
#   +   +   +   +
#   |           |
#   +---+---+---+
OPEN_3X3 = [
    [9, 1, 3],
    [8, 0, 2],
    [12, 4, 6],
]


def make_game(cells: list[list[int]]) -> Game:
    """Create a game whose every level uses the given maze, no ghosts.

    These tests check the other rules; the ghosts are in test_ghost.py
    (on a 3x3 maze they would catch the player at once).
    """
    game = Game(GameSettings(), lambda level: Grid(cells), random.Random(1))
    game.ghosts = []
    return game


def test_new_game_initial_state() -> None:
    """A new game starts at level 1 with full lives and no score."""
    game = make_game(OPEN_3X3)
    assert game.status == GameStatus.PLAYING
    assert game.score == 0
    assert game.lives == 3
    assert game.level == 1
    assert game.time_left == 90.0


def test_dots_and_player_placement() -> None:
    """Supers in the corners, player in the center, pacgums elsewhere."""
    game = make_game(OPEN_3X3)
    assert game.player.position == (1, 1)
    assert game.super_pacgums == {(0, 0), (2, 0), (2, 2), (0, 2)}
    assert game.pacgums == {(1, 0), (0, 1), (2, 1), (1, 2)}


def test_player_starts_left_of_blocked_center() -> None:
    """If the center is a solid block, the player starts one cell left."""
    # 4x3 maze whose center cell (2, 1) is a solid block (15).
    cells = [
        [9, 1, 5, 3],
        [10, 10, 15, 10],
        [12, 4, 5, 6],
    ]
    game = make_game(cells)
    assert game.player.position == (1, 1)
    assert (2, 1) not in game.pacgums


def test_eating_a_pacgum() -> None:
    """Walking onto a pacgum removes it and adds its points."""
    game = make_game(OPEN_3X3)
    game.update(1.0, Action.RIGHT)  # center -> (2, 1), then the wall
    assert (2, 1) not in game.pacgums
    assert game.score == 10


def test_eating_a_super_pacgum() -> None:
    """Walking onto a corner removes the super-pacgum and adds 50."""
    game = make_game(OPEN_3X3)
    game.update(1.0, Action.RIGHT)  # eats (2, 1): +10
    game.update(1.0, Action.UP)     # eats (2, 0): +50
    assert (2, 0) not in game.super_pacgums
    assert game.score == 60


def test_eating_everything_wins_the_level() -> None:
    """The level is won once every pacgum and super-pacgum is eaten."""
    game = make_game(OPEN_3X3)
    # Walk around the border: every cell except the center.
    for action in (Action.RIGHT, Action.UP, Action.LEFT, Action.DOWN,
                   Action.RIGHT):
        game.update(1.0, action)
    assert game.pacgums == set()
    assert game.super_pacgums == set()
    assert game.score == 4 * 10 + 4 * 50
    assert game.status == GameStatus.LEVEL_WON


def test_no_update_after_level_won() -> None:
    """Once the level is won, update() changes nothing."""
    game = make_game(OPEN_3X3)
    game.pacgums = {(2, 1)}
    game.super_pacgums = set()
    game.update(1.0, Action.RIGHT)
    assert game.status == GameStatus.LEVEL_WON
    position = game.player.position
    game.update(1.0, Action.LEFT)
    assert game.player.position == position


def test_next_level_keeps_score_and_lives() -> None:
    """After a won level, the next one starts with the same score/lives."""
    game = make_game(OPEN_3X3)
    game.pacgums = {(2, 1)}
    game.super_pacgums = set()
    game.update(1.0, Action.RIGHT)
    game.lives = 2
    game.next_level()
    game.ghosts = []
    assert game.level == 2
    assert game.status == GameStatus.PLAYING
    assert game.score == 10
    assert game.lives == 2
    assert game.player.position == (1, 1)
    assert len(game.pacgums) == 4


def test_victory_after_last_level() -> None:
    """Winning the last level ends the game with VICTORY."""
    game = Game(GameSettings(level_count=1), lambda level: Grid(OPEN_3X3),
                random.Random(1))
    game.status = GameStatus.LEVEL_WON
    game.next_level()
    assert game.status == GameStatus.VICTORY


def test_next_level_only_when_won() -> None:
    """next_level does nothing while the level is still being played."""
    game = make_game(OPEN_3X3)
    game.next_level()
    assert game.level == 1


def test_timer_counts_down() -> None:
    """Each update takes dt seconds off the level timer."""
    game = make_game(OPEN_3X3)
    game.update(1.0, None)
    assert game.time_left == 89.0
    game.update(0.1, None)
    assert game.time_left == pytest.approx(88.9)


def test_timer_frozen_when_not_playing() -> None:
    """The timer does not run after the level is won."""
    game = make_game(OPEN_3X3)
    game.status = GameStatus.LEVEL_WON
    game.update(5.0, None)
    assert game.time_left == 90.0


def test_timeout_costs_a_life_and_keeps_dots() -> None:
    """Running out of time: one life less, back to start, timer reset."""
    game = Game(GameSettings(level_max_time=2.0),
                lambda level: Grid(OPEN_3X3), random.Random(1))
    game.ghosts = []  # only the timer is tested here
    game.update(1.0, Action.RIGHT)  # eats (2, 1), 1 s left
    game.update(1.0, None)          # time runs out
    assert game.lives == 2
    assert game.status == GameStatus.PLAYING
    assert game.time_left == 2.0
    assert game.player.position == (1, 1)
    assert game.player.direction is None
    assert (2, 1) not in game.pacgums
    assert game.score == 10


def test_timeout_on_last_life_is_game_over() -> None:
    """Running out of time with one life left ends the game."""
    game = Game(GameSettings(lives=1, level_max_time=1.0),
                lambda level: Grid(OPEN_3X3), random.Random(1))
    game.update(1.0, None)
    assert game.lives == 0
    assert game.status == GameStatus.GAME_OVER
    assert game.time_left == 0


def test_timer_resets_on_next_level() -> None:
    """A new level starts with the full time again."""
    game = make_game(OPEN_3X3)
    game.pacgums = {(2, 1)}
    game.super_pacgums = set()
    game.update(1.0, Action.RIGHT)  # wins after 1 s
    assert game.time_left == 89.0
    game.next_level()
    assert game.time_left == 90.0


def test_direction_input_is_buffered() -> None:
    """A movement action is stored as the player's next direction."""
    game = make_game(OPEN_3X3)
    game.update(1 / 60, Action.LEFT)
    assert game.player.next_direction == Direction.LEFT
    game.update(1 / 60, None)
    assert game.player.next_direction == Direction.LEFT
