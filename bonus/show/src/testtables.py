"""The test shows' tables: every run per set, each set, the bar slides."""

from typing import ClassVar

from pydantic import BaseModel
from rich.console import RenderableType
from rich.padding import Padding
from rich.table import Table
from rich.text import Text

from .engine import (BAD, DIM, GOLD, GREY, OK, SOFT, TEXT, Card, Picture,
                     Slide, band, bar, card, gap, heading, kv, plural, stack)
from .testdata import (BOX_ROWS, BOX_WIDTH, Row, Run, STAGE_ROWS, STAGE_WIDTH,
                       answer_text, call_text, cell, header_lines,
                       label_text, line_of, mode_text, needed, reached,
                       right_total, score_text, set_seconds, text_rows,
                       three_columns, time_text)
from .content import (ABOUT_1, ABOUT_2, ACCURACY, ACCURACY_END, ACCURACY_TOTAL,
                      ADD_PAGE_1, ADD_PAGE_2, ANSWERS_1,
                      END_1, END_2, END_3, EXPLAIN_1, GRID_1,
                      HEADING_1, HEADING_2, HEADING_3, HEADING_4, KEY_1, KEY_2,
                      KEY_3, KEY_4, KEY_5, KEY_6, KEY_7, MASKSADD_2,
                      MASKSADD_3, MASKS_ADD_1,
                      MODEL_LINES_1, MODEL_LINES_2, PERCENT_FROM_0,
                      PERCENT_UP,
                      ROW_CARD_1, ROW_CARD_2, ROW_CARD_3, ROW_CARD_5,
                      ROW_CARD_6, ROW_CARD_7, ROW_CARD_8, ROW_CARD_9,
                      SETS_TABLE_1, SETS_TABLE_2, SET_CARD_1, SET_CARD_2,
                      SET_CARD_3, SET_TEXTS, SHOWN_1, SHOWN_2, STAGE_1,
                      STAGE_2, STAGE_3, STAGE_4, TARGET_1, TARGET_2,
                      VALIDCALLS_2, VALIDCALLS_3, VALID_CALLS_1, VALID_OUTPUTS,
                      WHY_1)


#  ─── 3. the grid ───────────────────────────────────────────────────

class Grid(BaseModel):
    """Right answers: one row per run, one column per set."""

    runs: dict[str, Run]
    sets: list[str]

    def items(self) -> list[str]:
        """One row per run."""
        return list(self.runs)

    def stage(self, cursor: int) -> RenderableType:
        """Every run, run `cursor` lit; the colour key above."""
        table = Table.grid(padding=(0, 2))
        table.add_column(no_wrap=True)
        table.add_column(no_wrap=True)
        table.add_row(Text(STAGE_1, style=GREY), self._header())
        for index, label in enumerate(self.items()):
            table.add_row(Text(label_text(label), style=TEXT),
                          self._cells(label), style=band(index == cursor))
        return stack([heading(STAGE_3, STAGE_4), self._key(), gap(),
                      table])

    def _header(self) -> Text:
        """The set names, over their columns."""
        return line_of([cell(Text(name, style=GREY), self._width(name),
                             "right") for name in self.sets], 2)

    def _width(self, name: str) -> int:
        """A set's column: its name, or a score like 38/42."""
        return max(len(name), 5)

    def _cells(self, label: str) -> Text:
        """One run's scores, one per set."""
        run = self.runs[label]
        return line_of([cell(score_text(name, right_total(run, name)),
                             self._width(name), "right")
                        for name in self.sets], 2)

    def _key(self) -> Text:
        """What the colours mean."""
        return Text.assemble((KEY_1, OK), (KEY_2, DIM),
                             (KEY_6, TEXT), (KEY_7, DIM),
                             (KEY_3, BAD), (KEY_4, DIM),
                             ("·", GREY), (KEY_5, DIM))

    def row_card(self, index: int) -> Card:
        """One run: sets at the target, each score and its time."""
        label = self.items()[index]
        run = self.runs[label]
        done = [name for name in self.sets if right_total(run, name)]
        good = sum(reached(name, right_total(run, name) or (0, 1))
                   for name in done)
        missing = [self._why(run, name) for name in self.sets
                   if name not in done]
        body: list[RenderableType] = [
            Text(mode_text(run, label), style=SOFT), Text(""),
            self._sets_table(run, done), Text(""),
            Text(ROW_CARD_9 + (", ".join(missing) or "none"), style=GREY)]
        return card(label_text(label), str(good),
                    ROW_CARD_1.format(len(done), plural(len(done), 'set')),
                    body)

    def _why(self, run: Run, name: str) -> str:
        """A set not run; errors runs only with the masks, by design."""
        if name == "errors" and run["mode"] == "unconstrained":
            return WHY_1
        return name

    def _sets_table(self, run: Run, done: list[str]) -> Table:
        """Per set: its name, the score, the time."""
        return three_columns((SETS_TABLE_1, SETS_TABLE_2), [
            (name, score_text(name, right_total(run, name)),
             time_text(set_seconds(run, name))) for name in done])


