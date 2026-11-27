from pathlib import Path

import pytest

from tidydir.config import CONFIG_FILENAME, Config, ConfigError, load_config, resolve_config_path


def write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def test_defaults_map_common_extensions() -> None:
    config = Config()
    assert config.category_for(Path("photo.JPG")) == "Images"
    assert config.category_for(Path("report.pdf")) == "Documents"
    assert config.category_for(Path("unknown.xyz")) == "Other"
    assert config.category_for(Path("Makefile")) == "Other"


def test_custom_categories_extend_and_override_defaults(tmp_path: Path) -> None:
    path = write(
        tmp_path / "cfg.toml",
        """
        fallback = "Misc"
        [categories]
        Photos = ["jpg", ".PNG"]
        Ebooks = ["epub", "mobi"]
        """,
    )
    config = load_config(path)
    assert config.category_for(Path("a.jpg")) == "Photos"
    assert config.category_for(Path("a.png")) == "Photos"
    assert config.category_for(Path("a.epub")) == "Ebooks"
    assert config.category_for(Path("a.mp3")) == "Audio"
    assert config.category_for(Path("a.xyz")) == "Misc"


def test_replace_defaults(tmp_path: Path) -> None:
    path = write(
        tmp_path / "cfg.toml",
        """
        replace_defaults = true
        [categories]
        Music = ["mp3"]
        """,
    )
    config = load_config(path)
    assert config.category_for(Path("a.mp3")) == "Music"
    assert config.category_for(Path("a.jpg")) == "Other"


def test_ignore_patterns_are_case_insensitive(tmp_path: Path) -> None:
    config = load_config(write(tmp_path / "cfg.toml", 'ignore = ["*.part", "desktop.ini"]'))
    assert config.is_ignored(Path("movie.mp4.PART"))
    assert config.is_ignored(Path("Desktop.ini"))
    assert not config.is_ignored(Path("movie.mp4"))


@pytest.mark.parametrize(
    "text",
    [
        "fallback = 3",
        'ignore = "*.tmp"',
        "replace_defaults = 'yes'",
        'categories = "Images"',
        "[categories]\nImages = 'jpg'",
        "not toml at all [",
    ],
)
def test_invalid_config_raises(tmp_path: Path, text: str) -> None:
    with pytest.raises(ConfigError):
        load_config(write(tmp_path / "cfg.toml", text))


def test_missing_config_raises(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "missing.toml")


def test_resolve_prefers_explicit_then_local(tmp_path: Path) -> None:
    assert resolve_config_path(tmp_path, None) is None
    local = write(tmp_path / CONFIG_FILENAME, "")
    assert resolve_config_path(tmp_path, None) == local
    explicit = tmp_path / "other.toml"
    assert resolve_config_path(tmp_path, explicit) == explicit
