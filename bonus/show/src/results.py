"""RESULTS: the numbers of the whole run."""

import json
from collections import Counter
from pathlib import Path
from typing import Any

from rich.align import Align
from rich.console import RenderableType
from rich.highlighter import JSONHighlighter
from rich.table import Table
from rich.text import Text
from textual.renderables.digits import Digits

from src.models import ALL_MODELS
from .content import (BENCHMARKS_1, BENCHMARKS_2, BENCHMARKS_3, BENCHMARKS_4,
                      CAT_LINES_1, COMPARE_1, COMPARE_2, COMPARE_3, COMPARE_4,
                      COMPARE_CARD_1, COMPARE_CARD_2, COMPARE_CARD_3,
                      COMPARE_CARD_4, COMPARE_CELL_1, COMPARE_LEGEND_1,
                      COMPARE_LEGEND_2, COMPARE_LEGEND_3, COMPARE_LEGEND_4,
                      COMPARE_STAGE_1, COMPARE_STAGE_2, COMPARE_STAGE_3,
                      COMPARE_STAGE_4, FINALE_1, FINALE_2, FINALE_3, FINALE_4,
                      FINALE_5, FINALE_6, FINALE_7, FINALE_8, FINALE_9,
                      IMPROVEMENTS_1, IMPROVEMENTS_10, IMPROVEMENTS_11,
                      IMPROVEMENTS_12, IMPROVEMENTS_13, IMPROVEMENTS_14,
                      IMPROVEMENTS_15, IMPROVEMENTS_16, IMPROVEMENTS_17,
                      IMPROVEMENTS_18, IMPROVEMENTS_19, IMPROVEMENTS_2,
                      IMPROVEMENTS_20, IMPROVEMENTS_21, IMPROVEMENTS_22,
                      IMPROVEMENTS_3, IMPROVEMENTS_4, IMPROVEMENTS_5,
                      IMPROVEMENTS_6, IMPROVEMENTS_7, IMPROVEMENTS_8,
                      IMPROVEMENTS_9, LIMIT, MODEL_CARD_4, MODEL_CARD_5,
                      OUTPUT_CALLS_1, OUTPUT_CALLS_2, OUTPUT_CALLS_3,
                      OUTPUT_CALLS_4, OUTPUT_CALLS_5, OUTPUT_ERRORS_1,
                      OUTPUT_ERRORS_2, OUTPUT_ERRORS_3, OUTPUT_ERRORS_4,
                      PROMPT_CARD_1, PROMPT_CARD_2, PROMPT_CARD_3, RUN_TESTS_1,
                      RUN_TESTS_2, RUN_TESTS_3, RUN_TESTS_4, RUN_TESTS_5,
                      RUN_TESTS_6, RUN_TESTS_7, RUN_TESTS_8, SETS_TABLE_2,
                      SET_CARD_1, STAGE_5, STAGE_6, STAGE_7, TEST_COMMANDS,
                      THINKING_1, THINKING_2, THINKING_3, THINKING_4,
                      THINKING_5, THINKING_HEADER, THINKING_STAGE_1,
                      THINKING_STAGE_2, THINKING_STAGE_3, THINKING_STAGE_4,
                      THINKING_STAGE_5, THOUGHT_CARD_1, THOUGHT_CARD_2)
from .engine import (columns, BAD, DIM, FLAG, GOLD, GREY, MODEL, OK, PY, SOFT,
                     TEXT, Card, Slide, band, bar, card, gap, heading, kv,
                     reveal, shorten, stack, table)
from .view import KINDS, PromptView, RunView

DATA = Path(__file__).parent.parent / "data"