#  ─── 4 to 8. one slide per set ─────────────────────────────────────

class SetTable(BaseModel):
    """One set: a row per prompt, a ✓/✘ column per run.

    Attributes:
        groups: the prompts' numbers per category ("" when none).
        hidden: runs left out for lack of room.
    """

    set_name: str
    runs: dict[str, Run]
    rows: list[Row]
    prompts: list[str]
    widths: list[int]
    prompt_width: int
    noun: str
    groups: dict[str, list[int]]
    hidden: int

    def items(self) -> list[str]:
        """One item per prompt."""
        return self.prompts

    def stage(self, cursor: int) -> RenderableType:
        """What the set checks, then the table, prompt `cursor` lit."""
        return stack([self._heading(), self._explain(), gap(),
                      self._table(cursor)])

    def _heading(self) -> Text:
        """The set, its size, the compact key of the marks."""
        line = heading(self.set_name, HEADING_1.format(len(self.prompts),
                                                       self.noun))
        line.append_text(Text.assemble(("✓", OK), (HEADING_2, DIM),
                                       ("✘", BAD), (HEADING_3, DIM)))
        if self._unscored():
            line.append(HEADING_4, style=DIM)
        return line

    def _explain(self) -> Text:
        """What the set checks; which runs are left out, if any."""
        text = Text(SET_TEXTS[self.set_name][1], style=TEXT)
        if self.hidden:
            text.append(EXPLAIN_1.format(self.hidden), style=GREY)
        return text

    def _unscored(self) -> int:
        """How many prompts are shown but not scored."""
        return sum(not row.get("scored", True) for row in self.rows)

    def _table(self, cursor: int) -> Table:
        """The header (one column per run), then the rows."""
        table = Table.grid(padding=(0, 1))
        table.add_column(width=self.prompt_width, overflow="fold")
        table.add_column(no_wrap=True)
        table.add_row(Text(f"\n{self._first_header()}", style=GREY),
                      self._header())
        self._add_rows(table, cursor)
        return table

    def _first_header(self) -> str:
        """The title of the prompt column."""
        return self.noun

    def _header(self) -> Text:
        """Each run's name on 2 lines: the model, then its mode."""
        lines = []
        for line in range(2):
            lines.append(line_of([
                cell(Text(header_lines(label, run)[line], style=GREY), width)
                for (label, run), width in zip(self.runs.items(),
                                               self.widths)]))
        return Text("\n").join(lines)

    def _add_rows(self, table: Table, cursor: int) -> None:
        """The page of prompts that holds the lit one."""
        self._add_page(table, "", max(cursor, 0), cursor, 0)

    def _add_page(self, table: Table, group: str, shown: int, cursor: int,
                  indent: int) -> None:
        """The page of a group that holds prompt `shown`; `cursor` lit."""
        pages = self._pages(group, indent)
        page = next(one for one in pages if shown in one)
        above = sum(len(one) for one in pages[:pages.index(page)])
        below = len(self.groups[group]) - above - len(page)
        if above:
            note = ADD_PAGE_1.format('', indent=indent, above=above)
            table.add_row(Text(note, style=DIM), "")
        for index in page:
            self._add_prompt(table, index, cursor, indent)
        if below:
            note = ADD_PAGE_2.format('', indent=indent, below=below)
            table.add_row(Text(note, style=DIM), "")

    def _pages(self, group: str, indent: int) -> list[list[int]]:
        """A group's prompts cut in pages that fit the stage."""
        room = self._room()
        pages: list[list[int]] = [[]]
        used = 0
        for index in self.groups[group]:
            rows = text_rows(self.prompts[index], self.prompt_width - indent)
            if pages[-1] and used + rows > room:
                pages.append([])
                used = 0
            pages[-1].append(index)
            used += rows
        return pages

    def _room(self) -> int:
        """Count the rows left for prompts (stage minus text and header)."""
        #  heading 1, gap 2, header 2, "more above / below" 2
        above = text_rows(str(self._explain()), STAGE_WIDTH) + 7
        return STAGE_ROWS - above

    def _add_prompt(self, table: Table, index: int, cursor: int,
                    indent: int) -> None:
        """One prompt, in full (wrapped, indented), and each run's mark."""
        prompt = Padding(Text(self.prompts[index], style=TEXT),
                         (0, 0, 0, indent))
        table.add_row(prompt, self._marks(index), style=band(index == cursor))

    def _marks(self, index: int) -> Text:
        """Each run's mark on prompt `index`."""
        return line_of([cell(self._mark(self._row(label, index)), width)
                        for label, width in zip(self.runs, self.widths)])

    def _row(self, label: str, index: int) -> Row | None:
        """One run's verdict on prompt `index` (None: not reached)."""
        rows = self.runs[label]["verdicts"][self.set_name]
        return rows[index] if index < len(rows) else None

    def _mark(self, row: Row | None) -> Text:
        """✓ green, ✘ red; dim when the prompt is not scored."""
        if row is None:
            return Text("·", style=DIM)
        mark = "✓" if row["ok"] else "✘"
        if not row.get("scored", True):
            return Text(mark, style=DIM)
        return Text(mark, style=OK if row["ok"] else BAD)

    def _set_card(self) -> Card:
        """The set's target, and each run's time."""
        scored = len(self.prompts) - self._unscored()
        unit = f"{self.noun}s"
        if self._unscored():
            unit += SET_CARD_3.format(self._unscored())
        times = kv([(label_text(label),
                     time_text(set_seconds(run, self.set_name)))
                    for label, run in self.runs.items()])
        return card(SET_CARD_1.format(self.set_name), str(len(self.prompts)),
                    unit,
                    [Text(self._target(scored), style=SOFT), Text(""),
                     Text(SET_CARD_2, style=GREY), times])

    def _target(self, scored: int) -> str:
        """The target in this set's numbers."""
        if self.set_name == "errors":
            return TARGET_2.format(scored=scored)
        return TARGET_1.format(needed(scored), scored=scored)

    def row_card(self, index: int) -> Card:
        """One prompt in full, what it tests, the expected call, answers."""
        answers = [(label, self._row(label, index)) for label in self.runs]
        right = sum(bool(row and row["ok"]) for _, row in answers)
        body = self._about(self.rows[index])
        said = (ROW_CARD_7 if self.set_name == "errors"
                else ROW_CARD_8)
        room = BOX_ROWS - 1 - sum(text_rows(str(line), BOX_WIDTH)
                                  for line in body)
        body.extend([Text(said, style=GREY), self._answers(answers, room)])
        return card(ROW_CARD_2.format(self.set_name, self.noun, index + 1,
                                      len(self.prompts)), str(right),
                    ROW_CARD_3.format(len(answers), plural(len(answers),
                                                           'run')),
                    body,
                    "py" if right else "bad")

    def _about(self, row: Row) -> list[RenderableType]:
        """What it tests and the expected call (the table shows the prompt)."""
        about: list[RenderableType] = []
        if self.set_name != "errors" and any(
                other.get("tests") for other in self.rows):
            about.extend([Text(ABOUT_1.format(row.get('tests') or '·'),
                               style=SOFT), Text("")])
        if "expected" in row:
            about.extend([Text(ABOUT_2, style=GREY),
                          Text(call_text(row["expected"]), style=TEXT),
                          Text("")])
        return about

    def _answers(self, answers: list[tuple[str, Row | None]],
                 room: int) -> Table:
        """Group runs with the same answer; count what does not fit."""
        table = Table.grid(padding=(0, 1))
        table.add_column(no_wrap=True)
        #  rich: fold breaks a long path across lines instead of cutting it
        table.add_column(overflow="fold")
        left = 0
        for (_, shown), group in self._groups(answers).items():
            labels = [label_text(label) for label, _ in group]
            answer = Text(" · ".join(labels), style=TEXT)
            answer.append("\n" + shown, style=SOFT)
            rows = text_rows(str(answer), BOX_WIDTH - 2)
            #  the last row is kept for the "more runs" line
            if left or rows > room - 1:
                left += len(labels)
                continue
            room -= rows
            table.add_row(self._mark(group[0][1]), answer)
        if left:
            table.add_row(Text("+", style=GREY),
                          Text(ANSWERS_1.format(plural(left, 'run'),
                                                left=left), style=GREY))
        return table

    def _groups(self, answers: list[tuple[str, Row | None]]
                ) -> dict[tuple[str, str], list[tuple[str, Row | None]]]:
        """The runs by (mark, answer): the same answer shown once."""
        groups: dict[tuple[str, str], list[tuple[str, Row | None]]] = {}
        for label, row in answers:
            key = (str(self._mark(row)), self._shown(row))
            groups.setdefault(key, []).append((label, row))
        return groups

    def _shown(self, row: Row | None) -> str:
        """The call it wrote, or what the program said (errors)."""
        if row is None:
            return SHOWN_1
        if "got" in row:
            return answer_text(row.get("got"), row.get("expected"))
        said = [str(line) for line in row.get("said") or []]
        #  the tester keeps the last lines: the error line says it all
        errors = [line for line in said if "error" in line]
        return ("\n".join(errors or said)
                or str(row.get("tests") or SHOWN_2))


