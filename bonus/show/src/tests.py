"""make show-tests and make show-unhinged: a tester run as slides."""

import json
import sys
from pathlib import Path
from typing import Any

from rich.align import Align
from rich.console import RenderableType
from rich.table import Table
from rich.text import Text

from .engine import (BAD, DIM, GOLD, GREY, OK, SOFT, TEXT, Card, Show, Slide,
                     Tree, card, gap, heading, kv, plural, reveal, spaced,
                     title_card)
from .content import (AREAS, BEST_CARD_1, BEST_LINE_1, BEST_LINE_2, BEST_RUN,
                      CLOSEST_1, CONCLUSION_1, CONCLUSION_2, CONCLUSION_3,
                      CONCLUSION_4, CONCLUSION_5, ERRORS_LINE_1, ERRORS_LINE_2,
                      FASTEST_LINE_1, FORMAT_LINE_1, FORMAT_LINE_2,
                      FORMAT_LINE_3, FORMAT_LINE_4, FORMAT_LINE_5, GAP_LINE_1,
                      GAP_LINE_2, LIMIT, LOAD_1, MAIN_1, MAIN_2, MAIN_3,
                      MAIN_4, MARKS_LEGEND_1, MARKS_LEGEND_2, MARKS_LEGEND_3,
                      MASKS_TREE_1, MASKS_TREE_2, MASKS_TREE_3, MODE_LINE_1,
                      MODE_LINE_2, MODE_LINE_3, MODE_LINE_4, OPENING_1,
                      OPENING_2, OPENING_3, OPENING_4, OPENING_5, OPENING_6,
                      OPENING_CARD_1, OPENING_CARD_2, OPENING_CARD_3,
                      OPENING_CARD_4, OPENING_CARD_5, OPENING_CARD_6,
                      SET_LINE_1, SET_SLIDE_1, SET_SLIDE_2, SET_TEXTS,
                      SLIDES_TREE_1, SLIDES_TREE_2, SLIDES_TREE_3,
                      SLIDES_TREE_4, SLIDES_TREE_5, SLIDES_TREE_6, STRENGTHS_1,
                      STRENGTHS_2, STRENGTHS_3, STRENGTHS_4, STRENGTHS_CARD_1,
                      STRENGTHS_CARD_2, STRENGTHS_CARD_3, STRENGTHS_CARD_4,
                      STRENGTHS_CARD_5, STRENGTH_ROW_1, STRENGTH_ROW_2,
                      TAKEAWAYS_1, TAKEAWAYS_2, TAKEAWAYS_3, TARGET_CARD_1,
                      TARGET_CARD_2, TARGET_CARD_3, TARGET_CARD_4,
                      TEST_TITLE_1, TEST_TITLE_2, TEST_TITLE_3, TEST_TITLE_4,
                      TEST_TITLE_5, THE_SETS_1, THE_SETS_2, THE_SETS_3,
                      THE_SETS_4, UNHINGED_MEANS)
from .testdata import (Row, Run, SETS, STAGE_WIDTH, TITLE, UNHINGED, and_list,
                       clock, finished, header_lines, label_text, pair_text,
                       reached, right_total, set_seconds, shown_runs)
from .testtables import (SetTable, grid, masks_add,
                         still_table, valid_calls)


#  ─── 1. the replayed run ───────────────────────────────────────────

def opening(where: str, data: dict[str, Any]) -> Slide:
    """When the run happened, then the runs, one line per mode.

    Args:
        where: the names of the result folders.
        data: the tester's results.
    Returns:
        the slide of the replayed run.
    """
    runs: dict[str, Run] = data["runs"]
    when = str(data.get("date", ""))
    intro = Text(OPENING_1.format(when=when),
                 style=TEXT)
    masks = Text(OPENING_2, style=SOFT)
    top = [heading(OPENING_4, where), gap(), intro, masks,
           gap(), heading(OPENING_5, OPENING_6)]
    pieces = [line for line in (_mode_line(runs, "constrained"),
                                _mode_line(runs, "unconstrained")) if line]
    return reveal("TESTS", OPENING_3,
                  _opening_card(where, data), top=top, pieces=pieces,
                  draw=spaced, start=len(pieces))


