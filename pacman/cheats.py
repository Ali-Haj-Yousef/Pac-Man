"""Cheat mode switches, used by reviewers to test every feature quickly."""
from dataclasses import dataclass

# Pac-Man's speed is multiplied by this with the speed boost.
SPEED_BOOST = 1.5
# Seconds added to the level timer by the "more time" cheat.
TIME_BONUS = 30.0
# The "extra life" cheat stops here.
MAX_CHEAT_LIVES = 99


@dataclass
class Cheats:
    """Which cheats are on. Nothing works unless `enabled` is True.

    Attributes:
        enabled: Cheat mode itself.
        invincible: Ghosts and the timer cannot take lives.
        freeze: Ghosts do not move.
        speed: Pac-Man moves faster.
    """

    enabled: bool = False
    invincible: bool = False
    freeze: bool = False
    speed: bool = False

    def toggle_mode(self) -> None:
        """Turn cheat mode on or off; turning it off clears every cheat."""
        self.enabled = not self.enabled
        if not self.enabled:
            self.invincible = self.freeze = self.speed = False

    @property
    def speed_factor(self) -> float:
        """Multiplier for Pac-Man's speed."""
        return SPEED_BOOST if self.speed else 1.0
