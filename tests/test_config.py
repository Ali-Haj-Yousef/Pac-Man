"""Tests for the config loader: every bad input falls back safely."""
from pathlib import Path

import pytest

from pacman.config import LevelSize, load_config, strip_comments
from pacman.game import GameSettings

DEFAULT_LEVELS = (LevelSize(20, 15),) * 10


def write(tmp_path: Path, text: str) -> str:
    """Write a config file and return its path."""
    path = tmp_path / "config.json"
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_project_config_file_is_valid(
        capsys: pytest.CaptureFixture[str]) -> None:
    """The config.json shipped with the project loads without warnings."""
    config = load_config("config.json")
    assert capsys.readouterr().err == ""
    assert config.seed == 42
    assert config.settings.level_count == 10
    assert config.levels[0] == LevelSize(20, 15)


def test_full_valid_file(tmp_path: Path,
                         capsys: pytest.CaptureFixture[str]) -> None:
    """Every key is read when valid."""
    path = write(tmp_path, """{
        "highscore_filename": "scores.json", "seed": 7, "lives": 5,
        "level_max_time": 120, "points_per_pacgum": 1,
        "points_per_super_pacgum": 2, "points_per_ghost": 3,
        "player_speed": 8, "ghost_speed": 4.5, "frightened_time": 10,
        "ghost_respawn_delay": 3,
        "levels": [""" + ", ".join(['{"width": 30, "height": 20}'] * 12)
                 + "]}")
    config = load_config(path)
    assert capsys.readouterr().err == ""
    assert config.highscore_filename == "scores.json"
    assert config.seed == 7
    assert config.settings == GameSettings(
        lives=5, level_count=12, level_max_time=120.0, player_speed=8.0,
        ghost_speed=4.5, frightened_time=10.0, ghost_respawn_delay=3.0,
        points_per_pacgum=1, points_per_super_pacgum=2, points_per_ghost=3)
    assert config.levels == (LevelSize(30, 20),) * 12


def test_comments_are_ignored(tmp_path: Path,
                              capsys: pytest.CaptureFixture[str]) -> None:
    """'#' and '//' lines, even indented, are comments."""
    path = write(tmp_path, '# top\n{\n    # lives\n    "lives": 4,\n'
                           '  // seed\n    "seed": 9\n}\n')
    config = load_config(path)
    assert capsys.readouterr().err == ""
    assert config.settings.lives == 4
    assert config.seed == 9


def test_comment_lines_keep_line_numbers() -> None:
    """Comment lines become empty lines (JSON errors keep line numbers)."""
    assert strip_comments("# a\n{}\n// b") == "\n{}\n"


def test_empty_object_uses_defaults(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Missing keys silently use their defaults."""
    config = load_config(write(tmp_path, "{}"))
    assert capsys.readouterr().err == ""
    assert config.settings == GameSettings()
    assert config.levels == DEFAULT_LEVELS
    assert config.seed == 42
    assert config.highscore_filename == "highscores.json"


@pytest.mark.parametrize("text, expected", [
    ("", "not valid JSON"),
    ('{"lives": 3,}', "not valid JSON (line 1"),
    ("[1, 2]", "must contain a JSON object"),
])
def test_broken_file_uses_defaults(
        tmp_path: Path, capsys: pytest.CaptureFixture[str],
        text: str, expected: str) -> None:
    """Empty, invalid or non-object files: a message, then defaults."""
    config = load_config(write(tmp_path, text))
    assert expected in capsys.readouterr().err
    assert config.settings == GameSettings()
    assert config.levels == DEFAULT_LEVELS


def test_missing_file_uses_defaults(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A file that does not exist: a message, then defaults."""
    config = load_config(str(tmp_path / "nope.json"))
    assert "cannot read" in capsys.readouterr().err
    assert config.settings == GameSettings()


def test_unknown_key_is_ignored(tmp_path: Path,
                                capsys: pytest.CaptureFixture[str]) -> None:
    """Unknown keys only produce a note."""
    config = load_config(write(tmp_path, '{"color": "red", "lives": 2}'))
    assert "unknown key 'color' ignored" in capsys.readouterr().err
    assert config.settings.lives == 2


@pytest.mark.parametrize("value, expected", [
    ("25", 9), ("0", 1), ('"abc"', 3), ("true", 3), ("3.0", 3),
])
def test_lives_validation(tmp_path: Path,
                          capsys: pytest.CaptureFixture[str],
                          value: str, expected: int) -> None:
    """Out of range is clamped; wrong types (bool, float) use the default."""
    config = load_config(write(tmp_path, f'{{"lives": {value}}}'))
    assert config.settings.lives == expected
    assert "'lives'" in capsys.readouterr().err


@pytest.mark.parametrize("value, expected", [
    ("5", 10.0), ("1000", 600.0), ("45.5", 45.5), ("NaN", 90.0),
    ("false", 90.0), ('"90"', 90.0),
])
def test_level_time_validation(tmp_path: Path, value: str,
                               expected: float) -> None:
    """Numbers are clamped; NaN, bools and strings use the default."""
    config = load_config(write(tmp_path, f'{{"level_max_time": {value}}}'))
    assert config.settings.level_max_time == expected


@pytest.mark.parametrize("value", ["0", "-5", "1.5", '"42"', "true"])
def test_bad_seed_uses_default(tmp_path: Path, value: str) -> None:
    """The seed must be a positive integer."""
    assert load_config(write(tmp_path, f'{{"seed": {value}}}')).seed == 42


@pytest.mark.parametrize("value", ['""', '"   "', "12", "null"])
def test_bad_highscore_filename(tmp_path: Path, value: str) -> None:
    """The highscore file name must be a non-empty string."""
    config = load_config(write(tmp_path,
                               f'{{"highscore_filename": {value}}}'))
    assert config.highscore_filename == "highscores.json"


def test_levels_not_a_list(tmp_path: Path,
                           capsys: pytest.CaptureFixture[str]) -> None:
    """'levels' must be a list."""
    config = load_config(write(tmp_path, '{"levels": 5}'))
    assert "'levels' must be a list" in capsys.readouterr().err
    assert config.levels == DEFAULT_LEVELS


def test_levels_are_clamped_filtered_and_padded(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Sizes are clamped, bad entries dropped, short lists padded to 10."""
    path = write(tmp_path, '{"levels": ['
                 '{"width": 5, "height": 100},'
                 '"oops",'
                 '{"width": "big", "height": 15},'
                 '{"width": 30, "height": 20}]}')
    config = load_config(path)
    err = capsys.readouterr().err
    assert "level 1: 'width' must be between 14 and 50" in err
    assert "level 2 must be an object" in err
    assert "level 3: 'width' must be an integer" in err
    assert "at least 10 levels" in err
    assert config.levels[0] == LevelSize(14, 40)
    assert config.levels[1:] == (LevelSize(30, 20),) * 9
    assert config.settings.level_count == 10


def test_no_valid_level_uses_defaults(tmp_path: Path) -> None:
    """If no level entry is usable, the default levels are used."""
    config = load_config(write(tmp_path, '{"levels": [1, 2, 3]}'))
    assert config.levels == DEFAULT_LEVELS