def _mode_line(runs: dict[str, Run], mode: str) -> Text | None:
    """The models run in one mode, and the sets they ran."""
    chosen = {label: run for label, run in runs.items()
              if run["mode"] == mode}
    if not chosen:
        return None
    side = MODE_LINE_2 if mode == "constrained" else MODE_LINE_3
    models = [str(run["model"]) + (MODE_LINE_4 if label.endswith(
        "(stopped)") else "") for label, run in chosen.items()]
    sets = [name for name in SETS
            if any(right_total(run, name) for run in chosen.values())]
    line = Text(f"{side}\n", style=TEXT)
    line.append(f"  {', '.join(models)}\n", style=SOFT)
    line.append(MODE_LINE_1.format(and_list(sets)), style=GREY)
    return line


def _opening_card(where: str, data: dict[str, Any]) -> Card:
    """How many models, when, where, and how long the whole run took."""
    runs: dict[str, Run] = data["runs"]
    models = len({run["model"] for run in runs.values()})
    seconds = sum(set_seconds(run, name) or 0 for run in runs.values()
                  for name in SETS)
    rows: list[tuple[str, str | Text]] = [
        (OPENING_CARD_5, str(data.get("date", ""))), ("folder", where),
        (OPENING_CARD_6, clock(seconds))]
    #  older results.json files do not say which machine ran them
    if data.get("machine"):
        rows.append((OPENING_CARD_4, str(data["machine"])))
    facts = kv(rows)
    return card(OPENING_CARD_1, str(models),
                OPENING_CARD_2 if models == 1 else OPENING_CARD_3, [facts])


#  ─── 2. the sets ───────────────────────────────────────────────────

def the_sets(runs: dict[str, Run], sets: list[str]) -> Slide:
    """One line per set: its size and what it proves; then the marks."""
    top = [heading(THE_SETS_2.format(len(sets)), THE_SETS_3),
           gap()]
    pieces = [_set_line(name, runs) for name in sets]
    bottom = [gap(), heading(THE_SETS_4), _marks_legend()]
    return reveal("TESTS", THE_SETS_1, _target_card(), top=top,
                  pieces=pieces, bottom=bottom, start=len(pieces))


def _set_line(name: str, runs: dict[str, Run]) -> Text:
    """Write a set's line, its prompts, then what it proves, in grey."""
    size = len(next(iter(finished(runs, name).values()))["verdicts"][name])
    noun = SET_LINE_1 if name == "errors" else "prompts"
    line = Text(f"{name:<11}", style=TEXT)
    line.append(f"{size:>3} {noun:<15}", style=SOFT)
    line.append(SET_TEXTS[name][0], style=GREY)
    return line


def _marks_legend() -> Text:
    """✓ and ✘ explained once, in full."""
    return Text.assemble(("✓", OK), (MARKS_LEGEND_1, GREY),
                         ("✘", BAD), (MARKS_LEGEND_2, GREY),
                         ("·", DIM), (MARKS_LEGEND_3, GREY))


def _target_card() -> Card:
    """The tester's target, and the subject's time limit."""
    return card(TARGET_CARD_1, "90", TARGET_CARD_2,
                [Text(TARGET_CARD_3, style=SOFT),
                 Text(TARGET_CARD_4, style=SOFT)])


#  ─── 10. what each model is best at ───────────────────────────────

#  an area is won only when at most this many models share the top
WINNERS = 2
#  the sets whose prompts count for the speed
SCORED = ["subject", "moulinette", "peers", "hard"]


