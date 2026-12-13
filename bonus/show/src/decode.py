"""DECODE: the 4 slides every prompt repeats (a token stream each)."""

import json
from collections.abc import Sequence
from functools import partial

from rich.align import Align
from rich.console import RenderableType
from rich.table import Table
from rich.text import Text

from src.byte_table import bytes_to_unicode
from .engine import (DIM, GREY, LIT, MODEL, PY, SOFT, TEXT, Card, Picture,
                     Slide, card, gap, kv, lines_of, plural, q, stack)
from .view import PromptView, RunView
from .content import (CHOICE_1, CHOICE_2, CHOICE_3, FILL_PROMPT_1, KEPT_LINE_1,
                      KEPT_LINE_2, MODEL_CALL, NAME_STEPS_1, PART_NAME,
                      PART_STYLE, PROMPT_TOKENS_1, SHORTLIST_CARD_1,
                      SHORTLIST_CARD_2, SHORTLIST_CARD_3, SHORTLIST_CARD_4,
                      SHORTLIST_CARD_5, SHORTLIST_CARD_6, SHORT_TEXT_1,
                      TOKEN_CARD_1, TOKEN_CARD_2, TOKEN_CARD_3)

#  each byte's stand-in character, as the tokenizer stores it (" " is Ġ)
STAND_INS = bytes_to_unicode()
#  rows of every name side box body: the same height at every step
NAME_ROWS = 15


#  ─── shared by the prompt slides ───────────────────────────────────

def choice(last: bool) -> Text:
    """After a prompt: the next prompt, or the results."""
    if last:
        return Text(CHOICE_3, style=TEXT)
    return Text.assemble((CHOICE_1, TEXT),
                         (CHOICE_2, GREY))


def step_body(explain: tuple[str, str], top: list[Text],
              facts: list[tuple[str, str]],
              note: tuple[str, str]) -> list[RenderableType]:
    """2 lines, 3 top lines, the facts, 2 note lines: the same every step."""
    return [stack([
        Text("\n".join(explain), style=GREY, justify="center"), Text(""),
        Align.center(top_rows(top)), Text(""),
        Align.center(fact_rows(facts)), Text(""),
        Text("\n".join(note), style=SOFT, justify="center")])]


def top_rows(rows: list[Text]) -> Table:
    """3 lines in all, fixed width: a long row wraps, empty rows shrink."""
    grid = Table.grid()
    grid.add_column(width=24, overflow="fold")
    for row in rows:
        grid.add_row(row)
    for _ in range(3 - sum(lines_of(row, 24) for row in rows)):
        grid.add_row(Text(""))
    return grid


def scored(scores: Sequence[tuple[str, float | None]]) -> list[Text]:
    """The top 3 as rows: token, score; the winner in yellow."""
    rows = []
    for index, (piece, score) in enumerate(scores[:3]):
        style = MODEL if index == 0 else GREY
        number = "" if score is None else f"{score:.2f}"
        rows.append(Text.assemble((q(piece).ljust(16), style),
                                  (number, style)))
    return rows


