"""call me maybe tester: run it from the root of the project to test.

    uv run python bonus/test/src/run_tests.py           errors, subject
    uv run python bonus/test/src/run_tests.py all       everything

Usage:
    uv run python bonus/test/src/run_tests.py [checks...] [--mode M]
        [--model M ...] [--patience P] [--force] [--machine]
        [--project DIR]
"""

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

try:
    from pydantic import BaseModel, ConfigDict
except ImportError:
    sys.exit("error: run it with uv run python bonus/test/src/run_tests.py")

HERE = Path(__file__).resolve().parent
CASES = HERE.parent / "cases"
SUBJECT = CASES / "subject"
ERRORS = CASES / "errors"
#  every run of the program rewrites it: the tester puts it back after
TRACE = Path("bonus") / "traces" / "trace.json"

#  the subject's time limit for one set
TIME_LIMIT = 300.0
#  how long the tester waits for one run before it stops it: only to
#  catch a hang, so generous (olmo needs about 15 min for peers)
SET_TIMEOUT = {"subject": 1800.0, "moulinette": 1800.0, "peers": 5400.0,
               "hard": 5400.0}
#  the same wait for one broken input of the errors set
ERROR_TIMEOUT = 600.0
TARGET = 0.90
CHECKS = ["errors", "subject", "moulinette", "peers", "hard"]
DEFAULT_CHECKS = CHECKS[:2]
#  --mode: the modes it runs, in order
MODES = {"constrained": ["constrained"], "unconstrained": ["unconstrained"],
         "both": ["constrained", "unconstrained"]}
#  lines of the model's loading, not messages of the program
NOISE = ("Loading weights", "HF_TOKEN", "it/s]")
#  saved results, one folder per machine (in the tested project)
SAVED = Path("bonus") / "test" / "saved"
#  the files each set reads and is scored against
SET_FILES = {"errors": [ERRORS, SUBJECT], "subject": [SUBJECT],
             "moulinette": [CASES / "moulinette"], "peers": [CASES / "peers"],
             "hard": [CASES / "hard"]}
#  everything printed so far, plain: a set's part is saved with it
LOG: list[str] = []


# ── records ──────────────────────────────────────────────────────────

class Machine(BaseModel):
    """This computer: a short folder name, its CPU, threads, memory."""

    name: str
    cpu: str
    threads: str
    memory: str


class SetResult(BaseModel):
    """One set: checks passed, right answers, seconds, each verdict.

    Attributes:
        stopped: a time limit stopped it, so it is never saved.
    """

    checks: list[int] = [0, 0]
    right: list[int] | None = None
    seconds: float | None = None
    verdicts: list[dict[str, Any]] = []
    stopped: bool = False


class ModelRun(BaseModel):
    """One model in one mode, and its sets in the order they ran.

    Attributes:
        model: the --model value given ("" for none).
        label: how the grid and saved/ name it ("qwen unconstrained").
    """

    model: str
    mode: str
    label: str
    sets: dict[str, SetResult] = {}

    def results(self) -> dict[str, Any]:
        """The run in the shape of results.json."""
        sets = self.sets.items()
        return {"model": self.model or "default", "mode": self.mode,
                "checks": {name: one.checks for name, one in sets},
                "right": {name: one.right for name, one in sets
                          if one.right is not None},
                "seconds": {name: one.seconds for name, one in sets
                            if one.seconds is not None},
                "verdicts": {name: one.verdicts for name, one in sets
                             if one.verdicts}}


class SavedSet(BaseModel):
    """A finished set kept in saved/, with what decided its answers.

    Attributes:
        model_config: an unknown field is an error, never dropped quietly.
    """

    model_config = ConfigDict(extra="forbid")
    fingerprint: dict[str, str]
    label: str
    date: str
    machine: Machine
    checks: list[int]
    right: list[int] | None
    seconds: float | None
    verdicts: list[dict[str, Any]]
    text: str


class Session(BaseModel):
    """One call of the tester: where, what, and what came of it.

    Attributes:
        work: a temporary folder for every run of the tested program.
        code: the hash of the tested code, part of every fingerprint.
        replayed, ran: how many sets came from saved/ or ran now.
    """

    project: Path
    work: Path
    machine: Machine
    code: str
    patience: float
    force: bool
    runs: dict[str, ModelRun] = {}
    replayed: int = 0
    ran: int = 0


class Finished(BaseModel):
    """One run of the tested program: exit code (None if stopped), text."""

    code: int | None
    text: str
    seconds: float


class ErrorCase(BaseModel):
    """One broken input of the errors set and how to run it.

    Attributes:
        all_invalid: every entry is invalid, so the run must fail.
    """

    label: str
    functions: Path
    prompts: Path
    extra: tuple[str, ...] = ()
    output: Path | None = None
    all_invalid: bool = False


class SetRules(BaseModel):
    """How one set with expected answers runs and is scored.

    Attributes:
        title, note: its banner; note gets the counts of prompts and functions.
        label: the name of its run on the live counter.
        strict_types: a number must be a float, an integer an int (moulinette).
        scale: also print the moulinette's own PERFECT / PASSED line.
        by_category: each prompt with its category, then a table per category.
    """

    name: str
    title: str
    note: str
    label: str
    strict_types: bool = False
    scale: bool = False
    by_category: bool = False


# ── the main steps ───────────────────────────────────────────────────

def main() -> int:
    """Read the options, run the checks, print the summary, save.

    Deletes its temporary folder at the end.

    Returns:
        the exit code, 0 when every check passed, 1 otherwise.
    """
    options = read_options()
    machine = measure_machine()
    if options.machine:
        print(machine.name)
        return 0
    project = options.project.resolve()
    if not (project / "src").is_dir():
        print(f"error: no src/ folder in {project}", file=sys.stderr)
        return 1
    session = start_session(project, machine, options)
    print_header(session)
    stopped = run_models(session, options)
    #  a second Ctrl-C must not cut the summary or the save short
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    every = summary(session)
    if stopped:
        say("  stopped with Ctrl-C: only what finished is above", "1;33")
    finish(session, write_saved(session), stopped)
    shutil.rmtree(session.work, ignore_errors=True)
    return 0 if every and not stopped else 1


