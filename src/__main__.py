"""Command line entry point: uv run python -m src [--model NAME].

Usage:
    uv run python -m src [--functions_definition F] [--input I]
        [--output O] [--model M]
"""

import argparse
import json
import sys
import time
from contextlib import suppress
from pathlib import Path
from typing import TYPE_CHECKING

from .errors import ErrorReport, FailedCall, FileError, ModelError
from .models import ALL_MODELS, DEFAULT_MODEL, MODELS
from .settings import (
    DEFAULT_FUNCTIONS,
    DEFAULT_INPUT,
    DEFAULT_OUTPUT,
    Settings,
)
from .input import load_functions, load_prompts
from .schema import FunctionCall, FunctionCatalog, Prompt
from .constraints import Masks
from .output import write_json, write_text
from .trace import RECORDER, RunTrace, trace_text

# llm_cache and decoder import llm_sdk, which loads torch (the AI library)
# in about 9 s. So they are imported inside the functions, once the inputs
# are known good, and a missing or broken file is reported fast.
if TYPE_CHECKING:
    from .llm_cache import LLMCache


def main(argv: list[str] | None = None) -> int:
    """Run the program; never show a Python crash report (traceback).

    Prints an unexpected error as one short line.

    Args:
        argv: the command line words, or None to read the real ones.
            Defaults to None.
    Returns:
        the exit code, 0 when all went well, 1 on an error.
    """
    settings = _parse_args(argv)
    try:
        return _run(settings)
    #  safety net: any bug becomes one line, not a traceback
    except Exception as error:
        print(f"error: unexpected: {error}", file=sys.stderr)
        return 1


def _parse_args(argv: list[str] | None = None) -> Settings:
    """Turn the command line into Settings."""
    parser = argparse.ArgumentParser(
        prog="python -m src",
        description="Translate prompts into structured function calls.",
    )
    parser.add_argument(
        "--functions_definition",
        type=Path,
        default=DEFAULT_FUNCTIONS,
        help="JSON file describing the callable functions.",
    )
    parser.add_argument(
        "--input",
        dest="input_file",
        type=Path,
        default=DEFAULT_INPUT,
        help="JSON file holding the natural language prompts.",
    )
    parser.add_argument(
        "--output",
        dest="output_file",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="JSON file to write the generated function calls to.",
    )
    parser.add_argument(
        "--model",
        type=str.lower,
        choices=MODELS,
        default=DEFAULT_MODEL.keys[0],
        metavar="MODEL",
        help=f"LLM to generate with: {_model_keys()}.",
    )
    namespace = parser.parse_args(argv)
    return Settings(
        functions_definition=namespace.functions_definition,
        input_file=namespace.input_file,
        output_file=namespace.output_file,
        model=MODELS[namespace.model],
    )


def _model_keys() -> str:
    """The short key of each model, the default one marked."""
    keys = [model.keys[0] for model in ALL_MODELS]
    keys[ALL_MODELS.index(DEFAULT_MODEL)] += " (default)"
    return ", ".join(keys)


