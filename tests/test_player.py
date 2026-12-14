"""Tests for the player's smooth movement."""
import pytest

from pacman.grid import Direction, Grid
from pacman.player import Player

# 3x3 maze with no inner walls (wall bits: N=1, E=2, S=4, W=8).
OPEN_3X3 = Grid([
    [9, 1, 3],
    [8, 0, 2],
    [12, 4, 6],
])
SPEED = 5.0  # one cell takes 0.2 s


def test_standing_still_without_input() -> None:
    """No direction asked: Pac-Man does not move."""
    player = Player(position=(1, 1))
    assert player.advance(OPEN_3X3, 1.0, SPEED) == []
    assert player.position == (1, 1)
    assert player.progress == 0


def test_moves_part_of_a_cell() -> None:
    """Half the time of a cell: halfway there, still in the same cell."""
    player = Player(position=(1, 1), next_direction=Direction.RIGHT)
    assert player.advance(OPEN_3X3, 0.1, SPEED) == []
    assert player.position == (1, 1)
    assert player.direction == Direction.RIGHT
    assert player.progress == pytest.approx(0.5)


def test_arrives_at_next_cell() -> None:
    """Two half steps: arrives at the next cell and reports it."""
    player = Player(position=(1, 1), next_direction=Direction.RIGHT)
    player.advance(OPEN_3X3, 0.1, SPEED)
    assert player.advance(OPEN_3X3, 0.1, SPEED) == [(2, 1)]
    assert player.position == (2, 1)
    assert player.progress == pytest.approx(0, abs=1e-9)


def test_stops_at_wall() -> None:
    """A long update stops at the border wall instead of going through."""
    player = Player(position=(0, 1), next_direction=Direction.RIGHT)
    assert player.advance(OPEN_3X3, 1.0, SPEED) == [(1, 1), (2, 1)]
    assert player.position == (2, 1)
    assert player.direction is None
    assert player.progress == 0


def test_reverse_mid_step() -> None:
    """Reversing between two cells turns around immediately."""
    player = Player(position=(1, 1), direction=Direction.RIGHT,
                    progress=0.3)
    player.next_direction = Direction.LEFT
    player.advance(OPEN_3X3, 0.0, SPEED)
    assert player.position == (2, 1)
    assert player.direction == Direction.LEFT
    assert player.progress == pytest.approx(0.7)


def test_cannot_start_into_wall() -> None:
    """Asking to move into a wall while standing does nothing."""
    player = Player(position=(0, 0), next_direction=Direction.UP)
    assert player.advance(OPEN_3X3, 1.0, SPEED) == []
    assert player.position == (0, 0)
    assert player.direction is None


def test_buffered_turn_at_next_cell() -> None:
    """A turn asked between cells happens at the next cell center."""
    player = Player(position=(0, 1), direction=Direction.RIGHT,
                    progress=0.5, next_direction=Direction.DOWN)
    # 0.1 s reaches (1, 1), then 0.1 s more goes halfway down.
    assert player.advance(OPEN_3X3, 0.2, SPEED) == [(1, 1)]
    assert player.position == (1, 1)
    assert player.direction == Direction.DOWN
    assert player.progress == pytest.approx(0.5)


def test_opposite_directions() -> None:
    """Each direction's opposite points the other way."""
    for direction in Direction:
        assert direction.opposite.opposite == direction
        assert direction.opposite.dx == -direction.dx
        assert direction.opposite.dy == -direction.dy
