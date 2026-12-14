"""Logical inputs. Key codes are mapped to these in one place (the GUI)."""

from enum import Enum, auto

from pacman.grid import Direction


class Action(Enum):
    """Everything the player can ask the game or a menu to do."""

    UP = auto()
    DOWN = auto()
    LEFT = auto()
    RIGHT = auto()
    CONFIRM = auto()
    BACK = auto()
    PAUSE = auto()
    DELETE = auto()
    # Cheat mode (only work once TOGGLE_CHEATS turned it on).
    TOGGLE_CHEATS = auto()
    CHEAT_INVINCIBLE = auto()
    CHEAT_FREEZE = auto()
    CHEAT_SPEED = auto()
    CHEAT_NEXT_LEVEL = auto()
    CHEAT_EXTRA_LIFE = auto()
    CHEAT_MORE_TIME = auto()
    CHEAT_LOSE_LIFE = auto()


CHEAT_ACTIONS = frozenset({
    Action.TOGGLE_CHEATS, Action.CHEAT_INVINCIBLE, Action.CHEAT_FREEZE,
    Action.CHEAT_SPEED, Action.CHEAT_NEXT_LEVEL, Action.CHEAT_EXTRA_LIFE,
    Action.CHEAT_MORE_TIME, Action.CHEAT_LOSE_LIFE,
})

_DIRECTIONS = {
    Action.UP: Direction.UP,
    Action.DOWN: Direction.DOWN,
    Action.LEFT: Direction.LEFT,
    Action.RIGHT: Direction.RIGHT,
}


def to_direction(action: Action | None) -> Direction | None:
    """Return the movement direction for an action, if it is one.

    Args:
        action: The action to convert, or None.

    Returns:
        The matching Direction, or None for non-movement actions.
    """
    if action is None:
        return None
    return _DIRECTIONS.get(action)