def strengths(runs: dict[str, Run]) -> Slide:
    """Per model: the areas where it alone (or with one other) is best."""
    models = _complete(runs)
    scores = {area: _area_scores(models, parts)
              for area, parts in AREAS.items()}
    scores = {area: found for area, found in scores.items() if found}
    won = _winners(scores)
    speeds = {label: _per_prompt(run, SCORED) for label, run in models.items()}
    fastest = min(speeds, key=lambda label: speeds[label])
    pieces = [_strength_row(label, scores, won, label == fastest)
              for label in models]
    top = [heading(STRENGTHS_2, STRENGTHS_3),
           Text(STRENGTHS_4,
                style=TEXT), gap()]
    return reveal("TESTS", STRENGTHS_1,
                  _strengths_card(scores, won, fastest, speeds[fastest]),
                  top=top, pieces=pieces, draw=spaced,
                  start=len(pieces))


def _area_scores(models: dict[str, Run], parts: list[tuple[str, str | None]]
                 ) -> dict[str, tuple[int, int]]:
    """Right and scored per model in an area; empty when no rows."""
    found: dict[str, tuple[int, int]] = {}
    for label, run in models.items():
        rows = [row for name, category in parts
                for row in run["verdicts"].get(name) or []
                if row.get("scored", True)
                and category in (None, row.get("category"))]
        if rows:
            found[label] = (sum(bool(row["ok"]) for row in rows), len(rows))
    return found


def _winners(scores: dict[str, dict[str, tuple[int, int]]]
             ) -> dict[str, list[str]]:
    """Each area's winners, when few enough share the best share."""
    won: dict[str, list[str]] = {}
    for area, found in scores.items():
        best = max(right / total for right, total in found.values())
        top = [label for label, (right, total) in found.items()
               if right / total == best]
        if best > 0 and len(top) <= WINNERS:
            won[area] = top
    return won


def _strength_row(label: str, scores: dict[str, dict[str, tuple[int, int]]],
                  won: dict[str, list[str]], fastest: bool) -> Table:
    """The model on the left; its won areas, or its closest one."""
    mine = [f"{area} {pair_text(scores[area][label])}"
            for area, top in won.items() if label in top]
    if fastest:
        mine.append(STRENGTHS_CARD_1)
    if mine:
        line = Text(STRENGTH_ROW_1, style=OK)
        line.append(", ".join(mine), style=TEXT)
    else:
        line = Text(STRENGTH_ROW_2, style=GREY)
        line.append(_closest(label, scores, won), style=TEXT)
    row = Table.grid(padding=(0, 2))
    row.add_column(width=9, no_wrap=True)
    row.add_column(overflow="fold")
    row.add_row(Text(label_text(label), style=GOLD), line)
    return row


def _closest(label: str, scores: dict[str, dict[str, tuple[int, int]]],
             won: dict[str, list[str]]) -> str:
    """The won area where the model is nearest the best share."""
    areas = [area for area in won if label in scores[area]] \
        or [area for area in scores if label in scores[area]]
    area = min(areas, key=lambda one: _behind(label, scores[one]))
    best = max(scores[area].values(), key=_share_of)
    return CLOSEST_1.format(pair_text(scores[area][label]), pair_text(best),
                            area=area)


def _behind(label: str, found: dict[str, tuple[int, int]]) -> float:
    """How far the model's share is under the best share of the area."""
    best = max(_share_of(pair) for pair in found.values())
    return best - _share_of(found[label])


def _share_of(pair: tuple[int, int]) -> float:
    """Right out of scored."""
    return pair[0] / pair[1]


def _strengths_card(scores: dict[str, dict[str, tuple[int, int]]],
                    won: dict[str, list[str]], fastest: str,
                    seconds: float) -> Card:
    """Each area and who won it, "a tie" when too many share the top."""
    rows: list[tuple[str, str | Text]] = [
        (area, ", ".join(label_text(label) for label in won[area])
         if area in won else STRENGTHS_CARD_5) for area in scores]
    rows.append((STRENGTHS_CARD_1,
                 STRENGTHS_CARD_2.format(label_text(fastest),
                                         seconds=seconds)))
    return card(STRENGTHS_CARD_3, str(len(won) + 1),
                STRENGTHS_CARD_4.format(len(scores) + 1), [kv(rows)])