def read_options() -> argparse.Namespace:
    """Read the command line; stop on an unknown check.

    Returns:
        the options from the command line.
    Raises:
        SystemExit: a check name is unknown.
    """
    parser = argparse.ArgumentParser(description="call me maybe tester")
    parser.add_argument("--project", type=Path, default=Path.cwd(),
                        help="project root (default: current folder)")
    #  no choices: before 3.12, argparse tests an empty list against them
    parser.add_argument("checks", nargs="*",
                        help="errors, subject, moulinette, peers, hard, "
                             "or all (default: errors subject)")
    parser.add_argument("--mode", choices=MODES, default="constrained",
                        help="constrained (default), unconstrained (the "
                             "unconstrained.py baseline), or both")
    parser.add_argument("--model", nargs="+", default=[""],
                        help="the models to run, one after the other "
                             "(default: the program's own, no --model)")
    parser.add_argument("--patience", type=float, default=1.0,
                        help="multiply every time limit of the tester, "
                             "for a slower computer (default 1)")
    parser.add_argument("--force", action="store_true",
                        help="run every set, even with a saved result")
    parser.add_argument("--machine", action="store_true",
                        help="print this machine's folder name in saved/")
    options = parser.parse_args()
    known = CHECKS + ["all"]
    unknown = [name for name in options.checks if name not in known]
    if unknown:
        parser.error(f"unknown check {unknown[0]!r}, choose from "
                     f"{', '.join(known)}")
    return options


def start_session(project: Path, machine: Machine,
                  options: argparse.Namespace) -> Session:
    """The session: a new temporary folder, the code's hash, the options."""
    return Session(project=project,
                   work=Path(tempfile.mkdtemp(prefix="cmm_tests_")),
                   machine=machine, code=code_digest(project),
                   patience=max(options.patience, 1.0), force=options.force)


def print_header(session: Session) -> None:
    """The title, the tested project and this machine."""
    say("\n  call me maybe · tester", "1;35")
    say(f"     project: {session.project}", "2")
    say(f"     machine: {describe(session.machine)}", "2")


def run_models(session: Session, options: argparse.Namespace) -> bool:
    """Run the checks per model and mode; True if stopped with Ctrl-C.

    Args:
        session: this call of the tester.
        options: the options from the command line.
    Returns:
        True if the user stopped it with Ctrl-C.
    """
    modes = MODES[options.mode]
    for model in options.model:
        for mode in modes:
            label = (model or "default") + (
                " unconstrained" if mode == "unconstrained" else "")
            run = ModelRun(model=model, mode=mode, label=label)
            if len(options.model) > 1 or len(modes) > 1:
                say(f"\n  ═══ {label} ═══", "1;35")
            try:
                run_checks(session, run, options.checks)
            except KeyboardInterrupt:
                keep_partial(session, run)
                return True
            session.runs[label] = run
    return False


def run_checks(session: Session, run: ModelRun, chosen: list[str]) -> None:
    """Run each chosen set, in the order of CHECKS."""
    chosen = chosen or DEFAULT_CHECKS
    wanted = CHECKS if "all" in chosen else chosen
    for name in CHECKS:
        #  unconstrained changes decoding only: the input checks are the same
        if name in wanted and not (name == "errors"
                                   and run.mode != "constrained"):
            run_set(session, run, name)


def run_set(session: Session, run: ModelRun, name: str) -> None:
    """One set: its saved result if nothing changed, else a real run.

    Args:
        session: this call of the tester.
        run: the model and mode being tested.
        name: the name of the set.
    """
    key = fingerprint(session, run, name)
    path = set_path(session, run, name)
    saved = read_saved(path, key)
    if saved and not session.force:
        replay(session, run, name, saved)
        return
    start = len(LOG)
    result = SetResult()
    run.sets[name] = result
    if name == "errors":
        run_errors(session, run, result)
    elif name == "subject":
        run_subject(session, run, result)
    else:
        run_scored_set(session, run, result, SCORED_SETS[name])
    session.ran += 1
    if not result.stopped:
        save_set(session, run, path, key, name, "".join(LOG[start:]))


def keep_partial(session: Session, run: ModelRun) -> None:
    """Ctrl-C: keep what the stopped run counted, as "<label> (stopped)"."""
    run.sets = {name: one for name, one in run.sets.items()
                if one.checks[1] or one.verdicts}
    if run.sets:
        session.runs[run.label + " (stopped)"] = run


def finish(session: Session, kept: Path, stopped: bool) -> None:
    """Say where the results are; a dated folder if anything ran.

    Args:
        session: this call of the tester.
        kept: the folder of the saved results.
        stopped: True if the user pressed Ctrl-C.
    """
    kept = kept.relative_to(session.project)
    if session.ran == 0 and session.replayed and not stopped:
        say("  same inputs, same code, same models, same machine: "
            "same outputs", "1;36")
        say(f"  the results are already in {kept}", "1;36")
        say("  make test FORCE=true runs them again", "2")
        return
    if session.replayed:
        say(f"  {session.replayed} sets from {kept}, "
            f"{session.ran} run now", "2")
    save_results(session)


# ── printing ─────────────────────────────────────────────────────────

def say(text: str, colour: str = "", end: str = "\n") -> None:
    """Print text (coloured if asked) and keep a plain copy for output.txt."""
    print(paint(text, colour) if colour else text, end=end)
    LOG.append(re.sub(r"\033\[[0-9;]*m", "", text) + end)


def paint(text: str, code: str) -> str:
    """Colour text with an ANSI code, only on a real terminal."""
    if not sys.stdout.isatty():
        return text
    return f"\033[{code}m{text}\033[0m"


