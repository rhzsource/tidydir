from pathlib import Path

import pytest
from conftest import MakeFile, tree

from tidydir.cli import EXIT_ERROR, EXIT_OK, EXIT_USAGE, main
from tidydir.config import CONFIG_FILENAME
from tidydir.journal import JOURNAL_FILENAME


def test_dry_run_prints_plan_without_moving(tmp_path: Path, make_file: MakeFile, capsys: pytest.CaptureFixture[str]) -> None:
    make_file("a.jpg")

    assert main(["sort", str(tmp_path), "--dry-run"]) == EXIT_OK

    out = capsys.readouterr().out
    assert "a.jpg -> Images/a.jpg" in out
    assert "Would move 1 file." in out
    assert tree(tmp_path) == {"a.jpg"}


def test_sort_then_undo_round_trip(tmp_path: Path, make_file: MakeFile, capsys: pytest.CaptureFixture[str]) -> None:
    make_file("a.jpg")
    make_file("b.zip")

    assert main(["sort", str(tmp_path), "--by", "type"]) == EXIT_OK
    assert tree(tmp_path) == {"Images/a.jpg", "Archives/b.zip", JOURNAL_FILENAME}
    assert "Moved 2 files." in capsys.readouterr().out

    assert main(["undo", str(tmp_path)]) == EXIT_OK
    assert tree(tmp_path) == {"a.jpg", "b.zip"}
    assert "Restored 2 files." in capsys.readouterr().out


def test_local_config_is_picked_up(tmp_path: Path, make_file: MakeFile) -> None:
    make_file(CONFIG_FILENAME, content='[categories]\nPhotos = ["jpg"]\n')
    make_file("a.jpg")

    assert main(["sort", str(tmp_path), "-q"]) == EXIT_OK
    assert "Photos/a.jpg" in tree(tmp_path)


def test_quiet_prints_summary_only(tmp_path: Path, make_file: MakeFile, capsys: pytest.CaptureFixture[str]) -> None:
    make_file("a.jpg")

    main(["sort", str(tmp_path), "-q"])

    assert capsys.readouterr().out.strip().startswith("Moved 1 file.")


def test_nothing_to_do(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["sort", str(tmp_path)]) == EXIT_OK
    assert main(["undo", str(tmp_path)]) == EXIT_OK
    out = capsys.readouterr().out
    assert "Nothing to sort." in out
    assert "Nothing to undo." in out


def test_missing_directory(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["sort", str(tmp_path / "nope")]) == EXIT_USAGE
    assert "not a directory" in capsys.readouterr().err


def test_broken_config_reports_error(tmp_path: Path, make_file: MakeFile, capsys: pytest.CaptureFixture[str]) -> None:
    make_file(CONFIG_FILENAME, content="fallback = 1")
    make_file("a.jpg")

    assert main(["sort", str(tmp_path)]) == EXIT_ERROR
    assert "fallback" in capsys.readouterr().err
    assert tree(tmp_path) == {CONFIG_FILENAME, "a.jpg"}


def test_invalid_mode_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["sort", str(tmp_path), "--by", "size"])
    assert exc.value.code == EXIT_USAGE
