"""Inputs that must give a message, never a traceback."""
import subprocess
import sys
from pathlib import Path

import pytest

from pacman.config import load_config
from pacman.highscore import HighscoreTable

ROOT = Path(__file__).parent.parent


@pytest.mark.parametrize("text", [
    "[" * 200_000,
    '{"seed": ' + "1" * 5000 + "}",
    '{"player_speed": 1' + "0" * 400 + "}",
    '{"lives": ' + "[" * 900 + "]" * 900 + "}",
])
def test_hostile_config(tmp_path: Path, text: str) -> None:
    """Huge numbers and deep nesting fall back to defaults."""
    path = tmp_path / "config.json"
    path.write_text(text)
    assert load_config(str(path)).settings.lives == 3


@pytest.mark.parametrize("name", ["/", ".", "a" * 5000, "bad\0name"])
def test_hostile_highscore_path(name: str) -> None:
    """Impossible highscore paths are reported, not raised."""
    table = HighscoreTable.load(Path(name))
    table.add("bob", 10)
    assert table.save(Path(name)) is False


def test_level_is_an_alias_of_levels(tmp_path: Path) -> None:
    """The subject's key name 'level' is understood."""
    path = tmp_path / "config.json"
    path.write_text('{"level": [{"width": 30, "height": 20}]}')
    assert load_config(str(path)).levels[0].width == 30


@pytest.mark.parametrize("arguments", [[], ["a.json", "b.json"],
                                       ["config.txt"]])
def test_bad_command_line(arguments: list[str]) -> None:
    """Wrong arguments print the usage and exit with 1."""
    result = subprocess.run(
        [sys.executable, str(ROOT / "pac-man.py"), *arguments],
        capture_output=True, text=True, timeout=30)
    assert result.returncode == 1
    assert "Usage" in result.stderr
    assert "Traceback" not in result.stderr
