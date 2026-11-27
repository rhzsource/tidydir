from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from tidydir import __version__
from tidydir.config import ConfigError, load_config, resolve_config_path
from tidydir.executor import apply, undo
from tidydir.journal import JournalError
from tidydir.planner import Mode, Move, plan

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tidydir",
        description="Sort the files in a directory into folders by type and/or date.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    sort = commands.add_parser("sort", help="sort files in a directory")
    sort.add_argument("path", type=Path, help="directory to sort")
    sort.add_argument(
        "--by",
        type=Mode,
        choices=list(Mode),
        default=Mode.TYPE,
        help="grouping strategy (default: %(default)s)",
    )
    sort.add_argument("--config", type=Path, help="path to a TOML config file")
    sort.add_argument("-n", "--dry-run", action="store_true", help="show the plan without moving anything")
    sort.add_argument("-q", "--quiet", action="store_true", help="print only the summary")

    revert = commands.add_parser("undo", help="revert the most recent sort")
    revert.add_argument("path", type=Path, help="directory that was sorted")
    revert.add_argument("-n", "--dry-run", action="store_true", help="show what would be restored")
    revert.add_argument("-q", "--quiet", action="store_true", help="print only the summary")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = args.path.expanduser().resolve()

    if not root.is_dir():
        print(f"tidydir: not a directory: {args.path}", file=sys.stderr)
        return EXIT_USAGE

    try:
        if args.command == "sort":
            return _sort(root, args)
        return _undo(root, args)
    except (ConfigError, JournalError, OSError) as exc:
        print(f"tidydir: {exc}", file=sys.stderr)
        return EXIT_ERROR


def _sort(root: Path, args: argparse.Namespace) -> int:
    config = load_config(resolve_config_path(root, args.config))
    moves = plan(root, args.by, config)

    if not moves:
        print("Nothing to sort.")
        return EXIT_OK

    if args.dry_run:
        _print_moves(root, moves, args.quiet)
        print(f"Would move {_files(len(moves))}.")
        return EXIT_OK

    done = apply(root, moves)
    _print_moves(root, done, args.quiet)
    print(f"Moved {_files(len(done))}. Run 'tidydir undo {args.path}' to revert.")
    return EXIT_OK


def _undo(root: Path, args: argparse.Namespace) -> int:
    result = undo(root, dry_run=args.dry_run)
    if result is None:
        print("Nothing to undo.")
        return EXIT_OK

    _print_moves(root, result.restored, args.quiet)
    for move, reason in result.skipped:
        print(f"skipped {_rel(root, move.source)}: {reason}", file=sys.stderr)

    verb = "Would restore" if args.dry_run else "Restored"
    print(f"{verb} {_files(len(result.restored))}.")
    return EXIT_ERROR if result.skipped else EXIT_OK


def _print_moves(root: Path, moves: list[Move], quiet: bool) -> None:
    if quiet:
        return
    for move in moves:
        print(f"{_rel(root, move.source)} -> {_rel(root, move.destination)}")


def _rel(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def _files(count: int) -> str:
    return f"{count} file" if count == 1 else f"{count} files"
