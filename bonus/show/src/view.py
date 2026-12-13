"""The run the slides read: trace.json turned into plain data, once."""

import ast
from pathlib import Path

from pydantic import BaseModel, ValidationError

from src.errors import FileError
from src.models import DEFAULT_MODEL
from src.trace import MaskTrace, PromptTrace, RunTrace, Step, ValueTrace

#  the Benchmarks columns: an integer counts as a number
KINDS = ["name", "number", "string", "boolean"]


class StepView(BaseModel):
    """One step of a value: a model token, a true/false, or a heal."""

    type: str
    piece: str = ""
    top: list[tuple[str, float | None]] = []
    closes: bool = False
    kept: str = ""
    shape: str = ""
    allowed: int = 0
    bonus: bool = False
    own: tuple[str, float] | None = None
    seconds: float = 0.0
    calls: int = 1
    new: bool = False


class ValueView(BaseModel):
    """One value: its key, its type, its final JSON and its steps."""

    key: str
    kind: str
    json_text: str
    steps: list[StepView]


class PromptView(BaseModel):
    """One prompt as the slides need it."""

    request: str
    function: str
    seconds: float
    calls: dict[str, int]
    name_pieces: list[tuple[str, bool]]
    values: list[ValueView]
    parts: list[tuple[str, str]]
    tokens: list[tuple[int, str]]
    values_prompt_tokens: int
    options: dict[str, list[str]]
    function_steps: list[Step]
    shortlist: list[str]
    answer: dict[str, object] | None
    error: str | None


class RunView(BaseModel):
    """One run: the model, its numbers and its prompts."""

    model: str
    vocabulary: int
    request_bias: float
    prompts: list[PromptView]
    functions: list[dict[str, object]]
    functions_file: str
    input_file: str
    output_file: str
    report_file: str
    masks: dict[str, MaskTrace]
    report: dict[str, list[dict[str, object]]]
    seconds: float
    path: str


def load(path: Path) -> tuple[list[RunView], int]:
    """The views to show and the one to start with (Qwen in a compare).

    Args:
        path: a trace file, or a folder of traces.
    Returns:
        the runs to show, and which one comes first.
    Raises:
        FileError: a trace cannot be read, or the folder has none.
    """
    if not path.is_dir():
        return [view_of(read_trace(path), path)], 0
    files = sorted(path.glob("*_trace.json"))
    traces = [read_trace(one) for one in files]
    if not traces:
        raise FileError(f"no *_trace.json in {path} (make run MODEL=all)")
    names = [trace.model for trace in traces]
    start = names.index(DEFAULT_MODEL.name) if DEFAULT_MODEL.name in names \
        else 0
    return [view_of(trace, one) for trace, one in zip(traces, files)], \
        start


def read_trace(path: Path) -> RunTrace:
    """Read one trace file; a missing or broken one is a FileError."""
    try:
        with open(path, encoding="utf-8") as file:
            return RunTrace.model_validate_json(file.read())
    except OSError as error:
        raise FileError(f"cannot read trace {path}: {error}") from error
    except (ValidationError, ValueError) as error:
        raise FileError(f"not a trace file: {path}") from error


def view_of(trace: RunTrace, path: Path) -> RunView:
    """The whole run as plain data.

    Args:
        trace: the trace of the run.
        path: the trace file.
    Returns:
        the run's data the slides read.
    """
    #  in run order: a mask is new the first time a value uses it
    seen: set[str] = set()
    prompts = [prompt_view(entry, seen) for entry in trace.prompts]
    return RunView(model=trace.model, vocabulary=trace.vocabulary,
                   request_bias=trace.request_bias, prompts=prompts,
                   functions=trace.functions,
                   functions_file=trace.functions_file,
                   input_file=trace.input_file,
                   output_file=trace.output_file,
                   report_file=trace.report_file, masks=trace.masks,
                   report=report_lists(trace), seconds=trace.seconds,
                   path=str(path))


