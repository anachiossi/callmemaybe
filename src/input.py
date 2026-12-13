"""Reading the two input files; bad entries are skipped and reported."""

import json
import sys
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from .errors import FileError, RejectedEntry
from .schema import FunctionCatalog, FunctionDefinition, Prompt


def load_functions(
    path: Path,
) -> tuple[FunctionCatalog | None, list[RejectedEntry]]:
    """Load a list of function definitions from a JSON file."""
    data = _read_json_list(path, "functions definition")
    loaded, rejected = _load_entries(data, FunctionDefinition)
    functions, repeats = _drop_duplicates(loaded)
    rejected.extend(repeats)
    if not functions:
        return None, rejected
    return FunctionCatalog(functions=functions), rejected


def load_prompts(
    path: Path,
) -> tuple[list[Prompt], list[RejectedEntry]]:
    """Load a list of prompts from a JSON file."""
    data = _read_json_list(path, "input")
    return _load_entries(data, Prompt)


def _read_json_list(path: Path, label: str) -> list[object]:
    """Read a JSON file whose top level must be a list."""
    text = _read_text(path, label)
    data = _parse_json(text, path, label)
    if not isinstance(data, list):
        raise FileError(f"Expected a JSON list in {path}")
    return data


def _read_text(path: Path, label: str) -> str:
    """The file's text; it must be readable UTF-8."""
    try:
        return path.read_text(encoding="utf-8")
    except OSError as error:
        raise FileError(
            f"Cannot read {label} file {path}: {error}"
        ) from error
    except UnicodeDecodeError as error:
        raise FileError(f"{label} file is not UTF-8 text: {path}") from error


def _parse_json(text: str, path: Path, label: str) -> object:
    """The parsed JSON; it must be valid."""
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise FileError(f"Invalid {label} file: {path}") from error


# ModelT stands for whichever model type is passed in: give Prompt, get
# a list of Prompt back. bound=BaseModel: only pydantic models allowed.
ModelT = TypeVar("ModelT", bound=BaseModel)


def _load_entries(
    data: list[object],
    model: type[ModelT],
) -> tuple[list[ModelT], list[RejectedEntry]]:
    """Check each entry against model: keep the good, reject the rest."""
    valid: list[ModelT] = []
    rejected: list[RejectedEntry] = []
    for item in data:
        if not isinstance(item, dict):
            message = f"expected object, got {type(item).__name__}"
            rejected.append(_reject(item, message))
            continue
        try:
            valid.append(model.model_validate(item))
        except ValidationError as error:
            message = _first_message(error)
            rejected.append(_reject(item, message))
    return valid, rejected


# pydantic's own message is 4 lines with a link; the report and the
# terminal want one: 'name: empty function name'.
def _first_message(error: ValidationError) -> str:
    """Reduce a pydantic error to one readable line."""
    first = error.errors()[0]
    message = str(first["msg"]).removeprefix("Value error, ")
    location = ".".join(str(part) for part in first["loc"])
    if location:
        return f"{location}: {message}"
    return message


def _reject(item: object, message: str) -> RejectedEntry:
    """Print why an entry is skipped and keep it for the report."""
    print(f"error: skipping entry: {message}", file=sys.stderr)
    return RejectedEntry(entry=item, error=message)


def _drop_duplicates(
    loaded: list[FunctionDefinition],
) -> tuple[list[FunctionDefinition], list[RejectedEntry]]:
    """Keep the first function of each name; reject the repeats."""
    functions: list[FunctionDefinition] = []
    repeats: list[RejectedEntry] = []
    seen: set[str] = set()
    for function in loaded:
        if function.name in seen:
            message = f"duplicate name {function.name}"
            #  exclude_unset: the entry as the file wrote it, nothing added
            entry = function.model_dump(exclude_unset=True)
            repeats.append(_reject(entry, message))
            continue
        seen.add(function.name)
        functions.append(function)
    return functions, repeats
