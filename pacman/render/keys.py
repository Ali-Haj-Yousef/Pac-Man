"""Map keyboard keys to logical actions (the only place with key codes)."""

import pygame

from pacman.action import Action

KEY_ACTIONS = {
    pygame.K_UP: Action.UP,
    pygame.K_w: Action.UP,
    pygame.K_DOWN: Action.DOWN,
    pygame.K_s: Action.DOWN,
    pygame.K_LEFT: Action.LEFT,
    pygame.K_a: Action.LEFT,
    pygame.K_RIGHT: Action.RIGHT,
    pygame.K_d: Action.RIGHT,
    pygame.K_RETURN: Action.CONFIRM,
    pygame.K_ESCAPE: Action.BACK,
    pygame.K_p: Action.PAUSE,
    pygame.K_BACKSPACE: Action.DELETE,
    pygame.K_c: Action.TOGGLE_CHEATS,
    pygame.K_i: Action.CHEAT_INVINCIBLE,
    pygame.K_f: Action.CHEAT_FREEZE,
    pygame.K_b: Action.CHEAT_SPEED,
    pygame.K_n: Action.CHEAT_NEXT_LEVEL,
    pygame.K_l: Action.CHEAT_EXTRA_LIFE,
    pygame.K_t: Action.CHEAT_MORE_TIME,
    pygame.K_k: Action.CHEAT_LOSE_LIFE,
}


def action_for_key(key: int) -> Action | None:
    """Return the action for a pygame key code, or None if unmapped."""
    return KEY_ACTIONS.get(key)
