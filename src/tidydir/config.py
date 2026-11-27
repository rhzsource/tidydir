from __future__ import annotations

import fnmatch
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

CONFIG_FILENAME = ".tidydir.toml"

DEFAULT_CATEGORIES: dict[str, tuple[str, ...]] = {
    "Images": ("jpg", "jpeg", "png", "gif", "bmp", "webp", "svg", "heic", "tif", "tiff", "ico"),
    "Documents": ("pdf", "doc", "docx", "odt", "rtf", "txt", "md", "xls", "xlsx", "ods", "csv", "ppt", "pptx", "odp", "epub"),
    "Archives": ("zip", "rar", "7z", "tar", "gz", "bz2", "xz", "iso"),
    "Audio": ("mp3", "wav", "flac", "aac", "ogg", "m4a", "wma"),
    "Video": ("mp4", "mkv", "avi", "mov", "wmv", "webm", "flv", "m4v"),
    "Code": ("py", "js", "ts", "html", "css", "json", "xml", "yaml", "yml", "toml", "c", "cpp", "h", "cs", "java", "go", "rs", "sh", "ps1", "bat", "sql"),
    "Installers": ("exe", "msi", "apk", "dmg", "deb", "rpm"),
}


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Config:
    categories: dict[str, tuple[str, ...]] = field(default_factory=lambda: dict(DEFAULT_CATEGORIES))
    fallback: str = "Other"
    ignore: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        lookup: dict[str, str] = {}
        for category, extensions in self.categories.items():
            for extension in extensions:
                lookup[_normalize_extension(extension)] = category
        object.__setattr__(self, "_lookup", lookup)

    def category_for(self, path: Path) -> str:
        return self._lookup.get(_normalize_extension(path.suffix), self.fallback)  # type: ignore[attr-defined]

    def is_ignored(self, path: Path) -> bool:
        name = path.name.lower()
        return any(fnmatch.fnmatch(name, pattern.lower()) for pattern in self.ignore)


def _normalize_extension(extension: str) -> str:
    return extension.lower().lstrip(".")


def load_config(path: Path | None) -> Config:
    if path is None:
        return Config()

    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except FileNotFoundError as exc:
        raise ConfigError(f"config file not found: {path}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"invalid TOML in {path}: {exc}") from exc

    return _parse(data, path)


def _parse(data: dict, source: Path) -> Config:
    fallback = data.get("fallback", "Other")
    if not isinstance(fallback, str) or not fallback.strip():
        raise ConfigError(f"{source}: 'fallback' must be a non-empty string")

    ignore = data.get("ignore", [])
    if not isinstance(ignore, list) or not all(isinstance(item, str) for item in ignore):
        raise ConfigError(f"{source}: 'ignore' must be a list of strings")

    replace_defaults = data.get("replace_defaults", False)
    if not isinstance(replace_defaults, bool):
        raise ConfigError(f"{source}: 'replace_defaults' must be true or false")

    custom = data.get("categories", {})
    if not isinstance(custom, dict):
        raise ConfigError(f"{source}: [categories] must be a table")

    categories: dict[str, tuple[str, ...]] = {} if replace_defaults else dict(DEFAULT_CATEGORIES)
    for name, extensions in custom.items():
        if not isinstance(extensions, list) or not all(isinstance(item, str) for item in extensions):
            raise ConfigError(f"{source}: category '{name}' must be a list of extensions")
        categories[name] = tuple(extensions)

    return Config(categories=categories, fallback=fallback.strip(), ignore=tuple(ignore))


def resolve_config_path(root: Path, explicit: Path | None) -> Path | None:
    if explicit is not None:
        return explicit
    candidate = root / CONFIG_FILENAME
    return candidate if candidate.is_file() else None
