"""Where the program reads from and writes to."""

from pathlib import Path
from pydantic import BaseModel

from .errors import FileError
from .models import DEFAULT_MODEL, LLMModel

DEFAULT_FUNCTIONS = Path("data/input/functions_definition.json")
DEFAULT_INPUT = Path("data/input/function_calling_tests.json")
DEFAULT_OUTPUT = Path("data/output/function_calls.json")

# Where the list of problems is written.
DEFAULT_REPORT = Path("data/reports/errors.json")

# Every step of the run, recorded for the show (bonus/show) to replay.
DEFAULT_TRACE = Path("bonus/traces/trace.json")

# Longest input accepted, in tokens (the word pieces a model reads):
# functions + request + answer. 4096 is the smallest limit of the 6
# models (OLMo-2), so any model reads any accepted input. More = slower.
MAX_INPUT_TOKENS = 4096


class Settings(BaseModel):
    """How this run is configured: files, model and where to write."""

    functions_definition: Path
    input_file: Path
    output_file: Path
    report_file: Path = DEFAULT_REPORT
    model: LLMModel = DEFAULT_MODEL
    trace_file: Path = DEFAULT_TRACE

    def check_inputs(self) -> None:
        """Check that both input files exist and are files.

        Raises:
            FileError: a file is missing or is not a file.
        """
        expected = [
            ("functions definition", self.functions_definition),
            ("input", self.input_file),
        ]
        for label, path in expected:
            if not path.exists():
                raise FileError(f"{label} file not found: {path}")
            if not path.is_file():
                raise FileError(f"{label} path is not a file: {path}")
