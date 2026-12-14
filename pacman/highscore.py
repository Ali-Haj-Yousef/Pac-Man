"""Persistent top-10 highscores, stored in a JSON file.

File format:
    {"highscores": [{"name": "ALICE", "score": 1230}, ...]}

Loading never fails: a missing file means "no scores yet", a corrupt
file or invalid entries are reported on stderr and skipped. Saving writes
a temporary file first and then replaces the old one, so an interrupted
save cannot corrupt the existing highscores.
"""

import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MAX_ENTRIES = 10
MAX_NAME_LENGTH = 10
# Larger values in the file are treated as corrupt (and cannot be drawn).
MAX_SCORE = 10**12
DEFAULT_NAME = "PLAYER"
_NAME_PATTERN = re.compile(r"[A-Za-z0-9 ]+")
_ALLOWED_CHAR = re.compile(r"[A-Za-z0-9 ]")


@dataclass(frozen=True)
class Entry:
    """One line of the highscore table."""

    name: str
    score: int


def is_valid_name(name: str) -> bool:
    """True if name has 1-10 characters, only letters, digits, spaces.

    A name made only of spaces is not valid.
    """
    return (0 < len(name) <= MAX_NAME_LENGTH
            and _NAME_PATTERN.fullmatch(name) is not None
            and bool(name.strip()))


def clean_name(text: str) -> str:
    """Turn what the player typed into a valid name.

    Keeps only letters, digits and spaces, trims spaces at both ends and
    cuts to MAX_NAME_LENGTH. Returns DEFAULT_NAME if nothing is left.
    """
    kept = "".join(char for char in text if _ALLOWED_CHAR.fullmatch(char))
    name = kept.strip()[:MAX_NAME_LENGTH].strip()
    return name if name else DEFAULT_NAME


def _warn(message: str) -> None:
    """Print a highscore warning to stderr."""
    print(f"Warning: highscores: {message}", file=sys.stderr)


class HighscoreTable:
    """The top MAX_ENTRIES scores, best first."""

    def __init__(self, entries: list[Entry] | None = None) -> None:
        """Create a table, keeping only the best MAX_ENTRIES entries."""
        self._entries: list[Entry] = []
        for entry in entries or []:
            self._insert(entry)

    @property
    def entries(self) -> list[Entry]:
        """A copy of the entries, best first."""
        return list(self._entries)

    def qualifies(self, score: int) -> bool:
        """True if this score would enter the table.

        On a tie with the last entry the older score is kept, so the new
        one only qualifies if it is strictly better (or the table is not
        full).
        """
        if len(self._entries) < MAX_ENTRIES:
            return True
        return score > self._entries[-1].score

    def add(self, name: str, score: int) -> int | None:
        """Add a score; return its rank (1 = best) or None if too low.

        The name is cleaned with clean_name() and a negative score is
        treated as 0, so any input is safe.
        """
        entry = Entry(clean_name(name), max(0, min(score, MAX_SCORE)))
        if not self.qualifies(entry.score):
            return None
        return self._insert(entry)

    def _insert(self, entry: Entry) -> int | None:
        """Insert after every entry with a score >= entry.score; trim."""
        index = 0
        while (index < len(self._entries)
               and self._entries[index].score >= entry.score):
            index += 1
        self._entries.insert(index, entry)
        del self._entries[MAX_ENTRIES:]
        return index + 1 if index < MAX_ENTRIES else None

    @classmethod
    def load(cls, path: Path) -> "HighscoreTable":
        """Read the table from a file; never raises.

        Args:
            path: The highscore file.

        Returns:
            The loaded table, or an empty one if the file is missing or
            unusable (a warning is printed if it exists but is broken).
        """
        try:
            if not path.exists():
                return cls()
            with open(path, encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, ValueError, RecursionError) as error:
            # ValueError covers bad JSON and bad UTF-8.
            _warn(f"cannot read {str(path)!r} ({error}); "
                  "starting with no highscores.")
            return cls()
        raw = data.get("highscores") if isinstance(data, dict) else None
        if not isinstance(raw, list):
            _warn(f"{str(path)!r} has an unexpected format; "
                  "starting with no highscores.")
            return cls()
        entries = []
        for item in raw:
            entry = _parse_entry(item)
            if entry is None:
                _warn(f"invalid entry {item!r} ignored.")
            else:
                entries.append(entry)
        return cls(entries)

    def save(self, path: Path) -> bool:
        """Write the table to a file; never raises.

        Args:
            path: The highscore file.

        Returns:
            True if saved, False if writing failed (a warning is printed).
        """
        data = {"highscores": [{"name": e.name, "score": e.score}
                               for e in self._entries]}
        try:
            temporary = path.with_name(path.name + ".tmp")
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(temporary, "w", encoding="utf-8") as file:
                json.dump(data, file, indent=2)
            os.replace(temporary, path)
        except (OSError, ValueError) as error:
            _warn(f"cannot save {str(path)!r} ({error}).")
            return False
        return True


def _parse_entry(item: Any) -> Entry | None:
    """Return an Entry from a file item, or None if it is invalid."""
    if not isinstance(item, dict):
        return None
    name = item.get("name")
    score = item.get("score")
    if not isinstance(name, str) or not is_valid_name(name):
        return None
    if isinstance(score, bool) or not isinstance(score, int):
        return None
    if not 0 <= score <= MAX_SCORE:
        return None
    return Entry(name, score)