def tick(ok: bool) -> str:
    """A green ✔ or a red ✘."""
    return paint("✔", "32") if ok else paint("✘", "31")


def arrow() -> str:
    """The ▸ that starts a line about a run."""
    return paint("▸", "36")


def banner(title: str, note: str) -> None:
    """The header of one group of checks."""
    line = f"━━━ {title} "
    say("")
    say(line + "━" * (60 - len(line)), "1;36")
    say(f"    {note}", "2")


def check(result: SetResult, ok: bool, label: str, detail: str = "") -> None:
    """Print one result line and count it."""
    result.checks = [result.checks[0] + ok, result.checks[1] + 1]
    say(f"  {tick(ok)} {label}")
    if not ok and detail:
        say(f"      └─ {detail}", "33")


def clock(seconds: float) -> str:
    """Write seconds as 4m 07s."""
    minutes, rest = divmod(seconds, 60)
    return f"{int(minutes)}m {int(rest):02d}s"


def ticker(label: str, status: str) -> None:
    """Rewrite the line in place: the run's name and its seconds so far."""
    if not sys.stdout.isatty():
        return
    #  \r goes back to the start of the line, \033[K clears the rest
    line = f"  {arrow()} {label} {status}" if status else ""
    print(f"\r\033[K{line}", end="", flush=True)


# ── running the tested program ───────────────────────────────────────

def workdir(session: Session, run: ModelRun) -> Path:
    """The run's own folder: runs never overwrite each other."""
    folder = session.work / f"{run.model or 'default'}_{run.mode}"
    folder.mkdir(exist_ok=True)
    return folder


def run_program(session: Session, run: ModelRun, files: tuple[Path, Path],
                output: Path, timeout: float, label: str,
                extra: tuple[str, ...] = ()) -> Finished:
    """Run the tested program on (functions, prompts) into output.

    Args:
        session: this call of the tester.
        run: the model and mode being tested.
        files: the functions file and the prompts file.
        output: the file the program writes.
        timeout: the most seconds the program may take.
        label: the name of the run on the live counter.
        extra: more words for the command line. Defaults to no extra words.
    Returns:
        the exit code, the program's text and its time.
    Raises:
        KeyboardInterrupt: the user pressed Ctrl-C.
    """
    log = session.work / "log.txt"
    kept = keep_trace(session.project)
    start = time.perf_counter()
    with log.open("w", encoding="utf-8") as sink:
        #  its own process group: uv starts python as a child, and both
        #  must stop together, or a model goes on running unseen
        process = subprocess.Popen(
            command(run, files, output, extra), cwd=session.project,
            stdout=sink, stderr=sink, env=program_env(),
            start_new_session=True)
        try:
            code = wait(process, label, start, timeout * session.patience)
        except KeyboardInterrupt:
            stop(process, label)
            raise
        finally:
            restore_trace(session.project, kept)
    return Finished(code=code, text=log.read_text("utf-8", errors="replace"),
                    seconds=time.perf_counter() - start)


def keep_trace(project: Path) -> tuple[bytes, float] | None:
    """The project's trace and its time, to put back (None: no trace)."""
    path = project / TRACE
    try:
        return path.read_bytes(), path.stat().st_mtime
    except OSError:
        return None


def restore_trace(project: Path, kept: tuple[bytes, float] | None) -> None:
    """Put the trace back as it was: a test run is not a demo run."""
    path = project / TRACE
    try:
        if kept is None:
            path.unlink(missing_ok=True)
            return
        path.write_bytes(kept[0])
        #  the old time too: make show replays the newest run
        os.utime(path, (kept[1], kept[1]))
    except OSError:
        pass


def command(run: ModelRun, files: tuple[Path, Path], output: Path,
            extra: tuple[str, ...]) -> list[str]:
    """The subject's command; the baseline program when unconstrained.

    Args:
        run: the model and mode being tested.
        files: the functions file and the prompts file.
        output: the file the program writes.
        extra: more words for the command line.
    Returns:
        the command, word by word.
    """
    module = "src"
    if run.mode == "unconstrained":
        module = "bonus.test.src.unconstrained"
    words = ["uv", "run", "python", "-m", module,
             "--functions_definition", str(files[0]),
             "--input", str(files[1]), "--output", str(output)]
    #  no model named: no --model, for programs without that option
    if run.model:
        words += ["--model", run.model]
    return words + list(extra)


def program_env() -> dict[str, str]:
    """This environment without the tester's own uv one, for the program."""
    return {key: value for key, value in os.environ.items()
            if key != "VIRTUAL_ENV"}


def wait(process: subprocess.Popen[bytes], label: str, start: float,
         timeout: float) -> int | None:
    """Wait for the program with a live counter; None if it took too long.

    Args:
        process: the running program.
        label: the name of the run on the live counter.
        start: when the program started, in seconds.
        timeout: the most seconds the program may take.
    Returns:
        the exit code, or None if it was too slow.
    """
    while process.poll() is None:
        elapsed = time.perf_counter() - start
        if elapsed > timeout:
            kill(process)
            ticker(label, "")
            return None
        ticker(label, paint(f"⏳ {elapsed:.0f}s", "33"))
        time.sleep(0.2)
    ticker(label, "")
    return process.returncode


def stop(process: subprocess.Popen[bytes], label: str) -> None:
    """Ctrl-C: end the program now, say which run was stopped."""
    kill(process)
    ticker(label, "")
    say(f"  {arrow()} {label} {paint('stopped', '33')}")


def kill(process: subprocess.Popen[bytes]) -> None:
    """Kill the program's whole process group: uv and the python under it."""
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait()