#  ─── 11. what the run shows ────────────────────────────────────────

def takeaways(runs: dict[str, Run], sets: list[str]) -> Slide:
    """Computed from the results: crashes, format, best, fastest, gaps.

    Args:
        runs: each run label with its run.
        sets: the set names, in order.
    Returns:
        the slide of what the run shows.
    """
    models = _complete(runs)
    pieces = [line for line in [
        _errors_line(models), _format_line(runs, sets, "constrained"),
        _format_line(runs, sets, "unconstrained"),
        _best_line(models, sets), _fastest_line(models, sets),
        _gap_line(models, sets)] if line]
    bottom: list[RenderableType] = [gap()]
    bottom.extend(Text(line, style=GOLD)
                  for line in _conclusion(models, sets))
    return reveal("TESTS", TAKEAWAYS_1, _best_card(models, sets),
                  top=[heading(TAKEAWAYS_2, TAKEAWAYS_3), gap()],
                  pieces=pieces, draw=spaced, bottom=bottom,
                  start=len(pieces))


def _complete(runs: dict[str, Run]) -> dict[str, Run]:
    """The finished runs with the masks: a stopped run never wins."""
    masked = {label: run for label, run in runs.items()
              if run["mode"] == "constrained"} or runs
    done = {label: run for label, run in masked.items()
            if not label.endswith("(stopped)")}
    return done or masked


def _errors_line(models: dict[str, Run]) -> Text | None:
    """Tell whether every run handled every broken input."""
    ran = {label: pair for label, pair in
           ((label, right_total(run, "errors"))
            for label, run in models.items()) if pair}
    if not ran:
        return None
    size = next(iter(ran.values()))[1]
    short = [f"{label_text(label)} {pair[0]}"
             for label, pair in ran.items() if pair[0] < pair[1]]
    if not short:
        return _fact("✓", ERRORS_LINE_2.format(size=size))
    return _fact("✘", ERRORS_LINE_1.format(', '.join(short), size=size))


def _fact(mark: str, text: str) -> Text:
    """One takeaway: ✓ green, ✘ red, • grey; then its sentence."""
    style = {"✓": OK, "✘": BAD}.get(mark, GREY)
    line = Text(f"{mark} ", style=style)
    line.append(text, style=TEXT)
    return line


def _format_line(runs: dict[str, Run], sets: list[str],
                 mode: str) -> Text | None:
    """Valid JSON with the right keys and types, or how many runs broke."""
    chosen = [label for label, run in runs.items() if run["mode"] == mode]
    if not chosen:
        return None
    side = FORMAT_LINE_3 if mode == "constrained" else FORMAT_LINE_4
    broken = [label_text(label) for label in chosen
              if any(_format_failures(runs[label], name) for name in sets)]
    if not broken:
        return _fact("✓", FORMAT_LINE_1.format(side=side))
    text = FORMAT_LINE_2.format(len(broken), side=side)
    text += f"{len(chosen)} {plural(len(chosen), 'run')}."
    if mode == "constrained":
        text += FORMAT_LINE_5.format(and_list(broken))
    return _fact("✘", text)


def _format_failures(run: Run, name: str) -> int:
    """The failed checks that are not the score or the time."""
    if name == "errors" or name not in run.get("checks", {}):
        return 0
    passed, total = run["checks"][name]
    pair = right_total(run, name)
    missed_score = pair is not None and not reached(name, pair)
    seconds = set_seconds(run, name)
    late = seconds is not None and seconds >= LIMIT
    return max(0, int(total) - int(passed) - missed_score - late)


