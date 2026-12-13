"""DECODE: the function choice, free Python steps and the model's calls."""

from collections.abc import Sequence

from pydantic import BaseModel
from rich.align import Align
from rich.console import RenderableType
from rich.table import Table
from rich.text import Text

from .decode import (name_steps, phase_summary, prompt_slide, authored,
                     NAME_ROWS)
from .engine import (BAD, BAND, CHIP_A, CHIP_B, DIM, GAP, GREY, MODEL, OK, PY,
                     SOFT, TEXT, Card, Picture, Slide, card, gap, pad, q,
                     seconds_text, stack)
from .view import PromptView, RunView
from .content import (CALL_CARD_NAME_1, CALL_CARD_NAME_2, CALL_CARD_NAME_3,
                      CALL_CARD_NAME_4, CALL_CARD_NAME_5, CALL_CARD_NAME_6,
                      CHOICE_STAGE_1, COST_LINE_1, COST_LINE_2, COST_LINE_3,
                      FREE_CARD_1, FREE_CARD_2, FREE_CARD_3, FREE_CARD_4,
                      FREE_CARD_5, FUNCTION_CHOICE_1, START_CARD_1,
                      START_CARD_2, START_CARD_3, START_CARD_4, START_CARD_5,
                      START_CARD_6, START_CARD_7, START_CARD_8, WON_CARD_1,
                      WON_CARD_2)


#  ─── Function choice: free Python steps and the model's calls ──────

class Choice(BaseModel):
    """The name choice at one state: what is written, what may come."""

    options: list[list[str]]
    pieces: list[tuple[str, str]]
    steps: list[tuple[str, str]] = []
    choices: list[str] = []
    rows: int = 0


def choice_states(pieces: list[tuple[str, str]]) -> list[tuple[int, bool]]:
    """(tokens written, waiting for the model) for each state."""
    states = [(0, False)]
    for position, (_, author) in enumerate(pieces):
        if author == MODEL:
            states.append((position, True))
        states.append((position + 1, False))
    return states


def apply_state(choice: Choice, written: int, active: bool) -> None:
    """Set the choice to one state: the steps written, the next options.

    Args:
        choice: the function choice, updated here.
        written: how many tokens are written.
        active: True while the model is choosing.
    """
    choice.rows = len(choice.options)
    choice.steps = choice.pieces[:written]
    position = written if active else written - 1
    choice.choices = []
    if position < 0:
        return
    before = [piece for piece, _ in choice.steps[:position]]
    for option in choice.options:
        if option[:position] != before or len(option) <= position:
            continue
        #  each next token once, in the options' order
        if option[position] not in choice.choices:
            choice.choices.append(option[position])


def function_choice(view: RunView, index: int) -> Slide:
    """Show the options, then play the choice state by state.

    Args:
        view: the run's data the slides read.
        index: which prompt, counted from 0.
    Returns:
        the slide of the function choice.
    """
    prompt = view.prompts[index]
    choice = Choice(options=list(prompt.options.values()),
                    pieces=authored(prompt))
    states = choice_states(choice.pieces)
    apply_state(choice, 0, False)
    start = start_card(choice)
    steps = []
    for count in range(1, len(choice.options) + 1):
        choice.rows = count
        steps.append(Picture(stage=choice_stage(choice, -1), card=start,
                             delay=0.2))
    items = [state_picture(view, prompt, choice, states, number)
             for number in range(len(states))]
    return prompt_slide(FUNCTION_CHOICE_1, view, index,
                        steps + items[1:], items)


def state_picture(view: RunView, prompt: PromptView, choice: Choice,
                  states: list[tuple[int, bool]], number: int) -> Picture:
    """One state: the grid as it was, its box; a model state held longer.

    Args:
        view: the run's data the slides read.
        prompt: the prompt's data the slides read.
        choice: the function choice, updated here.
        states: every state, in order.
        number: which state, counted from 0.
    Returns:
        the picture of that state.
    """
    written, active = states[number]
    apply_state(choice, written, active)
    answered = bool(choice.steps) and not active \
        and choice.steps[-1][1] == MODEL
    if number == 0:
        box = start_card(choice)
    elif number == len(states) - 1:
        box = won_card(prompt, choice)
    elif active or answered:
        box = call_card_name(view, prompt, choice, not active)
    else:
        box = free_card(choice)
    delay = 0.9 if active or answered else 0.5
    return Picture(stage=choice_stage(choice, -1, active), card=box,
                   delay=delay)


