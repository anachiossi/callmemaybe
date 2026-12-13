"""DECODE: the values, written token by token."""

from pydantic import BaseModel
from rich.align import Align
from rich.cells import cell_len
from rich.console import RenderableType
from rich.padding import Padding
from rich.table import Table
from rich.text import Text

from .decode import (authored, choice, name_steps, phase_summary, prompt_slide,
                     scored, step_body)
from .engine import (BLUE, CHIP_A, CHIP_B, DIM, GREY, LIT, MODEL, PY, TEXT,
                     Card, Picture, Slide, center, gap, heading, lines_of, q,
                     seconds_text, shown_piece, stack)
from .view import PromptView, RunView, StepView, ValueView
from .content import (ANSWER_LINE_1, CALL_CARD_1, CALL_CARD_2, CALL_CARD_3,
                      CALL_CARD_4, CALL_CARD_5, CALL_CARD_6, CALL_CARD_7,
                      DONE_CARD_1, FIX_PICTURE_1, FREE, HEAL_PICTURE_1, LOGITS,
                      NOTE_1, NOTE_2, NOTE_3, NOTE_4, NOTE_5, NOTE_6, NOTE_7,
                      NOTE_8, NOTE_9, PYTHON_CARD_1, PYTHON_CARD_2,
                      PYTHON_CARD_3, PYTHON_CARD_4, PYTHON_CARD_5, VALUES_1,
                      VALUES_2, VALUES_STAGE_1, VALUE_PICTURES_1)


#  ─── Values fill: each value written token by token ────────────────

class Chip(BaseModel):
    """One model call of the values: its step and the value it writes."""

    step: StepView
    key: str
    kind: str


class Writing(BaseModel):
    """What the Values slide has written so far."""

    answer: list[tuple[str, str]]
    chips: list[Chip] = []
    #  per value: its key, its chips' numbers, Python's number fix
    rows: list[tuple[str, list[int], str]] = []
    #  per browsable step: the chip it lights (-1: none) and its box
    stops: list[tuple[int, Card]] = []
    ghost: str = ""
    done: bool = False


def values(view: RunView, index: int) -> Slide:
    """The values, token by token: key, the model's steps, Python's end.

    Args:
        view: the run's data the slides read.
        index: which prompt, counted from 0.
    Returns:
        the slide that fills the values.
    """
    prompt = view.prompts[index]
    start = [*name_steps(authored(prompt)), (VALUES_2, PY)]
    state = Writing(answer=start)
    steps: list[Picture] = []
    for number, value in enumerate(prompt.values):
        steps += value_pictures(view, state, value, number)
    state.answer.append(("}}", PY))
    state.done = True
    last = index == len(view.prompts) - 1
    steps.append(Picture(stage=values_stage(state, -1, last),
                         card=done_card(prompt, state), delay=0.25))
    items = [Picture(stage=values_stage(state, chip, last), card=card)
             for chip, card in state.stops]
    return prompt_slide(VALUES_1, view, index, steps, items)


def value_pictures(view: RunView, state: Writing, value: ValueView,
                   number: int) -> list[Picture]:
    """One value: Python writes the key, the model its tokens, Python ends.

    Args:
        view: the run's data the slides read.
        state: the answer written so far, updated here.
        value: the value to write.
        number: the value's place, counted from 0.
    Returns:
        the pictures of this value, in order.
    """
    #  no ' "' here: the model writes the opening (token healing)
    state.answer.append(((", " if number else "") + f'"{value.key}":', PY))
    state.rows.append((value.key, [], ""))
    key_card = python_card(VALUE_PICTURES_1.format(q(value.key)), value.key)
    pictures = [picture(state, key_card, 0.25)]
    written, start = "", len(state.answer)
    for step in value.steps:
        if step.type == "heal":
            pictures.append(heal_picture(state, value.key, step, start))
            continue
        pictures.append(call_picture(view, state, value, step))
        if step.type == "fill":
            written += step.kept if step.closes else step.piece
    if value.kind == "string":
        state.answer.append(('"', PY))
    fixed = value.json_text.strip() != written.strip()
    if value.kind in ("number", "integer") and fixed:
        pictures.append(fix_picture(state, value, written))
    return pictures


