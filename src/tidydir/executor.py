from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path

from tidydir.journal import Entry, Journal
from tidydir.planner import Move


@dataclass
class UndoResult:
    restored: list[Move] = field(default_factory=list)
    skipped: list[tuple[Move, str]] = field(default_factory=list)


def apply(root: Path, moves: list[Move]) -> list[Move]:
    done: list[Move] = []
    try:
        for move in moves:
            move.destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(move.source, move.destination)
            done.append(move)
    finally:
        Journal(root).push([_to_entry(root, move) for move in done])
    return done


def undo(root: Path, *, dry_run: bool = False) -> UndoResult | None:
    journal = Journal(root)
    run = journal.peek() if dry_run else journal.pop()
    if run is None:
        return None

    result = UndoResult()
    for entry in reversed(run.entries):
        move = Move(source=root / entry.destination, destination=root / entry.source)
        if not move.source.exists():
            result.skipped.append((move, "file no longer exists"))
            continue
        if move.destination.exists():
            result.skipped.append((move, "original location is occupied"))
            continue
        if not dry_run:
            move.destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(move.source, move.destination)
            _prune_empty_parents(move.source.parent, root)
        result.restored.append(move)
    return result


def _to_entry(root: Path, move: Move) -> Entry:
    return Entry(
        source=move.source.relative_to(root).as_posix(),
        destination=move.destination.relative_to(root).as_posix(),
    )


def _prune_empty_parents(directory: Path, root: Path) -> None:
    root = root.resolve()
    current = directory.resolve()
    while current != root and root in current.parents:
        try:
            current.rmdir()
        except OSError:
            return
        current = current.parent