def alive(choice: Choice) -> list[list[str]]:
    """Return the options still matching every step so far."""
    written = [piece for piece, _ in choice.steps]
    return [o for o in choice.options if o[:len(written)] == written]


def lost_at(choice: Choice, option: list[str]) -> int:
    """The step where an option dropped out (-1: still in)."""
    for step, (piece, _) in enumerate(choice.steps):
        if step >= len(option) or option[step] != piece:
            return step
    return -1


def choice_stage(choice: Choice, cursor: int, active: bool = False) -> Table:
    """Draw the options grid, the answer so far, the cost once done."""
    line = Text(CHOICE_STAGE_1, style=GREY)
    line.append_text(Text.assemble(*name_steps(choice.steps)))
    parts: list[RenderableType] = [choice_grid(choice, active, cursor),
                                   gap(GAP + 1), line]
    if len(choice.steps) == len(choice.pieces):
        parts += [gap(), cost_line(choice)]
    return stack(parts)


def choice_grid(choice: Choice, active: bool, cursor: int) -> Text:
    """One row per option, one column per step; the winner's lane lit.

    Args:
        choice: the function choice.
        active: True while the model is choosing.
        cursor: the marked row, or -1 for none.
    Returns:
        the grid as text.
    """
    widths = [max(len(o[step]) for o in choice.options if len(o) > step) + 3
              for step in range(max(len(o) for o in choice.options))]
    lines = Text("  ")
    for step, width in enumerate(widths):
        #  the step number the model is choosing now, in yellow
        style = MODEL if active and step == len(choice.steps) else DIM
        lines.append(f"{step + 1}".ljust(width + 1), style=style)
    for row, option in enumerate(choice.options[:choice.rows]):
        lines.append("\n")
        lines.append_text(option_line(choice, option, widths, active,
                                      row == cursor))
    return lines


def option_line(choice: Choice, option: list[str], widths: list[int],
                active: bool, marked: bool) -> Text:
    """One option: a lit lane, a live row, or a dimmed row that lost.

    Args:
        choice: the function choice.
        option: the option's tokens.
        widths: the width of each column.
        active: True while the model is choosing.
        marked: True if this row is marked.
    Returns:
        the row as text.
    """
    left = alive(choice)
    won = len(left) == 1 and option in left
    lost = lost_at(choice, option)
    row = Text("› " if marked else "  ", style=PY)
    for step, width in enumerate(widths):
        cell = option_cell(choice, option, step, won, lost, active, marked)
        cell.pad_right(width - cell.cell_len)
        if won and step < len(option):
            cell.stylize(f"on {BAND}")
        row.append_text(cell)
        #  the lane goes on between the winner's cells
        row.append(" ",
                   style=f"on {BAND}" if won and step + 1 < len(option)
                   else "")
    return row


def option_cell(choice: Choice, option: list[str], step: int, won: bool,
                lost: int, active: bool, marked: bool) -> Text:
    """One token cell, styled by the choice.

    Args:
        choice: the function choice.
        option: the option's tokens.
        step: the column, counted from 0.
        won: True if this option won.
        lost: the step it dropped out, or -1.
        active: True while the model is choosing.
        marked: True if this row is marked.
    Returns:
        the cell as text.
    """
    if step >= len(option):
        return Text("")
    shown = f" {option[step]} "
    if lost != -1 and step >= lost:
        return Text(shown, style=GREY if marked else DIM)
    if step < len(choice.steps):
        author = choice.steps[step][1]
        return Text(shown,
                    style=author if won else f"{author} on {CHIP_B}")
    if won:
        return Text(shown, style=TEXT)
    if active and step == len(choice.steps):
        return Text(shown, style=f"{TEXT} on {CHIP_A} underline")
    return Text(shown, style=f"{GREY} on {CHIP_A}")


def model_calls(choice: Choice) -> int:
    """How many of the steps so far the model chose."""
    return sum(1 for _, author in choice.steps if author == MODEL)


def cost_line(choice: Choice) -> Text:
    """Write the calls spent and free steps in one line."""
    calls = model_calls(choice)
    return Text.assemble((COST_LINE_1, GREY),
                         (COST_LINE_2.format(calls=calls), MODEL),
                         (" · ", GREY),
                         (COST_LINE_3.format(len(choice.steps) - calls), PY))