def picture(state: Writing, card: Card, delay: float) -> Picture:
    """The stage as written now, with this box."""
    return Picture(stage=values_stage(state, -1, False), card=card,
                   delay=delay)


def call_picture(view: RunView, state: Writing, value: ValueView,
                 step: StepView) -> Picture:
    """One model call: its chip joins the answer, its box explains it.

    Args:
        view: the run's data the slides read.
        state: the answer written so far, updated here.
        value: the value being written.
        step: the model call.
    Returns:
        the picture of this call.
    """
    state.chips.append(Chip(step=step, key=value.key, kind=value.kind))
    number = len(state.chips) - 1
    state.rows[-1][1].append(number)
    card = call_card(view, state.chips[number], number)
    state.stops.append((number, card))
    if step.closes:
        #  the start that stays, then the rest struck: Python closes it
        if step.kept:
            state.answer.append((step.kept, MODEL))
        state.ghost = step.piece[len(step.kept):]
        shown = picture(state, card, 0.5)
        state.ghost = ""
        return shown
    state.answer.append((step.piece, MODEL))
    #  the bonus changed the winner: hold it, it is worth a look
    return picture(state, card, 0.8 if turned(step) else 0.25)


def heal_picture(state: Writing, key: str, step: StepView,
                 start: int) -> Picture:
    """A slip healed: the value becomes the request's own text."""
    del state.answer[start:]
    state.answer.append((' "' + step.piece, PY))
    card = python_card(HEAL_PICTURE_1.format(q(step.piece)), key)
    state.stops.append((-1, card))
    return picture(state, card, 0.4)


def fix_picture(state: Writing, value: ValueView, written: str) -> Picture:
    """The number as Python fixed it (2 → 2.0): only its new end is added."""
    final = value.json_text
    extra = final[len(written):] if final.startswith(written) else final
    state.answer.append((extra, PY))
    key, chips, _ = state.rows[-1]
    state.rows[-1] = (key, chips, final.strip())
    card = python_card(FIX_PICTURE_1.format(final.strip()), key)
    return picture(state, card, 0.4)


def turned(step: StepView) -> bool:
    """The request's bonus beat the model's own favourite token."""
    return step.bonus and step.own is not None and step.own[0] != step.piece


#  ─── the Values stage ──────────────────────────────────────────────

def values_stage(state: Writing, cursor: int, last: bool) -> Table:
    """The answer, the calls per value, then the choice.

    Args:
        state: the answer written so far.
        cursor: the lit chip, or -1 for none.
        last: True on the last prompt.
    Returns:
        the main part of the slide.
    """
    parts: list[RenderableType] = [answer_line(state), gap(),
                                   heading(VALUES_STAGE_1), gap()]
    for key, chips, fix in state.rows:
        parts.append(Text.assemble((key, PY), ("  ", ""),
                                   (f"{len(chips)} ☏", MODEL)))
        #  rich: Padding indents every line of the chips, not the first
        parts.append(Padding(chip_lines(state, chips, fix, cursor),
                             (0, 0, 0, 2)))
    if state.done:
        parts += [gap(), choice(last)]
    return stack(parts)


def answer_line(state: Writing) -> Text:
    """The JSON so far, with the ghost of a dropped token or a cursor."""
    line = Text.assemble(*state.answer)
    if state.ghost:
        line.append(state.ghost, style=f"strike {GREY} on {CHIP_B}")
        line.append(ANSWER_LINE_1, style=GREY)
    elif not state.done:
        line.append("▌", style=DIM)
    return line


def chip_lines(state: Writing, chips: list[int], fix: str,
               cursor: int) -> Text:
    """One value's calls as chips, each score under it; long rows wrap.

    Args:
        state: the answer written so far.
        chips: the numbers of this value's chips.
        fix: the number as Python fixed it, or empty.
        cursor: the lit chip, or -1 for none.
    Returns:
        the chips with their scores, on as many lines as needed.
    """
    lines: list[Text] = []
    top, under = Text(), Text()
    for number in chips:
        step = state.chips[number].step
        chip = center(shown_piece(step.piece), 4)
        if top.cell_len + cell_len(chip) > 50:
            lines += [top, under]
            top, under = Text(), Text()
        top.append(chip, style=chip_style(step, number == cursor))
        top.append(" ")
        under.append(center(mark(step), cell_len(chip)),
                     style=GREY if step.closes else BLUE)
        under.append(" ")
    if fix:
        top.append(f"→ {fix}", style=PY)
    return Text("\n").join([*lines, top, under])