#  ─── 9. valid JSON, valid answers ─────────────────────────────────

class MasksAdd(BaseModel):
    """Per model: right answers with the masks and without.

    Attributes:
        pairs: per model, its run with the masks and its run without.
    """

    runs: dict[str, Run]
    pairs: dict[str, tuple[str, str]]
    sets: list[str]
    #  what the bars count, said on the stage and in the box
    TITLE: ClassVar[str] = ""
    EXPLAIN: ClassVar[str] = (
        MASKSADD_2)
    UNIT: ClassVar[str] = MASKSADD_3
    BOX_HEADING: ClassVar[str] = ACCURACY

    def items(self) -> list[str]:
        """One item per model."""
        return list(self.pairs)

    def stage(self, cursor: int) -> RenderableType:
        """Two bars per model, model `cursor` in bold."""
        lines: list[RenderableType] = [
            *([heading(self.TITLE, STAGE_2)] if self.TITLE else []),
            Text(self.EXPLAIN, style=TEXT),
            gap()]
        for number, model in enumerate(self.items()):
            lines.extend(self._model_lines(model, number == cursor))
        return stack([*lines, *self._end()])

    def _end(self) -> list[RenderableType]:
        """With the masks: the share of right answers, every model, set."""
        totals = [self._totals(model) for model in self.pairs]
        right = sum(total[0] for total in totals)
        size = sum(total[2] for total in totals)
        share = round(right / size * 100) if size else 0
        return [Text(ACCURACY_END.format(share=share), style=GOLD)]

    def _shared(self, model: str) -> list[str]:
        """The sets both runs of the model answered."""
        with_label, without_label = self.pairs[model]
        return [name for name in self.sets
                if right_total(self.runs[with_label], name)
                and right_total(self.runs[without_label], name)]

    def _counts(self, model: str, name: str) -> tuple[int, int, int]:
        """Right with the masks, right without, prompts: one set."""
        with_label, without_label = self.pairs[model]
        mine = right_total(self.runs[with_label], name) or (0, 0)
        alone = right_total(self.runs[without_label], name) or (0, 0)
        return mine[0], alone[0], mine[1]

    def _totals(self, model: str) -> tuple[int, int, int]:
        """The same, over the shared sets."""
        counts = [self._counts(model, name) for name in self._shared(model)]
        return (sum(count[0] for count in counts),
                sum(count[1] for count in counts),
                sum(count[2] for count in counts))

    def _model_lines(self, model: str, lit: bool) -> list[RenderableType]:
        """Two bars: with the masks, without."""
        mine, alone, size = self._totals(model)
        top = Text(f"{model:<10}", style="bold " + TEXT if lit else SOFT)
        top.append_text(bar(mine / size if size else 0, 30, OK))
        top.append(MODEL_LINES_1.format(mine=mine, size=size), style=GREY)
        low = Text(" " * 10)
        low.append_text(bar(alone / size if size else 0, 30, GREY))
        low.append(MODEL_LINES_2.format(alone=alone, size=size), style=GREY)
        return [top, low, Text("")]

    def row_card(self, index: int) -> Card:
        """One model: what the masks add, set by set."""
        model = self.items()[index]
        mine, alone, _ = self._totals(model)
        rows = []
        times = []
        for name in self._shared(model):
            right, free, size = self._counts(model, name)
            rows.append((name, Text(f"{right}/{size}", style=OK),
                         Text(f"{free}/{size}", style=SOFT)))
            times.append((name, *self._times(model, name)))
        _, _, size = self._totals(model)
        #  the accuracy with the masks, then how many times the right
        #  answers ("+50%" read like 5% -> 7.5%, not 5% -> 55%)
        after = round(mine / size * 100) if size else 0
        ratio = f"{mine / alone:.1f}".replace(".0", "") if alone else ""
        return card(model, f"{after}%",
                    PERCENT_UP.format(ratio) if alone else PERCENT_FROM_0,
                    [Text(self.BOX_HEADING, style=GOLD),
                     three_columns((ROW_CARD_5, ROW_CARD_6), rows), Text(""),
                     three_columns((ROW_CARD_5, ROW_CARD_6),
                                   self._accuracy(model)),
                     Text(""), Text(SETS_TABLE_2, style=GOLD),
                     three_columns((ROW_CARD_5, ROW_CARD_6), times)])

    def _accuracy(self, model: str
                  ) -> list[tuple[str | Text, Text, Text]]:
        """Percent right with the masks and without: each set, then total."""
        rows = [(name, self._counts(model, name))
                for name in self._shared(model)]
        rows.append((ACCURACY_TOTAL, self._totals(model)))
        return [(Text(name, style=DIM) if name == ACCURACY_TOTAL else name,
                 _percent(mine, size, OK), _percent(alone, size, SOFT))
                for name, (mine, alone, size) in rows]

    def _times(self, model: str, name: str) -> tuple[Text, Text]:
        """One set's time with the masks, then without (red over 5 min)."""
        with_label, without_label = self.pairs[model]
        return (time_text(set_seconds(self.runs[with_label], name)),
                time_text(set_seconds(self.runs[without_label], name)))