def report_lists(trace: RunTrace) -> dict[str, list[dict[str, object]]]:
    """errors.json's 3 lists, empty when the run had no problem."""
    found: dict[str, list[dict[str, object]]] = {}
    for kind in ("rejected_functions", "rejected_prompts", "failed_calls"):
        entries = trace.report.get(kind, [])
        found[kind] = list(entries) if isinstance(entries, list) else []
    return found


def prompt_view(entry: PromptTrace, seen: set[str]) -> PromptView:
    """One prompt: answer, time, calls by purpose, the name, the values.

    Args:
        entry: the trace of one prompt.
        seen: the masks already shown, updated here.
    Returns:
        the prompt's data the slides read.
    """
    values = [value_view(value, seen) for value in entry.values]
    calls = dict.fromkeys(KINDS, 0)
    calls["name"] = sum(1 for s in entry.function_steps if s.by == "model")
    for value in values:
        kind = "number" if value.kind == "integer" else value.kind
        calls[kind] += sum(step.calls for step in value.steps
                           if step.type != "heal")
    return PromptView(request=entry.request, function=entry.chosen,
                      seconds=entry.seconds, calls=calls,
                      name_pieces=name_pieces(entry), values=values,
                      parts=entry.parts, tokens=entry.tokens,
                      values_prompt_tokens=entry.values_prompt_tokens,
                      options=entry.function_options,
                      function_steps=entry.function_steps,
                      shortlist=entry.shortlist, answer=entry.answer,
                      error=entry.error)


def name_pieces(entry: PromptTrace) -> list[tuple[str, bool]]:
    """The name's tokens, each with True if the model had to choose it."""
    alive = list(entry.function_options.values())
    winner = entry.function_options.get(entry.chosen + '"', [])
    pieces = []
    for position, piece in enumerate(winner):
        column = {option[position] for option in alive
                  if len(option) > position}
        pieces.append((piece, len(column) > 1))
        alive = [option for option in alive
                 if len(option) > position and option[position] == piece]
    return pieces


def value_view(value: ValueTrace, seen: set[str]) -> ValueView:
    """One value with its steps in the shape the slides draw."""
    if value.type == "boolean":
        steps = [boolean_step(value)]
    else:
        steps = [fill_step(step, seen) for step in value.steps
                 if step.by == "model" or step.mask == "heal"]
    return ValueView(key=value.key, kind=value.type,
                     json_text=value.json_text, steps=steps)


def fill_step(step: Step, seen: set[str]) -> StepView:
    """A model token of a number or string, or Python's heal.

    Args:
        step: the trace of one step.
        seen: the masks already shown, updated here.
    Returns:
        the step's data the slides read.
    """
    if step.by == "python":
        return StepView(type="heal", piece=step.text)
    _, _, shape = step.mask.partition(" ")
    new = step.mask not in seen
    seen.add(step.mask)
    return StepView(type="fill", piece=step.text, top=list(step.ranking[:3]),
                    new=new, closes=step.closes, kept=step.kept,
                    shape=ast.literal_eval(shape) if shape else "",
                    allowed=step.allowed_count or 0, bonus=step.bonus,
                    own=step.without_bonus, seconds=step.seconds)


def boolean_step(value: ValueTrace) -> StepView:
    """Build a true/false step, its options scored by the first call."""
    calls = [step for step in value.steps if step.by == "model"]
    scores: dict[str, float | None] = dict.fromkeys(value.options)
    first = dict(calls[0].ranking) if calls else {}
    for option, pieces in value.options.items():
        found = [first[piece] for piece in pieces if piece in first]
        if found:
            scores[option] = found[0]
    ranked = sorted(scores.items(), key=best_first)
    return StepView(type="boolean", piece=value.json_text, top=ranked,
                    calls=len(calls),
                    seconds=sum(step.seconds for step in calls))


def best_first(pair: tuple[str, float | None]) -> float:
    """Sort key, best score first; no score (or exactly 0.0) goes last."""
    return -(pair[1] or -1e9)
