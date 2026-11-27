from __future__ import annotations

from collections.abc import Iterator, Set
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path

from tidydir.config import CONFIG_FILENAME, Config
from tidydir.journal import JOURNAL_FILENAME

RESERVED_NAMES = frozenset({CONFIG_FILENAME, JOURNAL_FILENAME})


class Mode(StrEnum):
    TYPE = "type"
    DATE = "date"
    TYPE_DATE = "type-date"


@dataclass(frozen=True)
class Move:
    source: Path
    destination: Path


def plan(root: Path, mode: Mode, config: Config) -> list[Move]:
    moves: list[Move] = []
    taken: set[Path] = set()

    for path in _candidates(root, config):
        target_dir = root / _subdirectory(path, mode, config)
        destination = _unique_destination(target_dir / path.name, taken)
        taken.add(destination)
        moves.append(Move(source=path, destination=destination))

    return moves


def _candidates(root: Path, config: Config) -> Iterator[Path]:
    for path in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if not path.is_file() or path.is_symlink():
            continue
        if path.name.startswith(".") or path.name in RESERVED_NAMES:
            continue
        if config.is_ignored(path):
            continue
        yield path


def _subdirectory(path: Path, mode: Mode, config: Config) -> Path:
    category = Path(config.category_for(path))
    if mode is Mode.TYPE:
        return category

    modified = datetime.fromtimestamp(path.stat().st_mtime)
    dated = Path(f"{modified:%Y}") / f"{modified:%m}"
    return dated if mode is Mode.DATE else category / dated


def _unique_destination(candidate: Path, taken: Set[Path]) -> Path:
    if not candidate.exists() and candidate not in taken:
        return candidate

    counter = 1
    while True:
        renamed = candidate.with_name(f"{candidate.stem} ({counter}){candidate.suffix}")
        if not renamed.exists() and renamed not in taken:
            return renamed
        counter += 1
