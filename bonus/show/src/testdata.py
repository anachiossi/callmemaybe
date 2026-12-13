"""The test shows' data: the tester's sets, and helpers on its runs."""

import io
import json
from collections.abc import Sequence
from typing import Any

from rich.console import Console
from rich.table import Table
from rich.text import Text

from .engine import BAD, DIM, GREY, OK, SOFT, TEXT
from .content import (AND_LIST_1, ANSWER_TEXT_1, ANSWER_TEXT_2, CALL_TEXT_1,
                      CLOCK_1, CLOCK_2, HEADER_LINES_1, HEADER_LINES_2, LIMIT,
                      MODE_TEXT_1, MODE_TEXT_2, MODE_TEXT_3)

#  the tester's sets, in its order
SETS = ["errors", "subject", "moulinette", "peers", "hard"]
#  the tester's target: 90% right answers (every case for errors)
TARGET = 0.9
#  from here a score is white, under it red
HALF = 0.5
#  the title in the main show's block letters (ANSI Shadow)
TITLE = [
    "████████╗███████╗███████╗████████╗",
    "╚══██╔══╝██╔════╝██╔════╝╚══██╔══╝",
    "   ██║   █████╗  ███████╗   ██║   ",
    "   ██║   ██╔══╝  ╚════██║   ██║   ",
    "   ██║   ███████╗███████║   ██║   ",
    "   ╚═╝   ╚══════╝╚══════╝   ╚═╝   ",
]
#  the unhinged show's title, in the same letters
UNHINGED = [
    "██╗   ██╗███╗   ██╗██╗  ██╗██╗███╗   ██╗ ██████╗ ███████╗██████╗ ",
    "██║   ██║████╗  ██║██║  ██║██║████╗  ██║██╔════╝ ██╔════╝██╔══██╗",
    "██║   ██║██╔██╗ ██║███████║██║██╔██╗ ██║██║  ███╗█████╗  ██║  ██║",
    "██║   ██║██║╚██╗██║██╔══██║██║██║╚██╗██║██║   ██║██╔══╝  ██║  ██║",
    "╚██████╔╝██║ ╚████║██║  ██║██║██║ ╚████║╚██████╔╝███████╗██████╔╝",
    " ╚═════╝ ╚═╝  ╚═══╝╚═╝  ╚═╝╚═╝╚═╝  ╚═══╝ ╚═════╝ ╚══════╝╚═════╝ ",
]
#  the stage's columns and rows in a 120 × 36 terminal
STAGE_WIDTH = 72
STAGE_ROWS = 28
#  the side box's columns, and its rows under the big number (120 × 36)
BOX_WIDTH = 34
BOX_ROWS = 19
#  more runs than this: the set tables show the runs with the masks only
MAX_COLUMNS = 6
#  measures how many lines a wrapped text takes (prints nothing)
MEASURE = Console(file=io.StringIO())
Run = dict[str, Any]
Row = dict[str, Any]


def right_total(run: Run, name: str) -> tuple[int, int] | None:
    """Right answers of one set in one run (None: not run)."""
    rows = run["verdicts"].get(name)
    if name in run["right"]:
        right, total = run["right"][name]
        return int(right), int(total)
    if rows:
        return sum(bool(row["ok"]) for row in rows), len(rows)
    return None


def reached(name: str, pair: tuple[int, int]) -> bool:
    """The tester's goal: every errors case, 90% of the others."""
    right, total = pair
    return right == total if name == "errors" else right / total >= TARGET


def needed(total: int) -> int:
    """The fewest right answers that reach 90% of `total`."""
    return next(right for right in range(total + 1)
                if right / total >= TARGET)


def set_seconds(run: Run, name: str) -> float | None:
    """Return the seconds of one set (for errors, its cases added up)."""
    if name == "errors":
        rows = run["verdicts"].get("errors") or []
        return sum(float(row.get("seconds", 0)) for row in rows) or None
    seconds = run["seconds"].get(name)
    return None if seconds is None else float(seconds)


def clock(seconds: float) -> str:
    """0.2s, 31s, 6m 00s, or 2h 12m for the longest."""
    if seconds < 1:
        return f"{seconds:.2f}s"
    if seconds < 10:
        return f"{seconds:.1f}s"
    whole = round(seconds)
    if whole < 60:
        return f"{whole}s"
    minutes, rest = divmod(whole, 60)
    if minutes < 60:
        return CLOCK_2.format(minutes=minutes, rest=rest)
    hours, minutes = divmod(minutes, 60)
    return CLOCK_1.format(hours=hours, minutes=minutes)