def _run(settings: Settings) -> int:
    """Load, decode, write; return the exit code (0 fine, 1 error)."""
    #  a stopwatch: read it again at the end, the gap is the run's time
    start = time.perf_counter()
    try:
        fn_catalog, prompts, report = _load_inputs(settings)
        _print_loaded(settings, fn_catalog, prompts)
        llm_cache = _load_model(settings, fn_catalog)
        print(f"model {settings.model.name} loaded", flush=True)
        _start_trace(settings, llm_cache, fn_catalog)
        solved, failed = _run_prompts(llm_cache, fn_catalog, prompts)
        report.failed_calls.extend(failed)
        _write_outputs(settings, solved, report)
        _save_trace(settings, report, start)
    except (FileError, ModelError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    _print_summary(settings, len(solved), len(prompts), start)
    return 0


def _load_inputs(
    settings: Settings,
) -> tuple[FunctionCatalog, list[Prompt], ErrorReport]:
    """Check the paths, load both files; a bad or empty one stops the run."""
    settings.check_inputs()
    fn_catalog, rejected_functions = load_functions(
        settings.functions_definition,
    )
    prompts, rejected_prompts = load_prompts(settings.input_file)
    report = ErrorReport(
        rejected_functions=rejected_functions,
        rejected_prompts=rejected_prompts,
    )
    if fn_catalog is None:
        _save_error_reports(settings, report)
        raise FileError("no valid functions found")
    if not prompts:
        _save_error_reports(settings, report)
        raise FileError("no valid prompts found")
    return fn_catalog, prompts, report


def _print_loaded(
    settings: Settings, fn_catalog: FunctionCatalog, prompts: list[Prompt]
) -> None:
    """Say what was loaded, before the model's slow start."""
    print(f"{len(fn_catalog.functions)} functions loaded from "
          f"{settings.functions_definition}")
    print(f"{len(prompts)} prompts loaded from {settings.input_file}")
    print(f"loading model {settings.model.name}...", flush=True)


def _load_model(
    settings: Settings, fn_catalog: FunctionCatalog
) -> "LLMCache":
    """Load the model; functions too big for one call stop the run."""
    from .llm_cache import LLMCache
    from .limits import check_catalog

    llm_cache = LLMCache.build(settings.model)
    check_catalog(llm_cache, fn_catalog)
    return llm_cache


def _start_trace(
    settings: Settings, cache: "LLMCache", fn_catalog: FunctionCatalog
) -> None:
    """Start recording every step of the run, for the show to replay."""
    from .fill import REQUEST_BIAS

    RECORDER.start(RunTrace(
        request_bias=REQUEST_BIAS,
        model=settings.model.name,
        functions_file=str(settings.functions_definition),
        input_file=str(settings.input_file),
        output_file=str(settings.output_file),
        report_file=str(settings.report_file),
        vocabulary=len(cache.table),
        functions=[function.model_dump()
                   for function in fn_catalog.functions],
    ))


def _run_prompts(
    cache: "LLMCache", fn_catalog: FunctionCatalog, prompts: list[Prompt],
) -> tuple[list[dict[str, object]], list[FailedCall]]:
    """Decode every prompt; return (solved, failed)."""
    from .decoder import build_answer

    masks = Masks(table=cache.table)
    solved = []
    failed = []
    for number, prompt in enumerate(prompts, start=1):
        result = build_answer(cache, masks, fn_catalog, prompt)
        _print_prompt(number, len(prompts), result)
        if isinstance(result, FailedCall):
            failed.append(result)
        else:
            solved.append(result.model_dump())
    return solved, failed


def _print_prompt(
    number: int, total: int, result: FunctionCall | FailedCall
) -> None:
    """One line per prompt: its call as JSON, or why it failed."""
    if isinstance(result, FailedCall):
        print(f"prompt {number}/{total} failed: {result.error}", flush=True)
        return
    line = json.dumps(result.model_dump(), ensure_ascii=False)
    print(f"prompt {number}/{total} decoded: {line}", flush=True)


def _write_outputs(
    settings: Settings, solved: list[dict[str, object]], report: ErrorReport
) -> None:
    """Write the calls, then the report (even if writing the calls failed)."""
    try:
        write_json(settings.output_file, solved)
    finally:
        _save_error_reports(settings, report)


def _save_trace(
    settings: Settings, report: ErrorReport, start: float
) -> None:
    """Save every step of the run; failing is only a warning."""
    if RECORDER.run is None:
        return
    RECORDER.run.seconds = round(time.perf_counter() - start, 1)
    RECORDER.run.report = report.model_dump()
    try:
        write_text(settings.trace_file, trace_text(RECORDER.run))
    except FileError as error:
        print(f"warning: {error}", file=sys.stderr)
        return
    print(f"trace saved to {settings.trace_file}")


def _print_summary(
    settings: Settings, solved: int, total: int, start: float
) -> None:
    """Print the score and time (the subject limit is 300 s)."""
    elapsed = time.perf_counter() - start
    #  rounded first, so 119.7 s is "2m 0s", not "1m 60s"
    minutes, seconds = divmod(round(elapsed), 60)
    print(
        f"{settings.model.name}: {solved}/{total} prompts "
        f"solved in {minutes}m {seconds}s "
        f"-> {settings.output_file}"
    )


def _save_error_reports(settings: Settings, report: ErrorReport) -> None:
    """Write the error report, if any; failing is only a warning."""
    if not report.total:
        #  a clean run: no report, so an older one must not stay behind
        with suppress(OSError):
            settings.report_file.unlink(missing_ok=True)
        return
    try:
        write_json(settings.report_file, report.model_dump())
    except FileError as error:
        print(f"warning: {error}", file=sys.stderr)
        return
    print(
        f"{report.total} problem(s), details in {settings.report_file}",
        file=sys.stderr,
    )


if __name__ == "__main__":
    sys.exit(main())