def said(text: str) -> list[str]:
    """The program's last 3 message lines, without loading noise."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    lines = [line for line in lines if not any(n in line for n in NOISE)]
    #  the tester's own long paths become short: bonus/test/cases/...
    lines = [line.replace(str(HERE.parent), "bonus/test") for line in lines]
    return [line[:90] for line in lines[-3:]]


# ── is the output valid ──────────────────────────────────────────────

def load(path: Path) -> list[dict[str, Any]]:
    """Read one of the tester's own JSON case files."""
    data: list[dict[str, Any]] = json.loads(path.read_text("utf-8"))
    return data


def problems(output: Path, prompts: Path, functions: Path) -> list[str]:
    """Everything wrong with an output file; [] if valid.

    Args:
        output: the file the program wrote.
        prompts: the prompts file.
        functions: the functions file.
    Returns:
        one line per problem, or an empty list.
    """
    if not output.is_file():
        return ["no output file was written"]
    try:
        calls = json.loads(output.read_text("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        return [f"output is not valid JSON: {error}"]
    if not isinstance(calls, list):
        return ["output top level is not a list"]
    asked = [entry["prompt"] for entry in load(prompts)]
    if len(calls) != len(asked):
        return [f"{len(calls)} calls for {len(asked)} prompts"]
    defined = defined_functions(functions)
    found = []
    for number, (call, prompt) in enumerate(zip(calls, asked), 1):
        found += call_problems(f"call {number}", call, prompt, defined)
    return found


def defined_functions(functions: Path) -> dict[str, Any]:
    """Each function name and its parameters, from a functions file."""
    return {str(one["name"]): one.get("parameters") for one in load(functions)
            if isinstance(one, dict) and "name" in one}


def call_problems(where: str, call: Any, prompt: Any,
                  defined: dict[str, Any]) -> list[str]:
    """What is wrong with one call; [] if valid.

    Args:
        where: which call, for the messages.
        call: the call from the output file.
        prompt: the prompt it should answer.
        defined: each function name with its parameters.
    Returns:
        one line per problem, or an empty list.
    """
    if not isinstance(call, dict):
        return [f"{where}: not an object"]
    if set(call) != {"prompt", "name", "parameters"}:
        return [f"{where}: keys are {sorted(call)}"]
    if call["prompt"] != prompt:
        return [f"{where}: prompt changed or out of order"]
    params = defined.get(str(call["name"]))
    given = call["parameters"]
    if not isinstance(params, dict):
        return [f"{where}: unknown function {call['name']}"]
    if not isinstance(given, dict) or set(given) != set(params):
        return [f"{where}: parameters {given}"]
    return [f"{where}: {key}={value!r} is not {params[key]['type']}"
            for key, value in given.items()
            if not right_type(value, params[key]["type"])]


def right_type(value: Any, kind: Any) -> bool:
    """True if a JSON value has the type the definition asks.

    Args:
        value: the value from the call.
        kind: the type the definition asks for.
    Returns:
        True if the value has that type.
    """
    #  True/False are ints in Python: only "boolean" may hold one
    if isinstance(value, bool):
        return bool(kind == "boolean")
    if kind == "number":
        return isinstance(value, (int, float))
    if kind == "integer":
        return isinstance(value, int)
    if kind == "string":
        return isinstance(value, str)
    return True


# ── comparing answers ────────────────────────────────────────────────

def same_call(expected: dict[str, Any], got: dict[str, Any]) -> bool:
    """True if the call answers the prompt like the expected one.

    Args:
        expected: the call the test expects.
        got: the call the program wrote.
    Returns:
        True if both calls mean the same answer.
    """
    want, have = expected["parameters"], got.get("parameters")
    if expected["name"] != got.get("name") or not (
            isinstance(want, dict) and isinstance(have, dict)):
        return False
    #  many regexes are right: compare what they produce, not the text
    if "regex" in want:
        return regex_result(want) == regex_result(have)
    return set(want) == set(have) and all(
        same_value(want[key], have[key]) for key in want)


def same_value(expected: Any, got: Any) -> bool:
    """Compare two values; 2 and 2.0 are the same number, True is not 1."""
    if isinstance(expected, bool) or isinstance(got, bool):
        return expected is got
    if isinstance(expected, (int, float)) and isinstance(got, (int, float)):
        return float(expected) == float(got)
    return bool(expected == got)


def regex_result(parameters: dict[str, Any]) -> str | None:
    """What a regex call produces; None if it cannot run."""
    try:
        return re.sub(str(parameters["regex"]), str(parameters["replacement"]),
                      str(parameters["source_string"]))
    except (KeyError, re.error):
        return None


def answers_by_prompt(output: Path) -> dict[str, dict[str, Any]]:
    """Each answer under its prompt: a skipped prompt shifts no other."""
    try:
        calls = json.loads(output.read_text("utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(calls, list):
        return {}
    return {str(call.get("prompt")): call for call in calls
            if isinstance(call, dict)}


def verdict_row(want: dict[str, Any], got: dict[str, Any],
                ok: bool) -> dict[str, Any]:
    """One prompt for results.json: what it wanted, what came, right.

    Args:
        want: the expected call.
        got: the call the program wrote, or empty.
        ok: True if the answer is right.
    Returns:
        the row for results.json.
    """
    return {"prompt": want["prompt"], "ok": ok,
            "category": want.get("category", ""),
            "scored": want.get("scored", True),
            "tests": want.get("tests", ""),
            "expected": {"name": want.get("name"),
                         "parameters": want.get("parameters")},
            "got": {"name": got.get("name"),
                    "parameters": got.get("parameters")} if got else None}


def score_answers(result: SetResult, rules: SetRules, output: Path,
                  elapsed: float, reasons: dict[str, str]) -> None:
    """Each prompt right or not, then the accuracy and time checks.

    Args:
        result: the set's results, updated here.
        rules: how the set is scored.
        output: the file the program wrote.
        elapsed: how long the run took, in seconds.
        reasons: why the program gave up on each failed prompt.
    """
    folder = CASES / rules.name
    found = answers_by_prompt(output)
    defined = defined_functions(folder / "functions.json")
    for want in load(folder / "expected.json"):
        got = found.get(str(want["prompt"]), {})
        ok = is_right(rules, want, got, defined)
        result.verdicts.append(verdict_row(want, got, ok))
        reason = reasons.get(str(want["prompt"]))
        missed = f"no call (the program: {reason})" if reason else "no call"
        if rules.by_category:
            print_category_line(want, got, ok, missed)
        else:
            print_prompt_line(want, got, ok, missed)
    if rules.by_category:
        print_categories(result.verdicts)
    scored = [row for row in result.verdicts if row["scored"]]
    right = sum(row["ok"] for row in scored)
    if rules.scale:
        print_scale(right / len(scored))
    check_score(result, right, len(scored), elapsed)


def check_score(result: SetResult, right: int, total: int,
                elapsed: float) -> None:
    """Keep the right answers and seconds; check the target and the time."""
    result.right = [right, total]
    result.seconds = round(elapsed, 1)
    check(result, right / total >= TARGET,
          f"accuracy {right}/{total} = {right / total:.0%} "
          f"(target {TARGET:.0%})")
    check(result, elapsed < TIME_LIMIT,
          f"time {clock(elapsed)} (limit {clock(TIME_LIMIT)})")


def is_right(rules: SetRules, want: dict[str, Any], got: dict[str, Any],
             defined: dict[str, Any]) -> bool:
    """True if the answer matches the expected call or one in its "also"."""
    also = want.get("also")
    accepted = [want] + (also if isinstance(also, list) else [])
    if not got or not any(isinstance(call, dict) and same_call(call, got)
                          for call in accepted):
        return False
    return not rules.strict_types or strict_types(got, defined)


def strict_types(call: dict[str, Any], defined: dict[str, Any]) -> bool:
    """The moulinette's asserts: a number is a float, an integer an int.

    Args:
        call: the call the program wrote.
        defined: each function name with its parameters.
    Returns:
        True if every number and integer has the exact type.
    """
    params = defined.get(str(call.get("name")))
    if not isinstance(params, dict):
        return False
    for key, value in call["parameters"].items():
        kind = params.get(key, {}).get("type")
        if kind == "number" and not isinstance(value, float):
            return False
        if kind == "integer" and (isinstance(value, bool)
                                  or not isinstance(value, int)):
            return False
    return True


def read_reasons(project: Path, elapsed: float) -> dict[str, str]:
    """The program's reason for each prompt it gave up on, from this run.

    Args:
        project: the root folder of the tested project.
        elapsed: how long the run took, in seconds.
    Returns:
        each failed prompt with the reason, empty if the report is old.
    """
    report = project / "data" / "reports" / "errors.json"
    #  an older report belongs to another run: only one written by this run
    try:
        if report.stat().st_mtime < time.time() - elapsed - 1:
            return {}
        failed = json.loads(report.read_text("utf-8")).get("failed_calls", [])
    except (OSError, ValueError, AttributeError):
        return {}
    return {str(entry.get("prompt")): str(entry.get("error"))
            for entry in failed if isinstance(entry, dict)}


def print_prompt_line(want: dict[str, Any], got: dict[str, Any], ok: bool,
                      missed: str) -> None:
    """One prompt; a miss shows the parameters that came, or no call."""
    say(f"  {tick(ok)} {str(want['prompt'])[:56]}")
    if not ok:
        shown = json.dumps(got.get("parameters")) if got else missed
        say(f"      └─ got {shown}", "33")


def print_category_line(want: dict[str, Any], got: dict[str, Any], ok: bool,
                        missed: str) -> None:
    """One prompt with its category; a miss says what it tests and got.

    Prints the line on the terminal.

    Args:
        want: the expected call.
        got: the call the program wrote, or empty.
        ok: True if the answer is right.
        missed: what to show when no call came.
    """
    say(f"  {tick(ok)} {str(want['category']):<15} "
        f"{str(want['prompt'])[:48]}")
    if not ok and want.get("tests"):
        say(f"      ({want['tests']})", "2")
    #  not scored: show which answer the model chose, right or not
    if not ok or not want.get("scored", True):
        shown = (f"{got.get('name')} "
                 f"{json.dumps(got.get('parameters'), ensure_ascii=False)}"
                 if got else missed)
        say(f"      └─ got {shown[:120]}", "33" if not ok else "2")


def print_categories(verdicts: list[dict[str, Any]]) -> None:
    """Right answers per category; the unscored ones say so."""
    tally: dict[str, list[int]] = {}
    for row in verdicts:
        pair = tally.setdefault(str(row["category"]), [0, 0])
        pair[0] += row["ok"]
        pair[1] += 1
    unscored = {row["category"] for row in verdicts if not row["scored"]}
    say(f"  {arrow()} by category")
    for category, (right, total) in tally.items():
        note = paint("  (not scored)", "2") if category in unscored else ""
        say(f"      {category:<15} {right:>2}/{total:<2}{note}")


def print_scale(share: float) -> None:
    """The moulinette's own scale: 100% PERFECT, 70% PASSED."""
    verdict = "FAILED"
    if share == 1:
        verdict = "PERFECT"
    elif share >= 0.70:
        verdict = "PASSED"
    say(f"  {arrow()} moulinette's own scale (100% PERFECT, 70% PASSED): "
        f"{verdict}")
    #  70-89%: the moulinette passes, the subject's target does not
    if verdict == "PASSED" and share < TARGET:
        say("      under the subject's 90% target: see accuracy", "33")


# ── the sets ─────────────────────────────────────────────────────────

def run_errors(session: Session, run: ModelRun, result: SetResult) -> None:
    """errors: broken inputs must give a message, never a traceback.

    Args:
        session: this call of the tester.
        run: the model and mode being tested.
        result: the set's results, updated here.
    """
    banner("Errors", "broken inputs: a message, no traceback")
    folder = workdir(session, run)
    for number, case in enumerate(error_cases(folder), 1):
        output = case.output or folder / f"error_{number}.json"
        finished = run_program(session, run, (case.functions, case.prompts),
                               output, ERROR_TIMEOUT, case.label, case.extra)
        verdict = error_verdict(session, case, output, finished)
        print_error_case(result, case.label, verdict, finished)


def error_cases(folder: Path) -> list[ErrorCase]:
    """Make the files some cases need, then list the 17 broken inputs."""
    good_f, good_p = SUBJECT / "functions.json", SUBJECT / "prompts.json"
    missing = ERRORS / "does_not_exist.json"
    #  made here: git does not keep file permissions
    locked = folder / "locked.json"
    locked.write_text("[]", "utf-8")
    locked.chmod(0)
    #  a file where the output folder should be: the output cannot exist
    blocker = folder / "blocker"
    blocker.write_text("", "utf-8")
    one_prompt = folder / "one_prompt.json"
    one_prompt.write_text(json.dumps(load(good_p)[:1]), "utf-8")
    table = [
        ("missing functions file", missing, good_p),
        ("missing input file", good_f, missing),
        ("functions file is not JSON", ERRORS / "invalid.json", good_p),
        ("input file is not JSON", good_f, ERRORS / "invalid.json"),
        ("functions is not a list", ERRORS / "not_a_list.json", good_p),
        ("input is not a list", good_f, ERRORS / "not_a_list.json"),
        ("input file is empty (0 bytes)", good_f, ERRORS / "empty_file.json"),
        ("input file is not UTF-8", good_f, ERRORS / "not_utf8.json"),
        ("input is a folder", good_f, ERRORS),
        ("input file not readable", good_f, locked),
        ("no functions at all", ERRORS / "empty.json", good_p),
        ("no prompts at all", good_f, ERRORS / "empty.json"),
    ]
    cases = [ErrorCase(label=label, functions=functions, prompts=prompts)
             for label, functions, prompts in table]
    return cases + [
        ErrorCase(label="only bad functions", all_invalid=True,
                  functions=ERRORS / "bad_functions.json", prompts=good_p),
        ErrorCase(label="unsafe chars in names", all_invalid=True,
                  functions=ERRORS / "unsafe_names.json", prompts=good_p),
        ErrorCase(label="only bad prompts", all_invalid=True,
                  functions=good_f, prompts=ERRORS / "bad_prompts.json"),
        ErrorCase(label="unknown option --bogus", functions=good_f,
                  prompts=good_p, extra=("--bogus",)),
        ErrorCase(label="output cannot be written (runs the model on 1 "
                  "prompt)", functions=good_f, prompts=one_prompt,
                  output=blocker / "out.json"),
    ]


def error_verdict(session: Session, case: ErrorCase, output: Path,
                  finished: Finished) -> str:
    """What went wrong with one broken input; "" if it was handled.

    Args:
        session: this call of the tester.
        case: the broken input.
        output: the file the program may have written.
        finished: how the program ended.
    Returns:
        what went wrong, or an empty text if it was handled.
    """
    if finished.code is None:
        return ("stopped at the tester's time limit, "
                f"{clock(ERROR_TIMEOUT * session.patience)}")
    if "Traceback" in finished.text:
        return "crashed with a traceback"
    if not finished.text.strip():
        return "no message for the user"
    if case.all_invalid and finished.code == 0:
        return "ran anyway: an invalid entry was accepted"
    if output.is_file() and output_broken(case, output):
        return "wrote a broken output file"
    return ""


def output_broken(case: ErrorCase, output: Path) -> bool:
    """True if the output does not fit the inputs, or they can't be read."""
    #  a broken input cannot judge an output: writing one is the fault
    try:
        return bool(problems(output, case.prompts, case.functions))
    except (OSError, ValueError, KeyError, TypeError):
        return True


def print_error_case(result: SetResult, label: str, verdict: str,
                     finished: Finished) -> None:
    """Count one case; print it, its verdict and what the program said.

    Args:
        result: the set's results, updated here.
        label: the name of the case.
        verdict: what went wrong, or empty if it was handled.
        finished: how the program ended.
    """
    lines = said(finished.text)
    result.checks = [result.checks[0] + (not verdict), result.checks[1] + 1]
    result.verdicts.append({"prompt": label, "ok": not verdict,
                            "tests": verdict, "said": lines,
                            "seconds": round(finished.seconds, 1)})
    mark = paint(f"✘ {verdict}", "31") if verdict else paint("✔", "32")
    seconds = paint(f"({finished.seconds:.1f}s)", "2")
    say(f"  {arrow()} {label} {seconds} {mark}")
    for line in lines:
        say(f"      │ {line}", "2")


def run_subject(session: Session, run: ModelRun, result: SetResult) -> None:
    """subject: one run of its prompts, its output, then its accuracy.

    Args:
        session: this call of the tester.
        run: the model and mode being tested.
        result: the set's results, updated here.
    """
    rules = SCORED_SETS["subject"]
    banner("Output", "the subject's prompts, once: shape + types")
    finished, output = run_on_set(session, run, rules, "main.json")
    reasons = read_reasons(session.project, finished.seconds)
    say(f"  {arrow()} ran in {clock(finished.seconds)}")
    result.stopped = finished.code is None
    limit = clock(SET_TIMEOUT["subject"] * session.patience)
    check(result, not result.stopped, "finished",
          f"stopped at the tester's time limit, {limit}")
    check(result, "Traceback" not in finished.text, "no traceback")
    check_output(result, rules, output)
    banner(rules.title, rules.note)
    score_answers(result, rules, output, finished.seconds, reasons)


def run_scored_set(session: Session, run: ModelRun, result: SetResult,
                   rules: SetRules) -> None:
    """moulinette, peers, hard: one run, its output checked, then scored.

    Args:
        session: this call of the tester.
        run: the model and mode being tested.
        result: the set's results, updated here.
        rules: how the set runs and is scored.
    """
    folder = CASES / rules.name
    banner(rules.title, rules.note.format(
        prompts=len(load(folder / "prompts.json")),
        functions=len(load(folder / "functions.json"))))
    finished, output = run_on_set(session, run, rules, f"{rules.name}.json")
    reasons = read_reasons(session.project, finished.seconds)
    if finished.code is None:
        not_scored(result, folder, finished.seconds)
        return
    check(result, "Traceback" not in finished.text, "finished, no traceback",
          "crashed with a traceback")
    check_output(result, rules, output)
    score_answers(result, rules, output, finished.seconds, reasons)


def run_on_set(session: Session, run: ModelRun, rules: SetRules,
               answers: str) -> tuple[Finished, Path]:
    """Run the program on a set; return the run and its answers file."""
    folder = CASES / rules.name
    output = workdir(session, run) / answers
    finished = run_program(
        session, run, (folder / "functions.json", folder / "prompts.json"),
        output, SET_TIMEOUT[rules.name], rules.label)
    return finished, output


def check_output(result: SetResult, rules: SetRules, output: Path) -> None:
    """Check the answers file: valid JSON, right keys, right types."""
    folder = CASES / rules.name
    found = problems(output, folder / "prompts.json",
                     folder / "functions.json")
    check(result, not found, "valid JSON, right keys, right types",
          "; ".join(found[:3]))


def not_scored(result: SetResult, folder: Path, elapsed: float) -> None:
    """A set stopped at the time limit: 0 right, never saved."""
    check(result, False, "finished in time", "the tester stopped it at its "
          "time limit: no output, so no prompt can be scored")
    result.stopped = True
    total = sum(1 for want in load(folder / "expected.json")
                if want.get("scored", True))
    result.right = [0, total]
    result.seconds = round(elapsed, 1)


#  how each set with expected answers runs and is scored
SCORED_SETS = {
    "subject": SetRules(name="subject", title="Accuracy and time",
                        note="compared with the expected calls",
                        label="running the subject's prompts (up to 5 min)"),
    "moulinette": SetRules(
        name="moulinette", title="Moulinette",
        note="the private set: {functions} new functions, {prompts} prompts",
        label="running the moulinette's prompts (up to 5 min)",
        strict_types=True, scale=True),
    "peers": SetRules(
        name="peers", title="Peers", label="running the peers prompts",
        note="{prompts} prompts on {functions} peer-inspired functions, "
             "by category", by_category=True),
    "hard": SetRules(
        name="hard", title="Hard", label="running the hard prompts",
        note="{prompts} tricky prompts on {functions} functions, by category",
        by_category=True),
}


# ── summary ──────────────────────────────────────────────────────────

def summary(session: Session) -> bool:
    """Print the bars or the grid; True if every check passed."""
    say("")
    say("━━━ Summary " + "━" * 48, "1;36")
    if not session.runs:
        say("  nothing finished", "1;31")
        return False
    runs = list(session.runs.values())
    if len(runs) == 1:
        print_bars(runs[0])
    else:
        print_grid(runs)
    every = all(one.checks[0] == one.checks[1]
                for run in runs for one in run.sets.values())
    say("")
    if every:
        say("  all good, call me maybe!", "1;32")
    else:
        say("  some checks failed, see above", "1;31")
    return every


def print_bars(run: ModelRun) -> None:
    """One run: one bar of checks passed per set."""
    for name, one in run.sets.items():
        passed, total = one.checks
        filled = round(10 * passed / total)
        bar = paint("█" * filled, "32") + paint("░" * (10 - filled), "2")
        say(f"  {name:<11}{bar}  {passed}/{total}")


def print_grid(runs: list[ModelRun]) -> None:
    """Several runs: one row per run, right answers per set."""
    names = list(dict.fromkeys(name for run in runs for name in run.sets))
    say("  right answers per set (errors: checks passed)", "2")
    say("  " + " " * 22 + "".join(f"{name:<12}" for name in names))
    for run in runs:
        cells = [grid_cell(run.sets.get(name), name) for name in names]
        say(f"  {run.label:<22}" + "".join(cells))


def grid_cell(one: SetResult | None, name: str) -> str:
    """right/total, green when the set reached its goal, else red."""
    if one is None:
        return " " * 12
    right, total = one.right or one.checks
    #  errors must all pass; every other set needs the 90% target
    goal = right == total if name == "errors" else right / total >= TARGET
    #  pad before colouring: escape codes would break the width
    return paint(f"{right}/{total}".ljust(12), "32" if goal else "31")


# ── machine, fingerprint, saved sets ─────────────────────────────────

def measure_machine() -> Machine:
    """This computer: CPU, threads, memory, and a short folder name."""
    cpu = (linux_info("cpuinfo", "model name") or platform.processor()
           or platform.machine() or "unknown")
    threads = str(os.cpu_count() or 1)
    #  "MemTotal:  16314660 kB": kB to GB, rounded
    kilobytes = linux_info("meminfo", "MemTotal").split() or ["0"]
    memory = str(round(int(kilobytes[0]) / 1024 / 1024))
    #  "Intel(R) Core(TM) i7-10510U CPU @ 1.80GHz" -> "i7-10510u"
    short = re.sub(r"@.*|\(r\)|\(tm\)|\b(cpu|intel|amd|core|processor)\b",
                   " ", cpu.lower())
    short = "-".join(re.findall(r"[a-z0-9]+", short)) or "unknown"
    return Machine(name=f"{short}-{threads}t-{memory}gb", cpu=cpu,
                   threads=threads, memory=memory)


def linux_info(file: str, key: str) -> str:
    """The value after "key:" in a Linux /proc file; "" if none."""
    info = Path("/proc") / file
    if info.is_file():
        for line in info.read_text(errors="replace").splitlines():
            if line.startswith(key):
                return line.split(":", 1)[1].strip()
    return ""


def describe(machine: Machine) -> str:
    """A machine in words: its CPU, threads and memory."""
    return f"{machine.cpu}, {machine.threads} threads, {machine.memory} GB"


def code_digest(project: Path) -> str:
    """The tested code: src/, the lock files, the unconstrained baseline."""
    return digest([project / "src", project / "uv.lock",
                   project / "pyproject.toml",
                   project / "bonus" / "test" / "src" / "unconstrained.py"])


def digest(paths: list[Path]) -> str:
    """A short hash of these files; a folder counts with all its files."""
    sha = hashlib.sha256()
    for path in paths:
        for file in files_in(path):
            sha.update(str(file.relative_to(path.parent)).encode())
            sha.update(file.read_bytes())
    return sha.hexdigest()[:16]


def files_in(path: Path) -> list[Path]:
    """A file, or a folder's files in name order, without caches."""
    if path.is_file():
        return [path]
    if not path.is_dir():
        return []
    return sorted(file for file in path.rglob("*")
                  if file.is_file() and "__pycache__" not in file.parts)


def fingerprint(session: Session, run: ModelRun, name: str) -> dict[str, str]:
    """What decides a set's answers: files, code, model, mode, machine."""
    return {"set": digest(SET_FILES[name]), "code": session.code,
            "model": run.model or "default", "mode": run.mode,
            "machine": session.machine.name}


def set_path(session: Session, run: ModelRun, name: str) -> Path:
    """saved/<machine>/<run>/<set>.json; a run is "qwen-unconstrained"."""
    folder = re.sub(r"[^A-Za-z0-9.]+", "-", run.label)
    return (session.project / SAVED / session.machine.name / folder
            / f"{name}.json")


def read_saved(path: Path, key: dict[str, str]) -> SavedSet | None:
    """The saved set, only if it ran with this exact fingerprint."""
    try:
        saved = SavedSet.model_validate_json(path.read_text("utf-8"))
    except (OSError, ValueError):
        return None
    return saved if saved.fingerprint == key else None


def replay(session: Session, run: ModelRun, name: str,
           saved: SavedSet) -> None:
    """Print the saved set again and count it, as if it ran now."""
    say(f"\n  ↺ {name}: saved result of {saved.date} (same files, "
        "code, model, mode and machine)", "1;34")
    say(saved.text, end="")
    run.sets[name] = scores_of(saved)
    session.replayed += 1


def scores_of(saved: SavedSet) -> SetResult:
    """A saved set's scores (its other fields are left out)."""
    return SetResult.model_validate(saved.model_dump())


def save_set(session: Session, run: ModelRun, path: Path,
             key: dict[str, str], name: str, text: str) -> None:
    """Keep a finished set for the next runs on this machine."""
    saved = SavedSet(fingerprint=key, label=run.label,
                     date=time.strftime("%Y-%m-%d %H:%M"),
                     machine=session.machine, text=text,
                     **run.sets[name].model_dump(exclude={"stopped"}))
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json(path, saved.model_dump())


def write_json(path: Path, data: Any) -> None:
    """Write data as indented JSON, accents kept."""
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False), "utf-8")


def write_saved(session: Session) -> Path:
    """This machine's saved sets as one results.json, for make show-tests."""
    folder = session.project / SAVED / session.machine.name
    runs: dict[str, ModelRun] = {}
    dates = []
    for path in sorted(folder.glob("*/*.json")):
        saved = SavedSet.model_validate_json(path.read_text("utf-8"))
        key = saved.fingerprint
        run = runs.setdefault(saved.label, ModelRun(
            model=key["model"], mode=key["mode"], label=saved.label))
        run.sets[path.stem] = scores_of(saved)
        dates.append(saved.date)
    if runs:
        order = run_order(folder, runs, list(session.runs))
        write_json(folder / "results.json", {
            "date": max(dates), "machine": describe(session.machine),
            "runs": {label: runs[label].results() for label in order}})
    return folder


def run_order(folder: Path, runs: dict[str, ModelRun],
              this_test: list[str]) -> list[str]:
    """Constrained first, then the order of before, then this test's."""
    known: list[str] = []
    old = folder / "results.json"
    if old.is_file():
        known = list(json.loads(old.read_text("utf-8"))["runs"])
    known += [label for label in this_test if label not in known]
    models = [label.removesuffix(" unconstrained") for label in known]
    return sorted(runs, key=lambda label: rank(label, runs, models))


def rank(label: str, runs: dict[str, ModelRun],
         models: list[str]) -> tuple[bool, int, str]:
    """Constrained first, then the known model order, then the name."""
    model = label.removesuffix(" unconstrained")
    place = models.index(model) if model in models else len(models)
    return runs[label].mode != "constrained", place, label


def save_results(session: Session) -> None:
    """Keep the run out of /tmp: output, scores and answers, dated."""
    work = session.work
    scores = {"date": time.strftime("%Y-%m-%d %H:%M"),
              "runs": {label: run.results()
                       for label, run in session.runs.items()}}
    (work / "results.json").write_text(json.dumps(scores, indent=1), "utf-8")
    (work / "output.txt").write_text("".join(LOG), "utf-8")
    saved = new_folder(session.project / "bonus" / "test" / "results")
    shutil.copytree(work, saved, ignore=unreadable)
    print(paint(f"  test results saved in {saved}", "1;36"))


def new_folder(parent: Path) -> Path:
    """A dated folder name not used yet: -2, -3... for the same second."""
    stamp = time.strftime("%Y%m%d-%H%M%S")
    folder = parent / stamp
    number = 2
    while folder.exists():
        folder = parent / f"{stamp}-{number}"
        number += 1
    return folder


def unreadable(folder: str, names: list[str]) -> list[str]:
    """Return the files the save skips (errors' locked.json, on purpose)."""
    return [name for name in names
            if not os.access(os.path.join(folder, name), os.R_OK)]


if __name__ == "__main__":
    sys.exit(main())