def _best_line(models: dict[str, Run], sets: list[str]) -> Text:
    """The run with the most sets at the target."""
    best = _best(models, sets)
    good, done = _at_target(models[best[0]], sets)
    if len(best) == 1:
        return _fact("•", BEST_LINE_2.format(_names(best), good=good,
                                             done=done))
    return _fact("•", BEST_LINE_1.format(_names(best), good=good, done=done))


def _best(models: dict[str, Run], sets: list[str]) -> list[str]:
    """Most sets at the target, then the larger share: every run tied."""
    scores = {label: (_at_target(run, sets), _share(run, sets))
              for label, run in models.items()}
    top = max(scores.values())
    return [label for label, score in scores.items() if score == top]


def _names(labels: list[str]) -> str:
    """qwen, smol and lfm: the runs by their labels."""
    return and_list([label_text(label) for label in labels])


def _at_target(run: Run, sets: list[str]) -> tuple[int, int]:
    """Count the sets at the target and the sets run."""
    pairs = [(name, right_total(run, name)) for name in sets]
    done = [(name, pair) for name, pair in pairs if pair]
    return sum(reached(name, pair) for name, pair in done), len(done)


def _share(run: Run, sets: list[str]) -> float:
    """Right answers over answers, every set but errors."""
    pairs = [right_total(run, name) for name in sets if name != "errors"]
    right = sum(pair[0] for pair in pairs if pair)
    total = sum(pair[1] for pair in pairs if pair)
    return right / total if total else 0.0


def _fastest_line(models: dict[str, Run], sets: list[str]) -> Text | None:
    """The run with the fewest seconds per prompt, over its sets."""
    if len(models) < 2:
        return None
    fastest = min(models, key=lambda label: _per_prompt(models[label], sets))
    seconds = _per_prompt(models[fastest], sets)
    return _fact("•", FASTEST_LINE_1.format(label_text(fastest),
                                            clock(seconds)))


def _per_prompt(run: Run, sets: list[str]) -> float:
    """Return the seconds per prompt, over every set the run finished."""
    done = [name for name in sets if name in run["seconds"]]
    seconds = sum(float(run["seconds"][name]) for name in done)
    prompts = sum(len(run["verdicts"].get(name) or []) for name in done)
    return seconds / prompts if prompts else float("inf")


def _gap_line(models: dict[str, Run], sets: list[str]) -> Text | None:
    """The set where the runs differ most: its lowest and highest score."""
    if len(models) < 2:
        return None
    widest: tuple[float, str] = (0.0, "")
    for name in sets:
        shares = _shares(models, name)
        if len(shares) > 1 and max(shares) - min(shares) > widest[0]:
            widest = (max(shares) - min(shares), name)
    if not widest[1]:
        return _fact("•", GAP_LINE_2)
    pairs = {label: right_total(run, widest[1])
             for label, run in models.items()}
    scored = {label: pair for label, pair in pairs.items() if pair}
    low = min(scored, key=lambda label: scored[label][0])
    high = max(scored, key=lambda label: scored[label][0])
    total = scored[high][1]
    return _fact("•", GAP_LINE_1.format(
        widest[1], label_text(low), scored[low][0], label_text(high),
        scored[high][0], total=total))


def _shares(models: dict[str, Run], name: str) -> list[float]:
    """Each run's share of right answers in one set."""
    pairs = [right_total(run, name) for run in models.values()]
    return [_share_of(pair) for pair in pairs if pair]


def _conclusion(models: dict[str, Run], sets: list[str]) -> list[str]:
    """The lines to remember, one idea each."""
    best = _best(models, sets)
    valid = not any(_format_failures(run, name)
                    for run in models.values() for name in sets)
    if valid:
        return [CONCLUSION_3,
                CONCLUSION_4,
                CONCLUSION_5.format(_names(best))]
    return [CONCLUSION_1,
            CONCLUSION_2.format(_names(best))]