def benchmarks(view: RunView) -> Slide:
    """Build calls by purpose and time per prompt, then the totals."""
    prompts = view.prompts
    totals = {kind: sum(p.calls[kind] for p in prompts) for kind in KINDS}
    seconds = sum(p.seconds for p in prompts)
    rows = call_rows(totals)
    per_prompt = seconds / max(1, len(prompts))
    rows.append((BENCHMARKS_1, BENCHMARKS_2.format(per_prompt)))
    end = Card(label=BENCHMARKS_4.format(len(prompts)), big=f"{seconds:.0f}",
               unit="seconds", body=[kv(rows)])

    def stage(count: int, cursor: int) -> Table:
        """The first `count` rows, row `cursor` lit, the totals at the end."""
        grid = bench_table(prompts, count, cursor)
        if count == len(prompts):
            grid.add_row(Text(STAGE_5, style="bold " + TEXT),
                         *count_cells(totals), Text(""),
                         Text(STAGE_6.format(seconds=seconds),
                              style="bold " + TEXT))
        return stack([heading(STAGE_7, view.model), gap(), grid])

    slide = table(BENCHMARKS_3, "RESULTS", len(prompts), stage,
                  lambda row: prompt_card(prompts, row), end, delay=0.15)
    slide.model = view.model
    return slide


def bench_table(prompts: list[PromptView], count: int, cursor: int) -> Table:
    """One row per prompt: calls by purpose, a time bar, the seconds.

    Args:
        prompts: the prompts of the run.
        count: how many rows to show.
        cursor: the lit row, or -1 for none.
    """
    grid = columns()
    grid.add_column("prompt", width=20, no_wrap=True, overflow="ellipsis")
    for name in ["name", "num", "str", "☏"]:
        grid.add_column(name, justify="right", no_wrap=True, min_width=4)
    grid.add_column("seconds", no_wrap=True)
    grid.add_column("", justify="right", no_wrap=True, min_width=7)
    longest = max(prompt.seconds for prompt in prompts)
    for row, prompt in enumerate(prompts[:count]):
        grid.add_row(Text(prompt.request, style=TEXT),
                     *count_cells(prompt.calls),
                     bar(prompt.seconds / longest, 10),
                     Text(BENCHMARKS_2.format(prompt.seconds), style=TEXT),
                     style=band(row == cursor))
    return grid


def count_cells(calls: dict[str, int]) -> list[Text]:
    """The name, number and string counts, then the total in yellow."""
    cells = [count_text(calls[kind]) for kind in ("name", "number", "string")]
    return cells + [Text(str(sum(calls.values())), style=MODEL)]


def count_text(count: int) -> Text:
    """A call count in yellow, or a dim dot for none."""
    return Text(str(count), style=MODEL) if count else Text("·", style=DIM)


def call_rows(calls: dict[str, int]) -> list[tuple[str, str | Text]]:
    """A label and a yellow count per purpose that made calls."""
    return [(kind, Text(str(count), style=MODEL))
            for kind, count in calls.items() if count]


def prompt_card(prompts: list[PromptView], row: int) -> Card:
    """One prompt: the text, calls by purpose, the answer."""
    prompt = prompts[row]
    return Card(label=PROMPT_CARD_3.format(row + 1),
                big=f"{prompt.seconds:.1f}",
                unit="seconds",
                body=[Text(prompt.request, style=TEXT), Text(""),
                      Text(PROMPT_CARD_1,
                           style=GREY), kv(call_rows(prompt.calls)),
                      Text(""), Text(PROMPT_CARD_2, style=GREY),
                      Text(prompt.function, style=MODEL)])


#  ─── Compare models: make run MODEL=all ────────────────────────────

def short_name(model: str) -> str:
    """A model's make run MODEL=X key: qwen, smol, granite ..."""
    for spec in ALL_MODELS:
        if spec.name == model:
            return spec.keys[0]
    return model[:7]


def solved(view: RunView) -> int:
    """Return the prompts that ended with a valid call."""
    return sum(1 for prompt in view.prompts if prompt.answer)


def find(view: RunView, request: str) -> PromptView | None:
    """This run's prompt with that request (None: not run)."""
    return next((p for p in view.prompts if p.request == request), None)


def answer_key(prompt: PromptView | None) -> str:
    """The whole answer, function and values, as one comparable text."""
    if prompt is None or not prompt.answer:
        return ""
    return json.dumps(prompt.answer, sort_keys=True, ensure_ascii=False)


