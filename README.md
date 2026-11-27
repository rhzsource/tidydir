# tidydir

[![CI](https://github.com/rhzsource/tidydir/actions/workflows/ci.yml/badge.svg)](https://github.com/rhzsource/tidydir/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

A small command-line tool that sorts a messy directory (your `Downloads`, a desktop, a camera dump) into folders by file type, by date, or both — with a dry-run preview and a one-command undo.

No dependencies beyond the Python standard library.

```text
$ tidydir sort ~/Downloads --dry-run
backup.zip  -> Archives/backup.zip
cv.pdf      -> Documents/cv.pdf
holiday.jpg -> Images/holiday.jpg
setup.exe   -> Installers/setup.exe
song.mp3    -> Audio/song.mp3
Would move 5 files.

$ tidydir sort ~/Downloads
...
Moved 5 files. Run 'tidydir undo ~/Downloads' to revert.

$ tidydir undo ~/Downloads
Restored 5 files.
```

## Features

- **Three grouping modes** — by type (`Images/`), by modification date (`2026/11/`), or both (`Images/2026/11/`).
- **Safe by default** — never overwrites anything; name clashes become `photo (1).jpg`, `photo (2).jpg`, …
- **Dry run** — see exactly what will happen before a single file moves.
- **Undo** — every run is recorded in a journal, and `undo` reverts runs one at a time, newest first. Folders left empty are cleaned up.
- **Configurable** — define your own categories and ignore patterns in a TOML file.
- Only the top level of the directory is touched; subfolders, hidden files and symlinks are left alone.

## Installation

Requires Python 3.11 or newer.

```bash
git clone https://github.com/rhzsource/tidydir.git
cd tidydir
pip install .
```

Or run it without installing:

```bash
python -m tidydir --help   # from the src/ directory
```

## Usage

```text
tidydir sort PATH [--by {type,date,type-date}] [--config FILE] [-n] [-q]
tidydir undo PATH [-n] [-q]
```

| Option | Description |
| --- | --- |
| `--by` | Grouping strategy. Default: `type`. |
| `--config` | Path to a TOML config file. |
| `-n`, `--dry-run` | Print the plan without changing anything. |
| `-q`, `--quiet` | Print only the summary line. |

Exit codes: `0` success, `1` runtime error or files skipped during undo, `2` invalid usage.

## Configuration

If a `.tidydir.toml` file exists in the target directory it is used automatically; otherwise pass one with `--config`. Every key is optional.

```toml
fallback = "Misc"
ignore = ["*.part", "*.crdownload", "desktop.ini"]
replace_defaults = false

[categories]
Photos = ["jpg", "jpeg", "png", "heic"]
Ebooks = ["epub", "mobi"]
```

| Key | Description |
| --- | --- |
| `fallback` | Folder for files that match no category. Default: `Other`. |
| `ignore` | Glob patterns (case-insensitive) for files to leave in place. |
| `replace_defaults` | When `true`, only your categories are used. Otherwise they are merged with the built-in ones, and yours win on conflicts. |
| `[categories]` | Folder name → list of extensions (with or without the leading dot). |

Built-in categories: `Images`, `Documents`, `Archives`, `Audio`, `Video`, `Code`, `Installers`. See [`tidydir.example.toml`](tidydir.example.toml).

## How undo works

Each `sort` appends a run to `.tidydir-journal.json` in the target directory, storing relative paths so the folder can be moved or renamed in between. `undo` pops the most recent run and moves each file back. A file is skipped — and reported — if it has been deleted since, or if something new now occupies its original location; nothing is ever overwritten.

## Development

```bash
pip install -e ".[dev]"
pytest
```

## License

[MIT](LICENSE)
