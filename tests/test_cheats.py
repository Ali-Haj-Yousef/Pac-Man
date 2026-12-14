"""Tests for the cheat mode and the pacgum count setting."""
import random

from pacman.action import Action
from pacman.game import Game, GameSettings, GameStatus
from pacman.grid import Grid


def make_game(**settings: float) -> Game:
    """A game on a generated maze."""
    grid = Grid.generate(14, 10, 42)
    return Game(GameSettings(**settings),  # type: ignore[arg-type]
                lambda level: grid, random.Random(1))


def test_cheats_need_cheat_mode() -> None:
    """Cheat keys do nothing until cheat mode is on."""
    game = make_game()
    game.apply_cheat(Action.CHEAT_EXTRA_LIFE)
    assert game.lives == 3


def test_every_cheat() -> None:
    """Toggles flip, one-shot cheats act, switching off clears all."""
    game = make_game()
    game.apply_cheat(Action.TOGGLE_CHEATS)
    for action in (Action.CHEAT_INVINCIBLE, Action.CHEAT_FREEZE,
                   Action.CHEAT_SPEED, Action.CHEAT_EXTRA_LIFE,
                   Action.CHEAT_MORE_TIME):
        game.apply_cheat(action)
    assert game.cheats.invincible and game.cheats.freeze
    assert game.cheats.speed_factor > 1
    assert game.lives == 4
    assert game.time_left == 120
    game.apply_cheat(Action.CHEAT_LOSE_LIFE)
    assert game.lives == 3
    game.apply_cheat(Action.TOGGLE_CHEATS)
    assert not (game.cheats.invincible or game.cheats.freeze)


def test_invincible_survives_timeout() -> None:
    """With invincibility the timer restarts without costing a life."""
    game = make_game(level_max_time=1.0)
    game.apply_cheat(Action.TOGGLE_CHEATS)
    game.apply_cheat(Action.CHEAT_INVINCIBLE)
    game.update(2.0, None)
    assert game.lives == 3
    assert game.time_left == 1.0


def test_skipping_all_levels_wins() -> None:
    """Level skip reaches the victory state."""
    game = make_game()
    game.apply_cheat(Action.TOGGLE_CHEATS)
    for _ in range(10):
        game.apply_cheat(Action.CHEAT_NEXT_LEVEL)
        game.next_level()
    assert game.status == GameStatus.VICTORY


def test_pacgum_count() -> None:
    """pacgum limits the dots; 0 fills every corridor cell."""
    assert len(make_game(pacgum_count=42).pacgums) == 42
    full = len(make_game().pacgums)
    assert full > 42
    assert len(make_game(pacgum_count=2000).pacgums) == full
