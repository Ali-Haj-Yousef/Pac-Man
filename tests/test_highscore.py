"""Tests for the highscore table: rules, loading and saving."""
import json
from pathlib import Path

import pytest

from pacman.highscore import (Entry, HighscoreTable, clean_name,
                              is_valid_name)


def full_table() -> HighscoreTable:
    """A full table with scores 1000, 900, ..., 100."""
    table = HighscoreTable()
    for i in range(10):
        table.add(f"P{i}", 1000 - 100 * i)
    return table


@pytest.mark.parametrize("name, valid", [
    ("ALICE", True), ("Bob 42", True), ("A" * 10, True),
    ("", False), ("   ", False), ("A" * 11, False), ("bob!", False),
    ("é", False),
])
def test_is_valid_name(name: str, valid: bool) -> None:
    """1-10 letters, digits or spaces; not only spaces."""
    assert is_valid_name(name) == valid


@pytest.mark.parametrize("typed, expected", [
    ("Alice", "Alice"), ("  bob  ", "bob"), ("j@ck!", "jck"),
    ("abcdefghijklmn", "abcdefghij"), ("", "PLAYER"), ("!!!", "PLAYER"),
    ("abcdefghi jk", "abcdefghi"),
])
def test_clean_name(typed: str, expected: str) -> None:
    """Invalid characters removed, trimmed, cut to 10, never empty."""
    assert clean_name(typed) == expected


def test_add_keeps_best_first() -> None:
    """Entries are sorted best first and the rank is returned."""
    table = HighscoreTable()
    assert table.add("A", 100) == 1
    assert table.add("B", 300) == 1
    assert table.add("C", 200) == 2
    assert [e.score for e in table.entries] == [300, 200, 100]


def test_only_top_ten_kept() -> None:
    """An 11th better score pushes the lowest one out."""
    table = full_table()
    assert table.add("NEW", 550) == 6
    assert len(table.entries) == 10
    assert table.entries[-1].score == 200


def test_too_low_score_is_rejected() -> None:
    """A score below the full table's last entry does not enter."""
    table = full_table()
    assert not table.qualifies(50)
    assert table.add("LOW", 50) is None
    assert len(table.entries) == 10


def test_tie_keeps_the_older_score_first() -> None:
    """Equal scores: the new one goes below the old one."""
    table = HighscoreTable()
    table.add("OLD", 500)
    assert table.add("NEW", 500) == 2
    assert table.entries[0].name == "OLD"
    full = full_table()
    assert not full.qualifies(100)  # tie with the last: older one stays


def test_add_cleans_input() -> None:
    """Names are cleaned and negative scores become 0."""
    table = HighscoreTable()
    table.add("  b@d name!!  ", -5)
    assert table.entries == [Entry("bd name", 0)]


def test_save_and_load_round_trip(tmp_path: Path) -> None:
    """What is saved is loaded back identically."""
    path = tmp_path / "scores.json"
    table = full_table()
    assert table.save(path)
    assert HighscoreTable.load(path).entries == table.entries
    assert not (tmp_path / "scores.json.tmp").exists()


def test_missing_file_is_empty_without_warning(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """No file yet (first launch): empty table, no message."""
    table = HighscoreTable.load(tmp_path / "nope.json")
    assert table.entries == []
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("content", [
    "not json", "", "[1, 2]", '{"highscores": 5}', '{"other": []}',
])
def test_broken_file_is_empty_with_warning(
        tmp_path: Path, capsys: pytest.CaptureFixture[str],
        content: str) -> None:
    """A corrupt or unexpected file: empty table and a warning."""
    path = tmp_path / "scores.json"
    path.write_text(content, encoding="utf-8")
    assert HighscoreTable.load(path).entries == []
    assert "Warning: highscores" in capsys.readouterr().err


def test_invalid_entries_are_skipped(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Bad names or scores are dropped, valid entries kept and sorted."""
    path = tmp_path / "scores.json"
    path.write_text(json.dumps({"highscores": [
        {"name": "OK", "score": 10},
        {"name": "way too long name", "score": 50},
        {"name": "NEG", "score": -1},
        {"name": "BOOL", "score": True},
        {"name": "FLOAT", "score": 1.5},
        "nonsense",
        {"name": "BEST", "score": 99},
    ]}), encoding="utf-8")
    table = HighscoreTable.load(path)
    assert table.entries == [Entry("BEST", 99), Entry("OK", 10)]
    assert capsys.readouterr().err.count("invalid entry") == 5


def test_more_than_ten_in_file_keeps_top_ten(tmp_path: Path) -> None:
    """A hand-edited file with 15 entries is cut to the best 10."""
    path = tmp_path / "scores.json"
    path.write_text(json.dumps({"highscores": [
        {"name": f"P{i}", "score": i} for i in range(15)]}),
        encoding="utf-8")
    scores = [e.score for e in HighscoreTable.load(path).entries]
    assert scores == list(range(14, 4, -1))


def test_save_failure_returns_false(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Writing where it is impossible warns instead of crashing."""
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    assert not full_table().save(blocker / "scores.json")
    assert "cannot save" in capsys.readouterr().err


def test_save_creates_missing_folder(tmp_path: Path) -> None:
    """The folder of the highscore file is created if needed."""
    path = tmp_path / "data" / "scores.json"
    assert full_table().save(path)
    assert path.exists()
