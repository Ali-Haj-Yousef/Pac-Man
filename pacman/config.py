"""Load the game configuration from a JSON file with comment lines.

Lines whose first non-space characters are '#' or '//' are comments.
Every problem (unreadable file, invalid JSON, wrong type, value out of
range) prints a clear message to stderr and falls back to a safe value:
the game always starts, never with a traceback. Unknown keys are ignored.
"""

import json
import math
import reprlib
import sys
from dataclasses import dataclass
from typing import Any

from pacman.game import GameSettings

MIN_LEVELS = 10
MIN_WIDTH, MAX_WIDTH = 14, 50
MIN_HEIGHT, MAX_HEIGHT = 10, 40

DEFAULT_SEED = 42
DEFAULT_HIGHSCORE_FILENAME = "highscores.json"
DEFAULT_WIDTH, DEFAULT_HEIGHT = 20, 15

# Integer settings: key -> (default, minimum, maximum).
INT_KEYS: dict[str, tuple[int, int, int]] = {
    "lives": (3, 1, 9),
    "points_per_pacgum": (10, 0, 100_000),
    "points_per_super_pacgum": (50, 0, 100_000),
    "points_per_ghost": (200, 0, 100_000),
    # Pacgums per level; 0 = one in every corridor cell.
    "pacgum": (0, 0, 2000),
}

# Number settings (int or float): key -> (default, minimum, maximum).
FLOAT_KEYS: dict[str, tuple[float, float, float]] = {
    "level_max_time": (90.0, 10.0, 600.0),
    "player_speed": (6.0, 1.0, 20.0),
    "ghost_speed": (4.0, 1.0, 20.0),
    "frightened_time": (7.0, 1.0, 60.0),
    "ghost_respawn_delay": (5.0, 1.0, 60.0),
}

KNOWN_KEYS = (set(INT_KEYS) | set(FLOAT_KEYS)
              | {"seed", "highscore_filename", "levels", "level"})


@dataclass(frozen=True)
class LevelSize:
    """Maze size of one level, in cells."""

    width: int
    height: int


@dataclass(frozen=True)
class Config:
    """Everything read from the config file, already validated."""

    settings: GameSettings
    levels: tuple[LevelSize, ...]
    seed: int
    highscore_filename: str


def warn(message: str) -> None:
    """Print a configuration warning to stderr."""
    print(f"Warning: config: {message}", file=sys.stderr)


def load_config(path: str) -> Config:
    """Read, parse and validate the config file.

    Args:
        path: Path of the JSON config file.

    Returns:
        A valid Config. Problems are reported on stderr and replaced by
        defaults, so this never raises for a bad file or bad values.
    """
    data = _read_json(path)
    for key in data:
        if key not in KNOWN_KEYS:
            print(f"Note: config: unknown key {key!r} ignored.",
                  file=sys.stderr)

    ints = {key: _read_int(data, key, *limits)
            for key, limits in INT_KEYS.items()}
    floats = {key: _read_float(data, key, *limits)
              for key, limits in FLOAT_KEYS.items()}
    levels = _read_levels(data)
    settings = GameSettings(
        lives=ints["lives"],
        level_count=len(levels),
        level_max_time=floats["level_max_time"],
        player_speed=floats["player_speed"],
        ghost_speed=floats["ghost_speed"],
        frightened_time=floats["frightened_time"],
        ghost_respawn_delay=floats["ghost_respawn_delay"],
        points_per_pacgum=ints["points_per_pacgum"],
        points_per_super_pacgum=ints["points_per_super_pacgum"],
        points_per_ghost=ints["points_per_ghost"],
        pacgum_count=ints["pacgum"],
    )
    return Config(settings=settings, levels=levels, seed=_read_seed(data),
                  highscore_filename=_read_filename(data))


def strip_comments(text: str) -> str:
    """Blank out comment lines ('#' or '//'), keeping line numbers.

    Comment lines become empty lines so that JSON error messages still
    point to the right line of the original file.
    """
    lines = []
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("#") or stripped.startswith("//"):
            lines.append("")
        else:
            lines.append(line)
    return "\n".join(lines)


def _read_json(path: str) -> dict[str, Any]:
    """Return the file's JSON object, or {} (all defaults) on any error."""
    try:
        with open(path, encoding="utf-8-sig") as file:
            text = file.read()
    except (OSError, UnicodeDecodeError) as error:
        reason = getattr(error, "strerror", None) or str(error)
        warn(f"cannot read {path!r} ({reason}); using default settings.")
        return {}
    try:
        data = json.loads(strip_comments(text))
    except json.JSONDecodeError as error:
        warn(f"{path!r} is not valid JSON (line {error.lineno}, "
             f"column {error.colno}: {error.msg}); using default settings.")
        return {}
    except (ValueError, RecursionError) as error:
        # Absurdly long numbers or absurdly deep nesting.
        warn(f"{path!r} cannot be parsed ({type(error).__name__}); "
             "using default settings.")
        return {}
    if not isinstance(data, dict):
        warn(f"{path!r} must contain a JSON object {{...}}; "
             "using default settings.")
        return {}
    return data


