"""What can go wrong: the exceptions and the error report."""

from pydantic import BaseModel


class CallMeMaybeError(Exception):
    """The family every error of this program belongs to."""


class FileError(CallMeMaybeError):
    """A file is missing, unreadable, malformed, or unwritable."""


class ModelError(CallMeMaybeError):
    """The model or its tokenizer cannot be used."""


class PromptError(CallMeMaybeError):
    """One prompt failed; the run goes on with the next."""


class RejectedEntry(BaseModel):
    """An input entry (function or prompt) that was skipped, and why."""

    entry: object
    error: str


class FailedCall(BaseModel):
    """A readable request the model could not answer with a valid call."""

    prompt: str
    generated: object | None = None
    error: str


class ErrorReport(BaseModel):
    """Everything this run could not use, written as one JSON file."""

    rejected_functions: list[RejectedEntry] = []
    rejected_prompts: list[RejectedEntry] = []
    failed_calls: list[FailedCall] = []

    @property
    def total(self) -> int:
        """How many problems the report lists, all kinds together."""
        return (
            len(self.rejected_functions)
            + len(self.rejected_prompts)
            + len(self.failed_calls)
        )
