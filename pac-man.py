"""Pac-Man entry point: python3 pac-man.py config.json"""

import random
import sys

try:
    from pacman.config import load_config
    from pacman.game import Game
    from pacman.grid import Grid, MazeGenerationError
    from pacman.highscore import HighscoreTable
    from pacman.paths import highscore_path, is_packaged, packaged_config
    from pacman.render.app import run_app
    from pacman.render.scenes.base import AppContext
    from pacman.render.text import Text
except ImportError as error:
    print(f"Error: cannot load the game ({error}).\n"
          "Run 'make install', then 'make run' "
          "(or activate .venv first).", file=sys.stderr)
    sys.exit(1)

USAGE = "Usage: python3 pac-man.py <config.json>"


def play(config_path: str) -> None:
    """Read the config and highscores, then run the game window.

    Args:
        config_path: Path of the JSON config file.
    """
    config = load_config(config_path)
    scores_path = highscore_path(config_path, config.highscore_filename)
    rng = random.Random()

    def make_grid(level: int) -> Grid:
        """Level 1 always uses the config seed; later levels are random."""
        size = config.levels[level - 1]
        seed = config.seed if level == 1 else rng.randint(1, 10**9)
        return Grid.generate(size.width, size.height, seed)

    def new_game() -> Game:
        """A fresh game with the configured rules."""
        return Game(config.settings, make_grid, rng)

    run_app(AppContext(config=config,
                       highscores=HighscoreTable.load(scores_path),
                       highscore_path=scores_path, new_game=new_game,
                       text=Text()))


def main() -> int:
    """Check the arguments and run the game without ever crashing.

    The packaged build may be started with no argument (double click):
    it then uses the config.json shipped next to the executable.

    Returns:
        The process exit code.
    """
    arguments = sys.argv[1:]
    if not arguments and is_packaged():
        arguments = [str(packaged_config())]
    if len(arguments) != 1:
        print(USAGE, file=sys.stderr)
        return 1
    if not arguments[0].lower().endswith(".json"):
        print(f"Error: the config must be a .json file.\n{USAGE}",
              file=sys.stderr)
        return 1
    try:
        play(arguments[0])
    except MazeGenerationError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        # Ctrl+C in the terminal: quit quietly instead of a traceback.
        print("\nInterrupted.", file=sys.stderr)
        return 130
    except Exception as error:
        # Last resort (e.g. no display): a message, never a traceback.
        print(f"Error: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