def _is_number(value: Any) -> bool:
    """True for finite ints and floats (bool, NaN and infinity rejected)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:  # an integer too big to be a float
        return False


def _read_int(data: dict[str, Any], key: str, default: int,
              low: int, high: int) -> int:
    """Read an integer setting: default if missing/wrong type, clamped."""
    if key not in data:
        return default
    value = data[key]
    if isinstance(value, bool) or not isinstance(value, int):
        warn(f"{key!r} must be an integer, got {reprlib.repr(value)}; "
             f"using default {default}.")
        return default
    if not low <= value <= high:
        clamped = max(low, min(high, value))
        warn(f"{key!r} must be between {low} and {high}, got {value}; "
             f"using {clamped}.")
        return clamped
    return value


def _read_float(data: dict[str, Any], key: str, default: float,
                low: float, high: float) -> float:
    """Read a number setting: default if missing/wrong type, clamped."""
    if key not in data:
        return default
    value = data[key]
    if not _is_number(value):
        warn(f"{key!r} must be a number, got {reprlib.repr(value)}; "
             f"using default {default}.")
        return default
    if not low <= value <= high:
        clamped = max(low, min(high, float(value)))
        warn(f"{key!r} must be between {low} and {high}, got {value}; "
             f"using {clamped}.")
        return clamped
    return float(value)


def _read_seed(data: dict[str, Any]) -> int:
    """Read the first level's seed (a positive integer)."""
    if "seed" not in data:
        return DEFAULT_SEED
    value = data["seed"]
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        warn(f"'seed' must be a positive integer, got {reprlib.repr(value)}; "
             f"using default {DEFAULT_SEED}.")
        return DEFAULT_SEED
    return value


def _read_filename(data: dict[str, Any]) -> str:
    """Read the highscore file name (a non-empty string)."""
    if "highscore_filename" not in data:
        return DEFAULT_HIGHSCORE_FILENAME
    value = data["highscore_filename"]
    if not isinstance(value, str) or not value.strip():
        warn(f"'highscore_filename' must be a non-empty string, got "
             f"{reprlib.repr(value)}; "
             f"using default {DEFAULT_HIGHSCORE_FILENAME!r}.")
        return DEFAULT_HIGHSCORE_FILENAME
    return value.strip()


def _read_size(entry: dict[str, Any], key: str, index: int,
               low: int, high: int) -> int | None:
    """Read one level's width or height; None if it is unusable."""
    value = entry.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        warn(f"level {index}: {key!r} must be an integer, "
             f"got {reprlib.repr(value)}; "
             "level ignored.")
        return None
    if not low <= value <= high:
        clamped = max(low, min(high, value))
        warn(f"level {index}: {key!r} must be between {low} and {high}, "
             f"got {value}; using {clamped}.")
        return clamped
    return value


def _read_levels(data: dict[str, Any]) -> tuple[LevelSize, ...]:
    """Read the list of level sizes; always returns at least MIN_LEVELS."""
    default = LevelSize(DEFAULT_WIDTH, DEFAULT_HEIGHT)
    # "level" is accepted too: it is the name the subject suggests.
    key = "levels" if "levels" in data else "level"
    if key not in data:
        return (default,) * MIN_LEVELS
    raw = data[key]
    if not isinstance(raw, list):
        warn(f"'levels' must be a list, got {reprlib.repr(raw)}; "
             f"using {MIN_LEVELS} "
             f"levels of {DEFAULT_WIDTH}x{DEFAULT_HEIGHT}.")
        return (default,) * MIN_LEVELS

    levels: list[LevelSize] = []
    for index, entry in enumerate(raw, start=1):
        if not isinstance(entry, dict):
            warn(f"level {index} must be an object like "
                 f'{{"width": 20, "height": 15}}, '
                 f'got {reprlib.repr(entry)}; ignored.')
            continue
        width = _read_size(entry, "width", index, MIN_WIDTH, MAX_WIDTH)
        height = _read_size(entry, "height", index, MIN_HEIGHT, MAX_HEIGHT)
        if width is not None and height is not None:
            levels.append(LevelSize(width, height))

    if not levels:
        warn(f"no valid level in 'levels'; using {MIN_LEVELS} levels of "
             f"{DEFAULT_WIDTH}x{DEFAULT_HEIGHT}.")
        return (default,) * MIN_LEVELS
    if len(levels) < MIN_LEVELS:
        warn(f"at least {MIN_LEVELS} levels are needed, got {len(levels)}; "
             "repeating the last one.")
        levels += [levels[-1]] * (MIN_LEVELS - len(levels))
    return tuple(levels)