def _best_card(models: dict[str, Run], sets: list[str]) -> Card:
    """The best run, in big digits: its sets at the target."""
    best = _best(models, sets)
    good, done = _at_target(models[best[0]], sets)
    return card(plural(len(best), BEST_RUN), str(good),
                BEST_CARD_1.format(plural(done, 'set'), done=done),
                [Text(_names(best), style=TEXT, justify="center")])


#  ─── 0. the title ─────────────────────────────────────────────────

def test_title(runs: dict[str, Run], sets: list[str], masks: bool) -> Slide:
    """The title page: TEST in block letters, the slides in the box.

    Args:
        runs: each run label with its run.
        sets: the set names, in order.
        masks: True for the show with and without the masks.
    Returns:
        the title slide.
    """
    models = len({run["model"] for run in runs.values()})
    count = len(sets)
    what = TEST_TITLE_4 if masks else TEST_TITLE_5
    story = (f"{what}: {models} {plural(models, 'model')}, "
             f"{count} {plural(count, 'set')}")
    steps = _masks_tree() if masks else _slides_tree(sets)
    #  the unhinged show: the runs without the masks
    if masks:
        return title_card(
            TEST_TITLE_2, "TESTS", UNHINGED, UNHINGED_MEANS, steps,
            [Align.center(Text(TEST_TITLE_3, style=TEXT)),
             Text(""), Align.center(Text(f"{models} "
                                         f"{plural(models, 'model')}, "
                                         f"{count} {plural(count, 'set')}",
                                         style=GREY))])
    return title_card(TEST_TITLE_1, "TESTS", TITLE, story, steps)


def _slides_tree(sets: list[str]) -> Tree:
    """The slides that follow, as the side box's tree."""
    return [(SLIDES_TREE_1, []), (SLIDES_TREE_2, []), (SLIDES_TREE_3, []),
            (SLIDES_TREE_4, [(name, []) for name in sets]),
            (SLIDES_TREE_5, []), (SLIDES_TREE_6, [])]


def _masks_tree() -> Tree:
    """The slides of the comparison show, as the side box's tree."""
    return [(MASKS_TREE_1, []), (MASKS_TREE_2, []), (MASKS_TREE_3, [])]


#  ─── the show ──────────────────────────────────────────────────────

def build_scenes(where: str, data: dict[str, Any],
                 masks: bool = False) -> list[Slide]:
    """The title, the run, the sets, the grid, each set, the end.

    Args:
        where: the names of the result folders.
        data: the tester's results.
        masks: True for the show with and without the masks. Defaults to False.
    Returns:
        the slides, in order.
    """
    if masks:
        return masks_scenes(where, data)
    runs: dict[str, Run] = {label: run for label, run in data["runs"].items()
                            if run["mode"] == "constrained"}
    data = dict(data, runs=runs)
    sets = [name for name in SETS
            if any(right_total(run, name) for run in runs.values())]
    scenes: list[Slide] = [test_title(runs, sets, False),
                           opening(where, data), the_sets(runs, sets),
                           grid(runs, sets)]
    scenes.extend(set_slide(name, runs, sets) for name in sets)
    scenes.extend([strengths(runs), takeaways(runs, sets)])
    return scenes


def masks_scenes(where: str, data: dict[str, Any]) -> list[Slide]:
    """With vs without the masks, on the sets the runs without them did.

    Args:
        where: the names of the result folders.
        data: the tester's results.
    Returns:
        the slides, in order.
    """
    without = [run for run in data["runs"].values()
               if run["mode"] == "unconstrained"]
    sets = [name for name in SETS
            if any(right_total(run, name) for run in without)]
    models = {run["model"] for run in without}
    runs = {label: only_sets(run, sets)
            for label, run in data["runs"].items() if run["model"] in models}
    data = dict(data, runs=runs)
    return [test_title(runs, sets, True), opening(where, data),
            valid_calls(runs, sets), masks_add(runs, sets)]


