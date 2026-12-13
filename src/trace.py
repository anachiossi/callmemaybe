"""The run's traces, every step of every prompt for the show."""

import json
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field


def readable(text: str) -> str:
    r"""A token's text the JSON file can hold, half chars as \xf0\x9f."""
    return text.encode("utf-8", "surrogateescape").decode(
        "utf-8", "backslashreplace")


Readable = Annotated[str, AfterValidator(readable)]


class Step(BaseModel):
    """One piece of an answer: a token the model picked, or Python text.

    Attributes:
        by: who wrote it
        text: the readable piece
        best_score: the winner's score. (model pieces only)
        ranking: the best few tokens and their scores, winner first.
        ranking_unmasked: the favourites before the mask. (function choice
            only)
        bonus: if the request bonus helped the winner. (text values only)
        without_bonus: the model's own pick without the bonus, if different.
        closes: if the token ends the value; Python writes the rest of the
            JSON.
        kept: if the last token also holds the closing quote.
        mask: which rule + situation.
        allowed_count: how many tokens that mask allowed.
        seconds: how long the step took.
    """

    #  an unknown key (from an older trace) is an error, not ignored
    model_config = ConfigDict(extra="forbid")

    by: Literal["model", "python"]
    text: Readable
    best_score: float | None = None
    ranking: list[tuple[Readable, float]] = Field(default_factory=list)
    ranking_unmasked: list[tuple[Readable, float]] = Field(
        default_factory=list)
    bonus: bool = False
    without_bonus: tuple[Readable, float] | None = None
    closes: bool = False
    kept: Readable = ""
    mask: str = ""
    allowed_count: int | None = None
    seconds: float = 0.0


class ValueTrace(BaseModel):
    """One value of the answer: its key, type, pieces, and final JSON."""

    key: str
    type: str
    options: dict[str, list[str]] = Field(default_factory=dict)
    steps: list[Step] = Field(default_factory=list)
    json_text: str = ""


class PromptTrace(BaseModel):
    """One request, from choosing the function to the finished answer.

    Attributes:
        parts: the full text the model read, in labelled parts.
        tokens: the same text as tokens (id, text).
        values_prompt_tokens: length of the shorter text used for the values.
        function_options: each function name as tokens.
        function_steps: the choice, step by step.
        chosen: the winning function.
        shortlist: the functions kept for writing the values.
        answer: the finished call.
        error: why it failed, if it did.
        seconds: how long the prompt took.
    """

    #  an unknown key (from an older trace) is an error, not ignored
    model_config = ConfigDict(extra="forbid")

    request: str
    parts: list[tuple[str, str]] = Field(default_factory=list)
    tokens: list[tuple[int, str]] = Field(default_factory=list)
    values_prompt_tokens: int = 0
    function_options: dict[str, list[str]] = Field(default_factory=dict)
    function_steps: list[Step] = Field(default_factory=list)
    chosen: str = ""
    shortlist: list[str] = Field(default_factory=list)
    values: list[ValueTrace] = Field(default_factory=list)
    answer: dict[str, object] | None = None
    error: str | None = None
    seconds: float = 0.0


class MaskTrace(BaseModel):
    """One mask: how many tokens it allows, and the first few of them."""

    allowed: int
    sample: list[Readable] = Field(default_factory=list)


class RunTrace(BaseModel):
    """The whole run: which model, which files, and every prompt.

    Attributes:
        vocabulary: how many tokens the model knows.
        request_bias: the size of the request bonus used (src/fill.py).
        masks: each mask built, size and first allowed tokens.
        report: the error report as written (empty lists mean no problems).
    """

    model: str
    functions_file: str
    input_file: str
    output_file: str = ""
    report_file: str = ""
    vocabulary: int
    request_bias: float = 0.0
    functions: list[dict[str, object]] = Field(default_factory=list)
    masks: dict[str, MaskTrace] = Field(default_factory=dict)
    prompts: list[PromptTrace] = Field(default_factory=list)
    report: dict[str, object] = Field(default_factory=dict)
    seconds: float = 0.0


class Recorder(BaseModel):
    """Writes down each step while the decoder works, once a run starts."""

    run: RunTrace | None = None

    def start(self, run: RunTrace) -> None:
        """Start recording a run."""
        self.run = run

    def begin_prompt(self, request: str, parts: list[tuple[str, str]],
                     tokens: list[tuple[int, str]]) -> None:
        """Begin a new prompt: the next steps go to its function choice."""
        if self.run is not None:
            self.run.prompts.append(
                PromptTrace(request=request, parts=parts, tokens=tokens))

    def begin_value(self, key: str, value_type: str) -> None:
        """Begin a value: the next steps go to it."""
        current = self.current()
        if current is not None:
            current.values.append(ValueTrace(key=key, type=value_type))

    def set_options(self, options: dict[str, list[str]]) -> None:
        """Write down the options of the choice being made now."""
        current = self.current()
        if current is None:
            return
        if current.values:
            current.values[-1].options = options
        else:
            current.function_options = options

    def add_step(self, step: Step) -> None:
        """Write down a step: in the latest value, or the function choice."""
        current = self.current()
        if current is None:
            return
        if current.values:
            current.values[-1].steps.append(step)
        else:
            current.function_steps.append(step)

    def current(self) -> PromptTrace | None:
        """The prompt being worked on, or None when not recording."""
        if self.run is None or not self.run.prompts:
            return None
        return self.run.prompts[-1]


# The one recorder of a run: the decoder writes to it, __main__ saves it.
RECORDER = Recorder()


def trace_text(run: RunTrace) -> str:
    """The trace as JSON, for the show to read."""
    #  exclude_defaults: leave out empty fields (a Python piece has no score)
    data = run.model_dump(exclude_defaults=True)
    return json.dumps(data, ensure_ascii=False) + "\n"
