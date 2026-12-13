"""Start the show: python -m bonus.show.src [TRACE or compare folder].

Usage:
    uv run python -m bonus.show.src [TRACE or compare folder]
"""

import sys
from pathlib import Path

from src.errors import FileError
from src.settings import DEFAULT_TRACE
from .view import load


def main(argv: list[str]) -> int:
    """Load the run, then play the slides; return the exit code.

    Prints a short message if there is nothing to show.

    Args:
        argv: the command line words after the program name.
    Returns:
        the exit code, 0 when the show ran, 1 on an error.
    Raises:
        ModuleNotFoundError: a module other than textual or rich is missing.
    """
    path = Path(argv[0]) if argv else DEFAULT_TRACE
    if not path.exists():
        target = "make run MODEL=all" if path.name.startswith("compare_") \
            else "make run"
        print(f"nothing to show yet: run {target} first, then make show",
              file=sys.stderr)
        return 1
    try:
        views, start = load(path)
    except FileError as error:
        print(f"error: {error} (make run writes one)", file=sys.stderr)
        return 1
    try:
        from .show import play
    except ModuleNotFoundError as error:
        if error.name not in ("textual", "rich"):
            raise
        print("error: the show needs textual: run make show",
              file=sys.stderr)
        return 1
    play(views, start)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
