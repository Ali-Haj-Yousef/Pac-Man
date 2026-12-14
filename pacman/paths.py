"""Where files live, both from the sources and in the packaged build."""
import os
import sys
from pathlib import Path

APP_FOLDER = "pac-man"


def is_packaged() -> bool:
    """True when running the PyInstaller build."""
    return bool(getattr(sys, "frozen", False))


def packaged_config() -> Path:
    """The config.json shipped next to the packaged executable."""
    return Path(sys.executable).resolve().parent / "config.json"


def user_data_dir() -> Path:
    """A per-user folder the packaged game can always write to."""
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home())
    elif sys.platform == "darwin":
        base = str(Path.home() / "Library" / "Application Support")
    else:
        base = (os.environ.get("XDG_DATA_HOME")
                or str(Path.home() / ".local" / "share"))
    return Path(base) / APP_FOLDER


def highscore_path(config_path: str, filename: str) -> Path:
    """Where the highscores are stored.

    An absolute name is used as it is. A relative one is taken from the
    config file's folder when running from the sources (the same place
    wherever the game is launched from), and from the user's data folder
    in the packaged build (an install folder may be read-only, or wiped
    by an update).
    """
    path = Path(filename)
    if path.is_absolute():
        return path
    if is_packaged():
        return user_data_dir() / path
    return Path(config_path).resolve().parent / path