def majority(answers: Counter[str]) -> str:
    """The answer of a real majority: 2+ models, no tie; else "" (flag)."""
    ranked = answers.most_common(2)
    if not ranked or ranked[0][1] < 2:
        return ""
    if len(ranked) == 2 and ranked[1][1] == ranked[0][1]:
        return ""
    return ranked[0][0]


def tone(views: list[RunView], view: RunView, request: str) -> str:
    """Green: the answer most models gave; orange: another one."""
    answers = Counter(key for key in (answer_key(find(other, request))
                                      for other in views) if key)
    most = majority(answers)
    return OK if most and answer_key(find(view, request)) == most else FLAG


def compare(views: list[RunView], main: RunView) -> Slide:
    """Each prompt, each model: valid call and seconds, a column a step.

    Args:
        views: the runs of all models.
        main: the run the prompts come from.
    Returns:
        the slide that compares the models.
    """
    requests = [prompt.request for prompt in main.prompts]
    perfect = sorted((v for v in views if solved(v) == len(v.prompts)),
                     key=lambda view: view.seconds)
    rows: list[tuple[str, str | Text]] = [
        (short_name(v.model), f"{v.seconds:.0f}s") for v in perfect]
    end = card(COMPARE_1, f"{len(perfect)}", COMPARE_2.format(len(views)),
               [kv(rows)] if rows else [Text(COMPARE_4, style=BAD)])
    return table(COMPARE_3, "RESULTS", len(views),
                 lambda count, cursor: compare_stage(views, requests, count,
                                                     cursor),
                 lambda row: compare_card(views, requests, row), end,
                 rows=len(requests),
                 grow_card=lambda index: model_card(views[index]))


def compare_stage(views: list[RunView], requests: list[str], count: int,
                  cursor: int) -> Table:
    """Rows: prompts; columns: models; cells: ✓ / ✘ and seconds.

    Args:
        views: the runs of all models.
        requests: the requests, in order.
        count: how many model columns to show.
        cursor: the lit row, or -1 for none.
    Returns:
        the main part of the slide.
    """
    #  6 models must fit in the stage: one space between columns
    grid = columns((0, 0, 0, 1))
    grid.add_column("prompt", width=18, no_wrap=True, overflow="ellipsis")
    shown = views[:count]
    for view in shown:
        grid.add_column(short_name(view.model), justify="right",
                        no_wrap=True, width=7)
    for row, request in enumerate(requests):
        grid.add_row(Text(request, style=TEXT),
                     *[compare_cell(views, view, request) for view in shown],
                     style=band(row == cursor))
    grid.add_row(Text(""))
    grid.add_row(Text(COMPARE_STAGE_1, style="bold " + TEXT),
                 *[valid_cell(view) for view in shown])
    grid.add_row(Text(SETS_TABLE_2, style="bold " + TEXT),
                 *[Text(COMPARE_STAGE_4.format(view.seconds), style=OK
                        if view.seconds <= LIMIT else BAD) for view in shown])
    return stack([heading(COMPARE_STAGE_2, COMPARE_STAGE_3),
                  compare_legend(), gap(), grid])


def compare_legend() -> Table:
    """What each mark means, one per line; then the time."""
    legend = Table.grid(padding=(0, 1))
    for mark, style, meaning in [
            ("✓", OK, COMPARE_LEGEND_2),
            ("?", FLAG, COMPARE_LEGEND_3),
            ("✘", BAD, COMPARE_LEGEND_4)]:
        legend.add_row(Text(mark, style=style), Text(meaning, style=GREY))
    legend.add_row(Text(""), Text(COMPARE_LEGEND_1,
                                  style=DIM))
    return legend


def compare_cell(views: list[RunView], view: RunView, request: str) -> Text:
    """✓ and seconds if the model gave a valid call, else ✘.

    Args:
        views: the runs of all models.
        view: the run of this model.
        request: the request.
    Returns:
        the cell text.
    """
    prompt = find(view, request)
    if prompt is None:
        return Text("·", style=DIM)
    if not prompt.answer:
        return Text("✘", style=BAD)
    colour = tone(views, view, request)
    mark = "✓" if colour == OK else "?"
    return Text(COMPARE_CELL_1.format(prompt.seconds, mark=mark), style=colour)


