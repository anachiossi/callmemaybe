"""Writing JSON files: the calls and the error report."""

import json
from contextlib import suppress
from pathlib import Path

from .errors import FileError


def write_json(path: Path, data: object) -> None:
    """Write data to path as indented JSON, never leaving it half-written."""
    #  ensure_ascii=False: é is written as é, not as the code \u00e9
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def write_text(path: Path, text: str) -> None:
    """Write text to path, never leaving it half-written.

    Args:
        path: the file to write.
        text: the text to write.
    Raises:
        FileError: the file cannot be written.
    """
    temporary = path.with_suffix(".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with temporary.open("w", encoding="utf-8") as file:
            file.write(text)
        #  renamed only once complete: the .json is always the old file
        #  or the whole new one, even after a crash mid-write
        temporary.replace(path)
    except OSError as error:
        #  delete the half-written .tmp; report the first failure, not this
        with suppress(OSError):
            temporary.unlink(missing_ok=True)
        raise FileError(f"Cannot write file {path}: {error}") from error
