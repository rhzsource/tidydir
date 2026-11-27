import json
from pathlib import Path

from conftest import MakeFile, tree

from tidydir.config import Config
from tidydir.executor import apply, undo
from tidydir.journal import JOURNAL_FILENAME, Journal
from tidydir.planner import Mode, plan


def sort(root: Path, mode: Mode = Mode.TYPE) -> None:
    apply(root, plan(root, mode, Config()))


def test_apply_moves_files_and_records_journal(tmp_path: Path, make_file: MakeFile) -> None:
    make_file("a.jpg")
    make_file("b.mp3")

    sort(tmp_path)

    assert tree(tmp_path) == {"Images/a.jpg", "Audio/b.mp3", JOURNAL_FILENAME}
    data = json.loads((tmp_path / JOURNAL_FILENAME).read_text(encoding="utf-8"))
    assert data["version"] == 1
    assert {m["destination"] for m in data["runs"][0]["moves"]} == {"Images/a.jpg", "Audio/b.mp3"}


def test_file_contents_survive_the_move(tmp_path: Path, make_file: MakeFile) -> None:
    make_file("notes.txt", content="hello")

    sort(tmp_path)

    assert (tmp_path / "Documents" / "notes.txt").read_text(encoding="utf-8") == "hello"


def test_undo_restores_files_and_removes_empty_folders(tmp_path: Path, make_file: MakeFile) -> None:
    make_file("a.jpg")
    make_file("b.mp3")
    sort(tmp_path, Mode.TYPE_DATE)

    result = undo(tmp_path)

    assert result is not None
    assert len(result.restored) == 2
    assert not result.skipped
    assert tree(tmp_path) == {"a.jpg", "b.mp3"}
    assert not any(p.is_dir() for p in tmp_path.iterdir())


def test_undo_keeps_folders_that_still_contain_files(tmp_path: Path, make_file: MakeFile) -> None:
    make_file("Images/existing.jpg")
    make_file("new.jpg")
    sort(tmp_path)

    undo(tmp_path)

    assert tree(tmp_path) == {"Images/existing.jpg", "new.jpg"}


def test_undo_is_a_stack(tmp_path: Path, make_file: MakeFile) -> None:
    make_file("first.jpg")
    sort(tmp_path)
    make_file("second.jpg")
    sort(tmp_path)

    undo(tmp_path)
    assert tree(tmp_path) == {"Images/first.jpg", "second.jpg", JOURNAL_FILENAME}

    undo(tmp_path)
    assert tree(tmp_path) == {"first.jpg", "second.jpg"}

    assert undo(tmp_path) is None


def test_undo_skips_missing_and_conflicting_files(tmp_path: Path, make_file: MakeFile) -> None:
    make_file("gone.jpg")
    make_file("taken.jpg")
    sort(tmp_path)
    (tmp_path / "Images" / "gone.jpg").unlink()
    make_file("taken.jpg", content="newer")

    result = undo(tmp_path)

    assert result is not None
    assert result.restored == []
    reasons = sorted(reason for _, reason in result.skipped)
    assert reasons == ["file no longer exists", "original location is occupied"]
    assert (tmp_path / "taken.jpg").read_text(encoding="utf-8") == "newer"
    assert (tmp_path / "Images" / "taken.jpg").exists()


def test_undo_dry_run_changes_nothing(tmp_path: Path, make_file: MakeFile) -> None:
    make_file("a.jpg")
    sort(tmp_path)
    before = tree(tmp_path)

    result = undo(tmp_path, dry_run=True)

    assert result is not None
    assert len(result.restored) == 1
    assert tree(tmp_path) == before
    assert Journal(tmp_path).peek() is not None


def test_empty_apply_writes_no_journal(tmp_path: Path) -> None:
    apply(tmp_path, [])
    assert not (tmp_path / JOURNAL_FILENAME).exists()