def fact_rows(facts: Sequence[tuple[str, str | Text]]) -> Table:
    """Label and value rows of fixed widths (9 + 2 + 21 = 32 columns)."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(style=GREY, width=9, no_wrap=True)
    grid.add_column(style=TEXT, width=21, overflow="fold")
    for label, value in facts:
        grid.add_row(label, value)
    return grid


def phase_summary(calls: int, python: int) -> Table:
    """☏ model calls and Python steps of one phase, in 2 rows.

    Args:
        calls: how many model calls.
        python: how many Python steps.
    Returns:
        the 2 rows as a small table.
    """
    grid = Table.grid(padding=(0, 2))
    grid.add_column(justify="right")
    grid.add_column()
    grid.add_row(Text(str(calls), style=MODEL),
                 Text(plural(calls, MODEL_CALL), style=MODEL))
    grid.add_row(Text(str(python), style=PY),
                 Text(plural(python, "Python step"), style=PY))
    return grid


def prompt_slide(title: str, view: RunView, index: int, steps: list[Picture],
                 items: list[Picture], flush: bool = False) -> Slide:
    """A prompt slide: the request and n/11 on its border, m can change it."""
    return Slide(title=title, act="DECODE", steps=steps, items=items,
                 status=view.prompts[index].request, flush=flush,
                 place=f" {index + 1}/{len(view.prompts)} ", model=view.model)


def part_key() -> Text:
    """The prompt parts, each in its colour."""
    line = Text()
    for role, name in PART_NAME.items():
        line.append(f"■ {name}   ", style=PART_STYLE[role])
    return line


def authored(prompt: PromptView) -> list[tuple[str, str]]:
    """The name's tokens, each with its author's colour."""
    return [(piece, MODEL if by_model else PY)
            for piece, by_model in prompt.name_pieces]


def name_steps(steps: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """The answer's start: Python's {"name": ", then the name by author."""
    #  the name's last token holds the closing quote: Python writes it
    return [(NAME_STEPS_1, PY)] + [(piece.rstrip('"'), author)
                                   for piece, author in steps]


#  ─── Prompt: choose function, the prompt token by token ────────────

def raw_spelling(text: str) -> str:
    """How the tokenizer stores a token: bytes as stand-in characters."""
    return "".join(STAND_INS[byte] for byte in text.encode("utf-8"))


def token_roles(prompt: PromptView) -> list[str]:
    """Each token's part, found by its character offset."""
    bounds, end = [], 0
    for role, piece in prompt.parts:
        end += len(piece)
        bounds.append((end, role))
    roles, offset = [], 0
    for _, piece in prompt.tokens:
        #  the part that runs past this offset (the tokens spell the parts)
        roles.append(next((role for end, role in bounds if offset < end),
                          bounds[-1][1]))
        offset += len(piece)
    return roles


def prompt_tokens(view: RunView, index: int) -> Slide:
    """The prompt grows token by token, coloured by part.

    Args:
        view: the run's data the slides read.
        index: which prompt, counted from 0.
    Returns:
        the slide of the prompt's tokens.
    """
    prompt = view.prompts[index]
    roles = token_roles(prompt)
    count = len(prompt.tokens)
    #  146 pictures a prompt: each one is drawn only when shown
    steps = [token_picture(prompt, roles, shown, shown - 1, shown - 1, 0.03)
             for shown in range(1, count + 1)]
    steps.append(token_picture(prompt, roles, count, -1, count - 1, 0.1))
    items = [token_picture(prompt, roles, count, row, row, 0.4)
             for row in range(count)]
    return prompt_slide(PROMPT_TOKENS_1, view, index, steps, items,
                        flush=True)


def token_picture(prompt: PromptView, roles: list[str], count: int,
                  cursor: int, row: int, delay: float) -> Picture:
    """The first `count` tokens, `cursor` lit, token `row` in the box."""
    make = partial(token_drawing, prompt, roles, count, cursor, row)
    return Picture(make=make, delay=delay)


def token_drawing(prompt: PromptView, roles: list[str], count: int,
                  cursor: int, row: int) -> tuple[Table, Card]:
    """The stage and the box of one token picture."""
    return (tokens_stage(prompt, roles, count, cursor),
            token_card(prompt, roles, row))


def tokens_stage(prompt: PromptView, roles: list[str], count: int,
                 cursor: int) -> Table:
    """The parts key, then the text so far with one token lit."""
    body = Text()
    for row, (_, piece) in enumerate(prompt.tokens[:count]):
        style = PART_STYLE[roles[row]]
        if row == cursor:
            style = f"{style} on {LIT}"
        body.append(piece.replace("\n", "↵\n"), style=style)
    return stack([part_key(), gap(), body])


def token_card(prompt: PromptView, roles: list[str], row: int) -> Card:
    """One token's facts, then where the prompt's length goes.

    Args:
        prompt: the prompt's data the slides read.
        roles: the part of each token.
        row: the token to explain.
    Returns:
        the box of the token.
    """
    token_id, piece = prompt.tokens[row]
    role = roles[row]
    facts = fact_rows([
        ("raw", raw_spelling(piece)), ("text", q(piece)),
        ("part", Text(PART_NAME[role], style=PART_STYLE[role])),
        ("position", TOKEN_CARD_3.format(row + 1, len(prompt.tokens)))])
    return card("", str(token_id), TOKEN_CARD_1, [stack([
        Align.center(facts), Text(""),
        Align.center(Text(TOKEN_CARD_2, style=GREY)),
        Align.center(per_part(roles, role))])])


def per_part(roles: list[str], current: str) -> Table:
    """Each part's token count; the current token's part bright.

    Args:
        roles: the part of each token.
        current: the part of the token shown now.
    Returns:
        the counts as a small table.
    """
    grid = Table.grid(padding=(0, 2))
    grid.add_column(width=14, no_wrap=True)
    grid.add_column(width=5, justify="right", no_wrap=True)
    for role, name in PART_NAME.items():
        style = PART_STYLE[role] if role == current else DIM
        grid.add_row(Text(f"■ {name}", style=style),
                     Text(str(roles.count(role)), style=style))
    return grid


#  ─── Prompt: fill values, the shorter prompt ───────────────────────

def fill_prompt(view: RunView, index: int) -> Slide:
    """No animation: the names kept, then the new prompt."""
    prompt = view.prompts[index]
    stage = stack([kept_line(prompt), gap(), part_key(), gap(),
                   short_text(prompt)])
    shown = Picture(stage=stage, card=shortlist_card(view, prompt),
                    delay=1.0)
    return prompt_slide(FILL_PROMPT_1, view, index, [shown], [])


def kept_line(prompt: PromptView) -> Text:
    """The names kept, the chosen one last and in the model's colour."""
    names = prompt.shortlist
    return Text.assemble((KEPT_LINE_1, GREY),
                         (" · ".join(names[:-1]) + " · ", TEXT),
                         (names[-1], MODEL), (KEPT_LINE_2, GREY))


def short_text(prompt: PromptView) -> Text:
    """The shortened prompt as the first value call reads it."""
    body = Text()
    for role, piece in prompt.parts:
        if role != "functions":
            body.append(piece.replace("\n", "↵\n"), style=PART_STYLE[role])
            continue
        kept = kept_functions(piece, prompt.shortlist)
        for number, (name, line) in enumerate(kept):
            chosen = name == prompt.function
            body.append(line, style=MODEL if chosen
                        else PART_STYLE["functions"])
            if number + 1 < len(kept):
                body.append("↵\n", style=PART_STYLE["functions"])
    #  build_answer: values_start + name + '", "parameters": {' + key
    first = q(prompt.values[0].key) + ":" if prompt.values else ""
    body.append(prompt.function, style=MODEL)
    body.append(SHORT_TEXT_1 + first, style=PY)
    return body


def kept_functions(piece: str, names: list[str]) -> list[tuple[str, str]]:
    """The shortlist's lines: signatures, or JSON objects (LFM's format)."""
    lines: dict[str, str] = {}
    for line in piece.splitlines():
        if line.startswith("[{"):
            #  JSON tools: one object per function, shown one per line;
            #  raw_decode stops at the list's end ("]<|tool_list_end|>")
            for tool in json.JSONDecoder().raw_decode(line)[0]:
                lines[tool["name"]] = json.dumps(tool, ensure_ascii=False)
        else:
            lines[line.split("(")[0]] = line
    return [(name, lines[name]) for name in names]


def shortlist_card(view: RunView, prompt: PromptView) -> Card:
    """What the shortlist keeps, and why the chosen one is last.

    Args:
        view: the run's data the slides read.
        prompt: the prompt's data the slides read.
    Returns:
        the box of the shortlist.
    """
    cut = 1 - prompt.values_prompt_tokens / max(1, len(prompt.tokens))
    facts = kv([
        (SHORTLIST_CARD_1, f"{len(view.functions)} → {len(prompt.shortlist)}"),
        (SHORTLIST_CARD_2,
         f"{len(prompt.tokens)} → {prompt.values_prompt_tokens}")])
    why = Text(SHORTLIST_CARD_3, style=SOFT,
               justify="center")
    reads = Text(SHORTLIST_CARD_4, style=TEXT,
                 justify="center")
    return card(SHORTLIST_CARD_5, f"-{cut * 100:.0f}%", SHORTLIST_CARD_6,
                [stack([Align.center(facts), Text(""), why, Text(""),
                        reads])], "blue")
