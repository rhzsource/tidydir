from datetime import datetime
from pathlib import Path

from conftest import MakeFile

from tidydir.config import CONFIG_FILENAME, Config
from tidydir.journal import JOURNAL_FILENAME
from tidydir.planner import Mode, _unique_destination, plan


def destinations(root: Path, mode: Mode, config: Config | None = None) -> dict[str, str]:
    return {
        m.source.relative_to(root).as_posix(): m.destination.relative_to(root).as_posix()
        for m in plan(root, mode, config or Config())
    }


def test_groups_by_type(tmp_path: Path, make_file: MakeFile) -> None:
    make_file("a.jpg")
    make_file("b.PDF")
    make_file("c.unknown")

    assert destinations(tmp_path, Mode.TYPE) == {
        "a.jpg": "Images/a.jpg",
        "b.PDF": "Documents/b.PDF",
        "c.unknown": "Other/c.unknown",
    }


def test_groups_by_date_and_type_date(tmp_path: Path, make_file: MakeFile) -> None:
    make_file("a.jpg", modified=datetime(2024, 3, 15, 12, 0))

    assert destinations(tmp_path, Mode.DATE) == {"a.jpg": "2024/03/a.jpg"}
    assert destinations(tmp_path, Mode.TYPE_DATE) == {"a.jpg": "Images/2024/03/a.jpg"}


def test_skips_directories_hidden_reserved_and_ignored(tmp_path: Path, make_file: MakeFile) -> None:
    make_file("nested/inside.jpg")
    make_file(".hidden.jpg")
    make_file(CONFIG_FILENAME)
    make_file(JOURNAL_FILENAME)
    make_file("download.part")
    make_file("keep.jpg")

    config = Config(ignore=("*.part",))
    assert destinations(tmp_path, Mode.TYPE, config) == {"keep.jpg": "Images/keep.jpg"}


def test_avoids_existing_files(tmp_path: Path, make_file: MakeFile) -> None:
    make_file("Images/photo.jpg")
    make_file("Images/photo (1).jpg")
    make_file("photo.jpg")

    assert destinations(tmp_path, Mode.TYPE) == {"photo.jpg": "Images/photo (2).jpg"}


def test_unique_destination_respects_reserved_paths(tmp_path: Path) -> None:
    candidate = tmp_path / "Images" / "a.jpg"
    taken = {candidate, candidate.with_name("a (1).jpg")}

    assert _unique_destination(candidate, taken) == candidate.with_name("a (2).jpg")


def test_empty_directory_yields_empty_plan(tmp_path: Path) -> None:
    assert plan(tmp_path, Mode.TYPE, Config()) == []