def time_text(seconds: float | None) -> Text:
    """A set's time: red over the subject's 5 min limit."""
    if seconds is None:
        return Text("·", style=DIM)
    return Text(clock(seconds), style=BAD if seconds >= LIMIT else SOFT)


def label_text(label: str) -> str:
    """Turn a label into words (qwen unconstrained -> qwen, unconstrained)."""
    return label.replace(" unconstrained", ", unconstrained")


def header_lines(label: str, run: Run) -> list[str]:
    """A column header on 2 lines: the model, then "no masks" or stopped."""
    notes = []
    if run["mode"] == "unconstrained":
        notes.append(HEADER_LINES_1)
    if label.endswith("(stopped)"):
        notes.append(HEADER_LINES_2)
    return [str(run["model"]), ", ".join(notes)]


def mode_text(run: Run, label: str) -> str:
    """With or without the masks, and whether the run was stopped."""
    text = (MODE_TEXT_1 if run["mode"] == "constrained"
            else MODE_TEXT_2)
    if label.endswith("(stopped)"):
        text += MODE_TEXT_3
    return text


def call_text(call: dict[str, Any] | None) -> str:
    """fn_add {"a": 2, "b": 3}, or "no call"."""
    if not call:
        return CALL_TEXT_1
    return (f"{call.get('name')} "
            f"{json.dumps(call.get('parameters'), ensure_ascii=False)}")


def answer_text(got: dict[str, Any] | None,
                expected: dict[str, Any] | None) -> str:
    """A run's call, said by how it differs from the expected one.

    Args:
        got: the run's call, or None.
        expected: the expected call, or None.
    Returns:
        a short line on the run's call.
    """
    if not got or not expected:
        return call_text(got)
    if got == expected:
        return ANSWER_TEXT_1
    if got.get("name") != expected.get("name"):
        return call_text(got)
    mine = got.get("parameters") or {}
    want = expected.get("parameters") or {}
    other = {key: value for key, value in mine.items()
             if want.get(key, None) != value or key not in want}
    if not other or set(mine) != set(want):
        return call_text(got)
    return ANSWER_TEXT_2 + json.dumps(other, ensure_ascii=False)


def score_text(name: str, pair: tuple[int, int] | None) -> Text:
    """right/total: green at the target, white from half, red under."""
    if pair is None:
        return Text("·", style=DIM)
    right, total = pair
    half = bool(total) and right / total >= HALF
    style = OK if reached(name, pair) else TEXT if half else BAD
    return Text(pair_text(pair), style=style)


def cell(text: Text, width: int, justify: str = "center") -> Text:
    """A text padded to `width` cells (never cut): one column of a line."""
    padded = text.copy()
    #  rich's align() pads to the width but cuts a longer text, so not here
    if padded.cell_len < width:
        padded.align("right" if justify == "right" else "center", width)
    return padded


def line_of(cells: Sequence[Text], space: int = 1) -> Text:
    """Put cells side by side, `space` spaces between."""
    return Text(" " * space).join(cells)


def text_rows(text: str, width: int) -> int:
    """How many lines a text takes once wrapped at `width`."""
    return len(Text(text).wrap(MEASURE, width))


def shown_runs(runs: dict[str, Run]) -> dict[str, Run]:
    """Too many runs for the columns: only the ones with the masks."""
    if len(runs) <= MAX_COLUMNS:
        return runs
    return {label: run for label, run in runs.items()
            if run["mode"] == "constrained"}


def finished(runs: dict[str, Run], name: str) -> dict[str, Run]:
    """The runs that have answers in this set."""
    return {label: run for label, run in runs.items()
            if run["verdicts"].get(name)}


def three_columns(head: tuple[str, ...], rows: Sequence[Sequence[str | Text]]
                  ) -> Table:
    """A name, then its values under their grey titles, each in its column.

    Args:
        head: the titles of the value columns.
        rows: each row's name and its values.
    """
    table = Table.grid(padding=(0, 2))
    table.add_column(style=GREY, no_wrap=True)
    for _ in head:
        table.add_column(justify="right", no_wrap=True)
    table.add_row("", *(Text(title, style=GREY) for title in head))
    for row in rows:
        table.add_row(*row)
    return table


def and_list(words: list[str]) -> str:
    """a, b and c."""
    if len(words) < 2:
        return "".join(words)
    return ", ".join(words[:-1]) + AND_LIST_1 + words[-1]


def pair_text(pair: tuple[int, int]) -> str:
    """7/11."""
    return f"{pair[0]}/{pair[1]}"
