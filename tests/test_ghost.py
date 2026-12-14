"""Tests for the ghosts: movement, decisions and the rules around them."""
import random

import pytest

from pacman.action import Action
from pacman.game import Game, GameSettings, GameStatus
from pacman.ghost import Ghost, GhostMode, Personality
from pacman.ghost_ai import distances_from, flee, toward
from pacman.grid import Direction, Grid

# One corridor of 7 cells: (0,0) .. (6,0).
CORRIDOR = [[13, 5, 5, 5, 5, 5, 7]]


def corridor_game(**settings: float) -> Game:
    """A game on the corridor with one released chaser in cell 6."""
    game = Game(GameSettings(**settings),  # type: ignore[arg-type]
                lambda level: Grid(CORRIDOR), random.Random(1))
    game.ghosts = [Ghost((6, 0), Personality.CHASER)]
    game.pacgums = {(0, 0), (1, 0)}
    game.super_pacgums = set()
    return game


def mode_of(ghost: Ghost) -> GhostMode:
    """Read the mode (hides the earlier narrowing from mypy)."""
    return ghost.mode


def run(game: Game, seconds: float) -> None:
    """Update the game at 60 frames per second."""
    for _ in range(round(seconds * 60)):
        game.update(1 / 60, None)


def test_distances_follow_the_maze() -> None:
    """BFS counts steps through the corridor."""
    assert distances_from(Grid(CORRIDOR), (0, 0))[(6, 0)] == 6


def test_toward_and_flee() -> None:
    """Chasing goes to the target, fleeing goes away from it."""
    grid = Grid(CORRIDOR)
    rng = random.Random(1)
    assert toward(grid, (3, 0), (0, 0)) == Direction.LEFT
    assert flee(grid, (3, 0), None, (0, 0), rng) == Direction.RIGHT


def test_game_has_one_ghost_per_corner() -> None:
    """Four ghosts, four personalities, on the corners."""
    grid = Grid([[9, 1, 3], [8, 0, 2], [12, 4, 6]])
    game = Game(GameSettings(), lambda level: grid, random.Random(1))
    assert [g.position for g in game.ghosts] == grid.corners()
    assert {g.personality for g in game.ghosts} == set(Personality)


def test_chaser_catches_a_still_player() -> None:
    """Touching a ghost costs a life and sends everyone home."""
    game = corridor_game()
    while game.lives == 3 and game.time_left > 80:
        game.update(1 / 60, None)
    assert game.lives == 2
    assert game.ghosts[0].position == (6, 0)
    assert game.player.position == game.start


def test_losing_the_last_life_is_game_over() -> None:
    """No lives left ends the game."""
    game = corridor_game(lives=1)
    run(game, 1.0)
    assert game.status == GameStatus.GAME_OVER


def test_no_passing_through_in_one_long_frame() -> None:
    """A long frame is cut into steps, so they cannot swap places."""
    game = corridor_game(player_speed=20.0, ghost_speed=20.0)
    game.update(0.5, Action.RIGHT)
    assert game.lives == 2


def test_super_pacgum_frightens_then_calms() -> None:
    """Ghosts are edible for frightened_time seconds only."""
    game = corridor_game(frightened_time=1.0)
    game.cheats.enabled = game.cheats.freeze = True
    game.super_pacgums = {(2, 0)}
    game.pacgums = {(5, 0)}  # out of the way: the level stays unfinished
    game.update(0.2, Action.LEFT)
    assert game.ghosts[0].mode == GhostMode.FRIGHTENED
    run(game, 1.1)
    assert mode_of(game.ghosts[0]) == GhostMode.CHASE


def test_eating_a_ghost_then_respawn() -> None:
    """An eaten ghost gives points, vanishes, then returns home."""
    game = corridor_game(ghost_respawn_delay=1.0)
    ghost = game.ghosts[0]
    ghost.position = game.start
    ghost.mode = GhostMode.FRIGHTENED
    game.frightened_left = 5.0
    game.update(0.01, None)
    assert game.score == 200
    assert ghost.mode == GhostMode.EATEN
    game.cheats.enabled = game.cheats.freeze = True
    run(game, 1.1)
    assert mode_of(ghost) == GhostMode.CHASE
    assert ghost.position == ghost.home


def test_all_ghosts_start_together() -> None:
    """On the first frame of a level or a life, all four ghosts move."""
    grid = Grid.generate(20, 15, 42)
    game = Game(GameSettings(), lambda level: grid, random.Random(1))
    for _ in range(2):
        game.update(1 / 60, None)
        assert all(g.progress > 0 for g in game.ghosts)
        game._lose_life()


@pytest.mark.parametrize("seed", range(1, 21))
def test_ghosts_never_cross_walls(seed: int) -> None:
    """Long runs on real mazes: every ghost stays on open ways."""
    grid = Grid.generate(20, 15, seed)
    game = Game(GameSettings(), lambda level: grid, random.Random(seed))
    game.cheats.enabled = game.cheats.invincible = True
    for frame in range(900):
        game.update(1 / 60, Action.LEFT if frame % 120 < 60 else Action.UP)
        if frame == 300:
            game._frighten_ghosts()
        for ghost in game.ghosts:
            assert not grid.is_blocked(*ghost.position)
            if ghost.direction is not None:
                assert grid.can_move(*ghost.position, ghost.direction)