def valid_cell(view: RunView) -> Text:
    """Valid calls out of all prompts: green only if all were valid."""
    style = OK if solved(view) == len(view.prompts) else BAD
    return Text(f"{solved(view)}/{len(view.prompts)}", style=style)


def compare_card(views: list[RunView], requests: list[str], row: int) -> Card:
    """One prompt: each model's answer, or its error.

    Args:
        views: the runs of all models.
        requests: the requests, in order.
        row: which prompt, counted from 0.
    Returns:
        the box of that prompt.
    """
    request = requests[row]
    #  model | its whole answer, wrapped: nothing cut short
    answers = Table.grid(padding=(0, 1))
    answers.add_column(no_wrap=True, style=GREY)
    answers.add_column(justify="left")
    count = 0
    for view in views:
        prompt = find(view, request)
        if prompt is not None and prompt.answer:
            count += 1
            answer = Text(prompt.function,
                          style=tone(views, view, request))
            params = json.dumps(prompt.answer["parameters"],
                                ensure_ascii=False)
            answer.append("\n" + params, style=SOFT)
        else:
            answer = Text(COMPARE_CARD_3, style=BAD)
            why = COMPARE_CARD_4 if prompt is None else prompt.error or ""
            answer.append("\n" + why, style=SOFT)
        answers.add_row(short_name(view.model), answer)
    return card(COMPARE_CARD_1.format(row + 1), str(count),
                COMPARE_CARD_2.format(len(views)),
                [Text(request, style=TEXT), Text(""), answers])


def model_card(view: RunView) -> Card:
    """One model: valid calls, total time."""
    rows: list[tuple[str, str | Text]] = [
        (MODEL_CARD_5, f"{solved(view)}/{len(view.prompts)}"),
        ("time", f"{view.seconds:.0f}s")]
    return card(short_name(view.model), f"{solved(view)}", MODEL_CARD_4,
                [Text(view.model, style=MODEL), Text(""), kv(rows)])


#  ─── Thinking first: the saved experiment ──────────────────────────

def thinking_data() -> dict[str, Any]:
    """The thinking experiment: saved once, the show only reads it."""
    with open(DATA / "thinking.json", encoding="utf-8") as file:
        found: dict[str, Any] = json.load(file)
    return found


def mark(ok: bool) -> Text:
    """A green tick for a right answer, a red cross for a wrong one."""
    return Text("✓", style=OK) if ok else Text("✗", style=BAD)


def right(data: dict[str, Any], mode: str) -> str:
    """How many prompts this mode got right, out of all."""
    rows = data["prompts"]
    return f"{sum(row[mode]['ok'] for row in rows)}/{len(rows)}"


def thinking() -> Slide:
    """Qwen thinking first on the peers set: more right, far slower."""
    data = thinking_data()
    plain, think = data["plain_seconds"], data["thinking_seconds"]
    rows: list[tuple[str, str | Text]] = [
        ("plain", THINKING_4.format(right(data, 'plain'), plain=plain)),
        ("thinking", THINKING_5.format(right(data, 'thinking'), think=think)),
        ("slower", f"{think / plain:.0f}×")]
    end = card(SET_CARD_1.format(data['set']), right(data, "thinking"),
               THINKING_1,
               [kv(rows), gap(), Text(THINKING_3.format(LIMIT=LIMIT),
                                      style=SOFT)])
    return table(THINKING_2, "RESULTS", len(data["prompts"]),
                 lambda count, cursor: thinking_stage(data, count, cursor),
                 lambda row: thought_card(data, row), end, delay=0.3)