class ValidCalls(MasksAdd):
    """Per model: valid JSON a program can use, with the masks and without."""

    TITLE: ClassVar[str] = ""
    EXPLAIN: ClassVar[str] = (
        VALIDCALLS_2)
    UNIT: ClassVar[str] = VALIDCALLS_3
    BOX_HEADING: ClassVar[str] = VALID_OUTPUTS

    def _counts(self, model: str, name: str) -> tuple[int, int, int]:
        """Valid JSON with the masks, without, prompts: one set."""
        with_label, without_label = self.pairs[model]
        mine = self.runs[with_label].get("verdicts", {}).get(name, [])
        alone = self.runs[without_label].get("verdicts", {}).get(name, [])
        return _valid(mine), _valid(alone), len(mine)

    def _end(self) -> list[RenderableType]:
        """With the masks: valid JSON on every model, or how much of it."""
        totals = [self._totals(model) for model in self.pairs]
        valid = sum(total[0] for total in totals)
        size = sum(total[2] for total in totals)
        share = round(valid / size * 100) if size else 0
        which = END_2 if valid == size else END_3
        return [Text(END_1.format(share=share, which=which),
                     style=GOLD)]


def _percent(part: int, size: int, style: str) -> Text:
    """part of size as a whole percent, 38 of 44 -> 86%: red under 50%."""
    if not size:
        return Text("·", style=DIM)
    share = round(part / size * 100)
    return Text(f"{share}%", style=BAD if share < 50 else style)


