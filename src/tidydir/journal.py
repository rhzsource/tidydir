from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

JOURNAL_FILENAME = ".tidydir-journal.json"
JOURNAL_VERSION = 1


class JournalError(Exception):
    pass


@dataclass(frozen=True)
class Entry:
    source: str
    destination: str


@dataclass(frozen=True)
class Run:
    created: str
    entries: tuple[Entry, ...]

    def to_dict(self) -> dict:
        return {
            "created": self.created,
            "moves": [{"source": e.source, "destination": e.destination} for e in self.entries],
        }

    @classmethod
    def from_dict(cls, data: dict) -> Run:
        try:
            entries = tuple(Entry(m["source"], m["destination"]) for m in data["moves"])
            return cls(created=data["created"], entries=entries)
        except (KeyError, TypeError) as exc:
            raise JournalError("journal entry is malformed") from exc


class Journal:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.path = root / JOURNAL_FILENAME

    def runs(self) -> list[Run]:
        if not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise JournalError(f"cannot read {self.path}: {exc}") from exc

        if data.get("version") != JOURNAL_VERSION:
            raise JournalError(f"unsupported journal version in {self.path}")
        return [Run.from_dict(item) for item in data.get("runs", [])]

    def push(self, entries: list[Entry]) -> None:
        if not entries:
            return
        run = Run(created=datetime.now(timezone.utc).isoformat(timespec="seconds"), entries=tuple(entries))
        self._write([*self.runs(), run])

    def peek(self) -> Run | None:
        runs = self.runs()
        return runs[-1] if runs else None

    def pop(self) -> Run | None:
        runs = self.runs()
        if not runs:
            return None
        last = runs.pop()
        if runs:
            self._write(runs)
        else:
            self.path.unlink()
        return last

    def _write(self, runs: list[Run]) -> None:
        payload = {"version": JOURNAL_VERSION, "runs": [run.to_dict() for run in runs]}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.path)