def thinking_stage(data: dict[str, Any], count: int, cursor: int) -> Table:
    """One row per prompt: right without and with thinking, the time.

    Args:
        data: the saved results of the experiment.
        count: how many rows to show.
        cursor: the lit row, or -1 for none.
    Returns:
        the main part of the slide.
    """
    grid = columns()
    grid.add_column("prompt", width=26, no_wrap=True, overflow="ellipsis")
    grid.add_column("plain", justify="center", no_wrap=True)
    grid.add_column("thinking", justify="center", no_wrap=True)
    grid.add_column("tokens", justify="right", no_wrap=True)
    grid.add_column(THINKING_HEADER, no_wrap=True)
    grid.add_column("", justify="right", no_wrap=True, min_width=7)
    rows = data["prompts"]
    longest = max(row["thinking"]["seconds"] for row in rows)
    for index, row in enumerate(rows[:count]):
        think = row["thinking"]
        grid.add_row(Text(row["prompt"], style=TEXT),
                     mark(row["plain"]["ok"]), mark(think["ok"]),
                     Text(str(think["tokens"]), style=MODEL),
                     bar(think["seconds"] / longest, 10),
                     Text(THINKING_STAGE_2.format(think['seconds']),
                          style=TEXT),
                     style=band(index == cursor))
    if count == len(rows):
        grid.add_row(Text(THINKING_STAGE_3, style="bold " + TEXT),
                     Text(right(data, "plain"), style=OK),
                     Text(right(data, "thinking"), style=OK),
                     Text(""), Text(""), Text(""))
    intro = Text(THINKING_STAGE_1, style=SOFT)
    return stack([heading(THINKING_STAGE_4,
                          THINKING_STAGE_5.format(data['model'], data['set'])),
                  gap(), intro, gap(), grid])


def thought_card(data: dict[str, Any], index: int) -> Card:
    """One prompt: both answers, then the start of its thinking.

    Args:
        data: the saved results of the experiment.
        index: which prompt, counted from 0.
    Returns:
        the box of that prompt.
    """
    row = data["prompts"][index]
    think = row["thinking"]
    rows: list[tuple[str, str | Text]] = [
        ("expected", Text(row["expected"], style=TEXT)),
        ("plain", answer_text(row["plain"])),
        ("thinking", answer_text(think))]
    return card(COMPARE_CARD_1.format(index + 1), f"{think['seconds']:.0f}",
                THOUGHT_CARD_1,
                [Text(row["prompt"], style=TEXT), gap(), kv(rows), gap(),
                 Text(THOUGHT_CARD_2, style=GREY),
                 Text(shorten(think["thought"], 240), style=SOFT)])


def answer_text(answer: dict[str, Any]) -> Text:
    """The function picked, green if right, red if wrong."""
    return Text(answer["name"] or "none", style=OK if answer["ok"] else BAD)


#  ─── the output files, printed like a slow cat ─────────────────────

def cat_lines(path: str, data: object) -> list[Text]:
    """A JSON file as `cat` prints it: indent 2, coloured like rich JSON."""
    #  the same json.dump settings as src/output.py write_json
    lines = [Text(CAT_LINES_1.format(path=path), style=GREY)]
    for line in json.dumps(data, indent=2, ensure_ascii=False).splitlines():
        coloured = Text(line)
        JSONHighlighter().highlight(coloured)
        lines.append(coloured)
    return lines


def output_calls(view: RunView) -> Slide:
    """data/output/function_calls.json, printed line by line."""
    calls = [prompt.answer for prompt in view.prompts if prompt.answer]
    count = solved(view)
    facts = kv([(OUTPUT_CALLS_1, Text(f"✓ {count}", style=OK)),
                (OUTPUT_CALLS_2, Text(f"✓ {count}", style=OK))])
    note = Text(OUTPUT_CALLS_3, style=SOFT,
                justify="center")
    box = card(Path(view.output_file).name, str(count), OUTPUT_CALLS_4,
               [stack([Align.center(facts), Text(""), note])])
    return reveal("RESULTS", OUTPUT_CALLS_5, box, top=[],
                  pieces=cat_lines(view.output_file, calls), delay=0.03,
                  start=1)


def output_errors(view: RunView) -> Slide:
    """data/reports/errors.json: what the run could not use, and why."""
    report = view.report
    total = sum(len(entries) for entries in report.values())
    facts = kv([(kind.replace("_", " "), Text(str(len(entries)), style=BAD
                                              if entries else OK))
                for kind, entries in report.items()])
    note = Text(OUTPUT_ERRORS_1, style=SOFT, justify="center")
    box = card(OUTPUT_ERRORS_2, str(total), OUTPUT_ERRORS_3,
               [stack([Align.center(facts), Text(""), note])], "bad")
    return reveal("RESULTS", OUTPUT_ERRORS_4, box, top=[],
                  pieces=cat_lines(view.report_file, report), delay=0.03,
                  start=1)