def _valid(verdicts: list[Row]) -> int:
    """How many answers were a call at all (not "got no call")."""
    return sum(isinstance(verdict.get("got"), dict) for verdict in verdicts)


def without(runs: dict[str, Run], model: str) -> str:
    """The model's unconstrained run ("" if none)."""
    for label, run in runs.items():
        if run["model"] == model and run["mode"] == "unconstrained":
            return label
    return ""


def masks_add(runs: dict[str, Run], sets: list[str]) -> Slide:
    """Each model that ran both ways; the sets both runs have.

    Args:
        runs: each run label with its run.
        sets: the set names, in order.
    Returns:
        the slide that compares with and without the masks.
    """
    scene = MasksAdd(runs=runs, pairs=_pairs(runs),
                     sets=[name for name in sets if name != "errors"])
    return still_table(MASKS_ADD_1, scene, scene.row_card(0))


def valid_calls(runs: dict[str, Run], sets: list[str]) -> Slide:
    """Valid JSON with the masks and without, as bars per model."""
    scene = ValidCalls(runs=runs, pairs=_pairs(runs),
                       sets=[name for name in sets if name != "errors"])
    return still_table(VALID_CALLS_1, scene, scene.row_card(0))


def _pairs(runs: dict[str, Run]) -> dict[str, tuple[str, str]]:
    """Each model that ran both ways: its run with masks, then without."""
    pairs: dict[str, tuple[str, str]] = {}
    for label, run in runs.items():
        other = without(runs, run["model"])
        if run["mode"] == "constrained" and other:
            pairs[run["model"]] = (label, other)
    return pairs


def grid(runs: dict[str, Run], sets: list[str]) -> Slide:
    """Right answers: one row per run, one column per set."""
    scene = Grid(runs=runs, sets=sets)
    return still_table(GRID_1, scene, scene.row_card(0))


def still_table(title: str, scene: Grid | SetTable | MasksAdd,
                first: Card) -> Slide:
    """A table shown whole at once (rows growing add nothing); browsed."""
    items = [Picture(stage=scene.stage(row), card=scene.row_card(row))
             for row in range(len(scene.items()))]
    return Slide(title=title, act="TESTS", items=items,
                 steps=[Picture(stage=scene.stage(-1), card=first,
                                delay=0.1)])