def only_sets(run: Run, sets: list[str]) -> Run:
    """A copy of the run that keeps only these sets."""
    kept = dict(run)
    for part in ("checks", "right", "seconds", "verdicts"):
        kept[part] = {name: value for name, value in run[part].items()
                      if name in sets}
    return kept


def set_slide(name: str, runs: dict[str, Run], sets: list[str]) -> Slide:
    """A set's slide: one row per prompt, the same for every set.

    Args:
        name: the name of the set.
        runs: each run label with its run.
        sets: the set names, in order.
    Returns:
        the slide of that set.
    """
    place = SET_SLIDE_1.format(sets.index(name) + 1, len(sets))
    shown = shown_runs(finished(runs, name))
    rows: list[Row] = next(iter(shown.values()))["verdicts"][name]
    widths = [max(3, len(max(header_lines(label, run), key=len)))
              for label, run in shown.items()]
    #  every set the same flat table, no category submenu
    groups = {"": list(range(len(rows)))}
    scene = SetTable(set_name=name, runs=shown, rows=rows,
                     prompts=[str(row["prompt"]) for row in rows],
                     widths=widths,
                     #  the prompt column: what the run columns leave
                     prompt_width=STAGE_WIDTH - sum(widths) - len(widths),
                     noun=SET_SLIDE_2 if name == "errors" else "prompt",
                     groups=groups,
                     hidden=len(finished(runs, name)) - len(shown))
    return still_table(f"{place}: {name}", scene, scene._set_card())


def load(folder: Path) -> dict[str, Any]:
    """The tester's results.json in that folder."""
    data: dict[str, Any] = json.loads(
        (folder / "results.json").read_text("utf-8"))
    if not data.get("runs"):
        raise ValueError(LOAD_1)
    return data


def merge(found: list[dict[str, Any]]) -> dict[str, Any]:
    """Several test runs as one; a finished model replaces a stopped one."""
    runs: dict[str, Run] = {}
    for data in found:
        for label, run in data["runs"].items():
            base = label.removesuffix(" (stopped)")
            if label != base and base in runs:
                continue
            if label in runs and fewer_sets(run, runs[label]):
                continue
            runs.pop(f"{base} (stopped)", None)
            runs[label] = run
    dates = " + ".join(str(data.get("date", "")) for data in found)
    machines = dict.fromkeys(str(data["machine"]) for data in found
                             if data.get("machine"))
    return {"date": dates, "machine": " + ".join(machines), "runs": runs}


def fewer_sets(run: Run, kept: Run) -> bool:
    """The same model twice: keep the run that ran more sets."""
    return len(run["verdicts"]) < len(kept["verdicts"])


def main() -> int:
    """Run the test slides; --masks plays the unhinged show.

    Prints a short message if there is nothing to show.

    Returns:
        the exit code, 0 when the show ran, 1 on an error.
    """
    #  no folder: make found no test run in bonus/test/results/
    masks = "--masks" in sys.argv[1:]
    folders = [Path(arg) for arg in sys.argv[1:] if arg != "--masks"]
    if not folders:
        print(MAIN_1,
              file=sys.stderr)
        return 1
    found = []
    for folder in folders:
        if not (folder / "results.json").is_file():
            print(MAIN_3.format(folder=folder), file=sys.stderr)
            return 1
        try:
            found.append(load(folder))
        except (OSError, ValueError, KeyError) as error:
            print(MAIN_4.format(folder=folder, error=error), file=sys.stderr)
            return 1
    where = " + ".join(folder.name for folder in folders)
    data = merge(found)
    if masks and not any(run["mode"] == "unconstrained"
                         for run in data["runs"].values()):
        print(MAIN_2, file=sys.stderr)
        return 1
    slides = build_scenes(where, data, masks)
    Show(lambda index: slides).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