#  ─── Time: the run against the limit, and every speed-up ───────────

def finale(view: RunView) -> Slide:
    """The run's time against the limit, then every speed-up."""
    seconds = round(view.seconds)
    spare = LIMIT - seconds
    box = card(FINALE_2, str(spare), FINALE_3) \
        if spare >= 0 else card(FINALE_4, str(-spare),
                                FINALE_5, [], "bad")
    style = "bold " + (OK if seconds <= LIMIT else BAD)
    big = Table.grid()
    #  the big font has digits only: the unit goes on the line under
    big.add_row(Digits(str(seconds), style=style))
    big.add_row(Text(FINALE_6.format(LIMIT=LIMIT), style=GREY))
    return reveal(
        "RESULTS", FINALE_1, box,
        top=[heading(FINALE_7, view.path), gap(), big, gap(),
             heading(FINALE_8, FINALE_9)],
        pieces=improvements(view), delay=0.4)


def improvements(view: RunView) -> list[Text]:
    """Every speed-up in the code, each with its number or its fact."""
    prompts = view.prompts
    full = sum(len(p.tokens) for p in prompts)
    short = sum(p.values_prompt_tokens for p in prompts)
    closers = sum(params_count(p) for p in prompts)
    names = sum(p.calls["name"] for p in prompts)
    free = sum(len(p.function_steps) for p in prompts) - names
    steps = [s for p in prompts for v in p.values for s in v.steps]
    calls = sum(1 for s in steps if s.type != "heal")
    reused = sum(1 for s in steps if s.type == "fill" and not s.new)
    rows = [(IMPROVEMENTS_1, IMPROVEMENTS_2),
            (IMPROVEMENTS_3, IMPROVEMENTS_4.format(len(prompts), names=names,
                                                   free=free)),
            ("booleans", IMPROVEMENTS_5),
            ("shortlist", IMPROVEMENTS_6.format(1 - short / full)),
            (IMPROVEMENTS_7, IMPROVEMENTS_8.format(reused=reused,
                                                   calls=calls)),
            (IMPROVEMENTS_9, IMPROVEMENTS_10),
            (IMPROVEMENTS_11, IMPROVEMENTS_12),
            (IMPROVEMENTS_13, IMPROVEMENTS_14),
            (IMPROVEMENTS_15, IMPROVEMENTS_16.format(closers=closers)),
            (IMPROVEMENTS_17, IMPROVEMENTS_18),
            (IMPROVEMENTS_19, IMPROVEMENTS_20),
            (IMPROVEMENTS_21, IMPROVEMENTS_22)]
    return [Text.assemble(("✓ ", OK), (f"{name:<17}", TEXT), (what, GREY))
            for name, what in rows]


def params_count(prompt: PromptView) -> int:
    """How many values the answer has (0 if the prompt failed)."""
    params = (prompt.answer or {}).get("parameters")
    return len(params) if isinstance(params, dict) else 0


#  ─── Run the tests: the call to action ─────────────────────────────


def run_tests() -> Slide:
    """The end: the show says what the code did; now run the tests."""
    box = card(RUN_TESTS_1, str(len(TEST_COMMANDS) - 1), RUN_TESTS_2,
               [Text(RUN_TESTS_7, style=PY,
                     justify="center"),
                Text(RUN_TESTS_8, style=SOFT, justify="center")],
               "model")
    top: list[RenderableType] = [
        Text(RUN_TESTS_4, style=TEXT), gap(),
        Text(RUN_TESTS_5, style=GOLD), gap()]
    lines = [Text.assemble(("$ ", GREY), (f"{command:<30}", PY),
                           (what, SOFT)) for command, what in TEST_COMMANDS]
    end = [gap(), Text(RUN_TESTS_6,
                       style=OK)]
    return reveal("RESULTS", RUN_TESTS_3, box, top=top, pieces=lines,
                  end=end, delay=0.4)