def name_body(lines: Sequence[RenderableType]) -> list[RenderableType]:
    """A name box's body: each line centred, always NAME_ROWS high."""
    return [stack([Align.center(line) for line in pad(lines, NAME_ROWS)])]


def start_card(choice: Choice) -> Card:
    """Before the choice: the options as tokens, the shared start."""
    count = len(choice.options)
    return card(START_CARD_1, str(count), START_CARD_2, name_body([
        Text(START_CARD_3.format(count=count), style=GREY), Text(""),
        Text(START_CARD_4.format(q(choice.pieces[0][0])), style=TEXT),
        Text(START_CARD_5, style=PY), Text(""),
        Text(START_CARD_6, style=GREY),
        Text(START_CARD_7, style=PY),
        Text(START_CARD_8, style=MODEL)]))


def logit_row(piece: str, logit: float, allowed: bool, won: bool) -> Text:
    """One token: its logit, ✓ allowed or ✘ masked, the winner in yellow."""
    style = MODEL if won else TEXT if allowed else DIM
    row = Text.assemble((q(piece).ljust(14), style), (f"{logit:5.1f}", style),
                        "  ")
    row.append("✓" if allowed else "✘", style=OK if allowed else BAD)
    return row


def option_row(piece: str, logit: float, won: bool) -> Text:
    """One allowed option: its logit, ← on the winner."""
    style = MODEL if won else TEXT
    return Text.assemble((q(piece).ljust(14), style),
                         (f"{logit:5.1f}", style),
                         ("  ←" if won else "", style))


def call_card_name(view: RunView, prompt: PromptView, choice: Choice,
                   answered: bool) -> Card:
    """☏ the model's free top 5 against the options we allow.

    Args:
        view: the run's data the slides read.
        prompt: the prompt's data the slides read.
        choice: the function choice.
        answered: True once the model has picked.
    Returns:
        the box of the model call.
    """
    #  answered: the model's pick is already the last step written
    step = len(choice.steps) - (1 if answered else 0)
    calls = sum(1 for _, author in choice.pieces[:step] if author == MODEL)
    model_steps = [s for s in prompt.function_steps if s.by == "model"]
    free: list[tuple[str, float]] = []
    allowed: list[tuple[str, float]] = []
    if calls < len(model_steps):
        free = list(model_steps[calls].ranking_unmasked)
        ranking = model_steps[calls].ranking
        allowed = [(piece, score) for piece, score in ranking
                   if piece in choice.choices]
    best = allowed[0][0] if allowed else ""
    lines: list[RenderableType] = [Text(CALL_CARD_NAME_3,
                                        style=GREY)]
    lines += [logit_row(piece, logit, piece in choice.choices,
                        answered and piece == best) for piece, logit in free]
    lines += [Text(""), Text(CALL_CARD_NAME_4.format(len(choice.choices)),
                             style=GREY)]
    lines += [option_row(piece, logit, answered and piece == best)
              for piece, logit in allowed]
    lines = pad(lines, NAME_ROWS - 2)
    #  2 lines always: the box keeps its height when the pick appears
    lines += [Text(CALL_CARD_NAME_5.format(len(choice.choices),
                                           view.vocabulary), style=SOFT),
              Text(CALL_CARD_NAME_6.format(q(best)) if answered else "",
                   style=MODEL)]
    return card(CALL_CARD_NAME_1.format(step + 1), str(len(choice.choices)),
                CALL_CARD_NAME_2,
                [stack([Align.center(stack(lines, expand=False))])], "model")


def free_card(choice: Choice) -> Card:
    """A free step: one option left for this token, Python writes it."""
    return card(FREE_CARD_1.format(len(choice.steps)), "0", FREE_CARD_2,
                name_body([Text(FREE_CARD_3, style=GREY),
                           Text(""),
                           Text(FREE_CARD_4.format(q(choice.steps[-1][0])),
                                style=PY),
                           Text(""), Text(FREE_CARD_5,
                                          style=GREY)]))


def won_card(prompt: PromptView, choice: Choice) -> Card:
    """The name's end: the calls and the seconds it took."""
    calls = model_calls(choice)
    per_call = prompt.seconds / max(1, sum(prompt.calls.values()))
    return card(WON_CARD_1, seconds_text(calls * per_call),
                WON_CARD_2, name_body([
                    Text(prompt.function, style=MODEL), Text(""),
                    phase_summary(calls, len(choice.steps) - calls)]),
                "model")