def chip_style(step: StepView, lit: bool) -> str:
    """The model's chips dark, the lit one light, a dropped one struck."""
    if step.closes:
        return f"strike {TEXT} on {LIT}" if lit else f"strike {GREY}"
    return f"{MODEL} on {LIT}" if lit else f"{MODEL} on {CHIP_A}"


def mark(step: StepView) -> str:
    """What goes under a chip: its top score, + if the bonus won."""
    score = step.top[0][1] if step.top else None
    text = "" if score is None else f"{score:.0f}"
    return text + "+" if step.bonus else text


#  ─── the Values boxes ──────────────────────────────────────────────

def python_card(wrote: str, key: str) -> Card:
    """A free step: same shape as a call's box."""
    text = Text(wrote, style=PY)
    rows = [Text(""), text] if lines_of(text, 24) < 3 else [text]
    body = step_body(FREE, rows, [("allowed", PYTHON_CARD_5),
                                  ("mask", "none"), ("value", key)],
                     (PYTHON_CARD_1,
                      PYTHON_CARD_2))
    return Card(label=PYTHON_CARD_3, big="0", unit=PYTHON_CARD_4, body=body)


def call_card(view: RunView, chip: Chip, number: int) -> Card:
    """One model call: a fill token, or a true/false choose.

    Args:
        view: the run's data the slides read.
        chip: the call's chip.
        number: the call's place, counted from 0.
    Returns:
        the box of the call.
    """
    step = chip.step
    if step.type == "boolean":
        body = step_body(LOGITS, scored(step.top), [
            ("options", CALL_CARD_6), ("mask", CALL_CARD_7),
            ("value", chip.key)], (CALL_CARD_4, ""))
        return Card(label=CALL_CARD_5.format(chip.key), big=step.piece.strip(),
                    body=body, tone="model")
    allowed = CALL_CARD_1.format(step.allowed, view.vocabulary)
    rule = f"{chip.kind.capitalize()} {step.shape!r}"
    body = step_body(LOGITS, scored(step.top), [
        ("allowed", allowed), ("mask", rule), ("value", chip.key)],
        note(view, chip))
    score = step.top[0][1] or 0.0
    return Card(label=CALL_CARD_2.format(number + 1, chip.key),
                big=f"{score:.1f}",
                unit=CALL_CARD_3.format(q(step.piece)), body=body,
                tone="model")


def note(view: RunView, chip: Chip) -> tuple[str, str]:
    """The 2 lines under a call's facts: what decided this token.

    Args:
        view: the run's data the slides read.
        chip: the call's chip.
    Returns:
        the 2 lines of text.
    """
    step, bias = chip.step, f"+{view.request_bias:g}"
    if turned(step) and step.own is not None:
        return (NOTE_3.format(bias=bias),
                NOTE_4.format(q(step.own[0]), step.own[1]))
    if step.bonus and not step.closes:
        return (NOTE_5.format(bias=bias),
                NOTE_6)
    if step.closes:
        rest = NOTE_7.format(q(step.kept)) if step.kept \
            else NOTE_8
        return (NOTE_9.format(q(step.piece), chip.key), rest)
    return (NOTE_1, NOTE_2)


def done_card(prompt: PromptView, state: Writing) -> Card:
    """The values' end: the calls and the seconds they took.

    Args:
        prompt: the prompt's data the slides read.
        state: the finished answer.
    Returns:
        the last box of the slide.
    """
    #  Python: each key, a string's closing quote, heals, fixes, the }}
    strings = sum(1 for value in prompt.values if value.kind == "string")
    heals = sum(1 for value in prompt.values for step in value.steps
                if step.type == "heal")
    fixes = sum(1 for _, _, fix in state.rows if fix)
    python = len(prompt.values) + strings + heals + fixes + 1
    seconds = sum(chip.step.seconds for chip in state.chips)
    return Card(label=DONE_CARD_1, big=seconds_text(seconds),
                unit="seconds", tone="model",
                body=[Align.center(phase_summary(len(state.chips), python))])
