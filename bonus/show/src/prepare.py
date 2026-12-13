"""START: read the inputs, the models, the masks, the strings."""

import ast
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from rich.align import Align
from rich.cells import cell_len
from rich.console import RenderableType
from rich.table import Table
from rich.text import Text

from src.models import ALL_MODELS, LLMModel
from src.spans import continuations
from .content import (BIAS_REQUEST, BIAS_STEPS, CACHE_1, CACHE_STAGE_1,
                      CHIP_LINES_1, DECIMALS, EXAMPLES, FUNCTION_ROWS_1,
                      HALF_CHARACTER, INPUTS_1, INPUTS_2, INPUT_TOTALS_1,
                      INPUT_TOTALS_2, INPUT_TOTALS_3, INPUT_TOTALS_4,
                      KINDS_SHORT, MASKS_1, MASKS_STAGE_1, MASKS_STAGE_2,
                      MASKS_STAGE_3, MASKS_STAGE_4, MASKS_STAGE_5, MASK_CARD_1,
                      MASK_CARD_2, MASK_CARD_3, MASK_CARD_4, MASK_CARD_5,
                      MASK_CARD_6, MATCHING_HEADER, MODEL_CARD_1, MODEL_CARD_2,
                      MODEL_CARD_3, MODEL_FACTS_1, MODEL_FACTS_2,
                      NUMBER_SITUATIONS, PROMPT_ROWS_1, STRINGS_1, STRINGS_2,
                      STRINGS_3, STRINGS_4, STRINGS_5, STRINGS_6,
                      STRINGS_CARD_1, STRINGS_CARD_2, STRING_NEXT_1,
                      STRING_NEXT_2, STRING_RESULT_1, STRING_RESULT_2,
                      STRING_RULES, STRING_SITUATIONS, TOKENS_2,
                      MASK_BANNED)
from .engine import (columns, BAD, BAND, CHIP_A, DIM, GREY, MODEL, OK,
                     PY, SOFT, TEXT, Card, Picture, Slide, band, card, center,
                     centred, chips, gap, heading, kv, q, reveal, shown_piece,
                     square, stack, table)
from .view import RunView

DATA = Path(__file__).parent.parent / "data"

#  an input entry: kind, name, parameters, error ("" when loaded)
Entry = tuple[str, str, str, str]


#  ─── Inputs: each file's entries, checked one by one ───────────────

def inputs(view: RunView, kind: str) -> Slide:
    """One input file: its entries, one aligned line each, checked.

    Args:
        view: the run's data the slides read.
        kind: function or prompt.
    Returns:
        the slide of that input file.
    """
    if kind == "function":
        title, file, rows = (INPUTS_1, view.functions_file,
                             function_rows(view))
    else:
        title, file, rows = (INPUTS_2, view.input_file,
                             prompt_rows(view))

    def stage(count: int, cursor: int) -> Table:
        """The first entries (the file's path is in the side box)."""
        return stack([entry_line(row, index == cursor)
                      for index, row in enumerate(rows[:count])])

    return table(title, "START", len(rows), stage,
                 lambda index: input_totals(kind, file, rows[:index + 1]),
                 delay=0.12, rows=0)


def params_text(function: object) -> str:
    """name: type, ... of a function entry (a broken one as best it can)."""
    params = function.get("parameters") if isinstance(function, dict) \
        else None
    if not isinstance(params, dict):
        return ""
    shown = []
    for key, kind in params.items():
        found = kind.get("type", "?") if isinstance(kind, dict) else "?"
        shown.append(f"{key}: {found}")
    return ", ".join(shown)


def function_rows(view: RunView) -> list[Entry]:
    """The loaded functions, then the skipped ones with their error."""
    rows = [("function", str(function["name"]), params_text(function), "")
            for function in view.functions]
    for item in view.report["rejected_functions"]:
        entry, error = item.get("entry"), str(item["error"])
        if isinstance(entry, dict):
            rows.append((FUNCTION_ROWS_1, str(entry.get("name", "")),
                         params_text(entry), error))
        else:
            #  not even an object: shown as its JSON
            rows.append((FUNCTION_ROWS_1, json.dumps(entry), "", error))
    return rows


def prompt_rows(view: RunView) -> list[Entry]:
    """The loaded prompts, then the skipped ones with their error."""
    rows = [("prompt", prompt.request, "", "") for prompt in view.prompts]
    for item in view.report["rejected_prompts"]:
        entry = item.get("entry")
        text = str(entry.get("prompt", "")) if isinstance(entry, dict) \
            else json.dumps(entry)
        rows.append((PROMPT_ROWS_1, text, "", str(item["error"])))
    return rows


def input_totals(kind: str, file: str, rows: list[Entry]) -> Card:
    """How many of the entries so far were loaded, and skipped.

    Args:
        kind: function or prompt.
        file: the path of the input file.
        rows: the entries shown so far.
    Returns:
        the side box with the counts.
    """
    skipped = sum(1 for row in rows if row[3])
    lines = centred([
        square(str(skipped), BAD if skipped else GREY), Text(""),
        Text(INPUT_TOTALS_3.format(kind=kind), style=GREY), Text(""), Text(""),
        Text.assemble((INPUT_TOTALS_4, GREY), ("✓", OK)), Text(""),
        #  the path is wider than the box: folder, then file, never cut
        Text(str(Path(file).parent) + "/", style=TEXT),
        Text(Path(file).name, style=TEXT)])
    #  white = loaded (good), red = skipped (bad)
    return card(INPUT_TOTALS_1, str(len(rows) - skipped),
                INPUT_TOTALS_2.format(kind=kind),
                lines)


def entry_line(row: Entry, lit: bool) -> Table:
    """One entry in columns: a wrapped part stays under its column.

    Args:
        row: the entry.
        lit: True if it is the entry shown now.
    Returns:
        the entry as a small table.
    """
    kind, name, params, error = row
    mark = Text("✘ " if error else "✓ ", style=BAD if error else OK)
    name_style, params_style = TEXT, GREY
    if error:
        #  a skipped entry is struck through; an empty name stays grey
        name_style = "strike " + DIM if name else GREY
        params_style = "strike " + DIM
    shown = Text(name or "(empty)", style=name_style)
    why = Text(error, style=BAD)
    #  rich: a grid cell wraps inside its own column, not to the edge
    grid = Table.grid()
    grid.add_column(no_wrap=True)
    if kind == "prompt":
        grid.add_column()
        grid.add_row(mark, shown, style=band(lit))
        if error:
            grid.add_row(Text(""), why)
        return grid
    grid.add_column(width=33, no_wrap=True)
    grid.add_column()
    grid.add_row(mark, shown, Text(f"({params})", style=params_style),
                 style=band(lit))
    if error:
        grid.add_row(Text(""), Text(""), why)
    return grid


#  ─── Small LLMs: the 6 models and how each cuts text ───────────────

#  cells of chips per line; a longer example wraps
CHIP_WIDTH = 64


def tokenizers() -> dict[str, Any]:
    """How each model cuts the examples (fixed: tokenizers.json)."""
    with open(DATA / "tokenizers.json", encoding="utf-8") as file:
        found: dict[str, Any] = json.load(file)
    return found


def cache(view: RunView) -> Slide:
    """The models, then how the loaded one cuts text into tokens."""
    names = [spec.name for spec in ALL_MODELS]
    chosen = names.index(view.model) if view.model in names else 0
    cuts = [tokenizers()[name] for name in names]
    first = Picture(stage=cache_stage(cuts, chosen, -1),
                    card=model_card(cuts, chosen, chosen))
    items = [Picture(stage=cache_stage(cuts, chosen, index),
                     card=model_card(cuts, chosen, index))
             for index in range(len(names))]
    return Slide(title=CACHE_1, act="START", steps=[first],
                 items=items, model=view.model)


def model_card(cuts: list[dict[str, Any]], chosen: int, index: int) -> Card:
    """One model: chosen or not, what sets it apart, its facts.

    Args:
        cuts: how each model cuts the examples.
        chosen: the loaded model, counted from 0.
        index: the model to show, counted from 0.
    Returns:
        the box of that model.
    """
    spec = ALL_MODELS[index]
    status = (Text(MODEL_CARD_2, style=OK) if index == chosen
              else Text(MODEL_CARD_3, style=GREY))
    maker, name = spec.path.split("/")[:2]
    body: list[RenderableType] = [
        Align.center(status), Text(""),
        Text("\n".join(spec.curiosity), style=SOFT, justify="center"),
        Text(""), Align.center(model_facts(spec)), Text(""),
        #  the Hugging Face path on 2 lines: maker/ then name, never cut
        Align.center(Text(maker + "/", style=DIM)),
        Align.center(Text(name, style=DIM))]
    return card(spec.name, f"{cuts[index]['vocab']:,}",
                MODEL_CARD_1, [stack(body)],
                "model" if index == chosen else "py")


def model_facts(spec: LLMModel) -> Table:
    """Fixed columns: every model's card has the same shape."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(style=GREY, no_wrap=True, width=9)
    grid.add_column(style=TEXT, no_wrap=True, width=21)
    kind = KINDS_SHORT.get(spec.architecture, spec.architecture)
    for label, value in [("maker", spec.maker), ("country", spec.country),
                         ("weights",
                          MODEL_FACTS_1.format(spec.parameters / 1000000.0)),
                         ("context", MODEL_FACTS_2.format(spec.context)),
                         ("kind", kind), ("licence", spec.licence)]:
        grid.add_row(label, value)
    return grid


def cache_stage(cuts: list[dict[str, Any]], chosen: int,
                cursor: int) -> Table:
    """Draw the models, then the examples cut by the model in view.

    Args:
        cuts: how each model cuts the examples.
        chosen: the loaded model, counted from 0.
        cursor: the model the keys are on, or -1 for none.
    Returns:
        the main part of the slide.
    """
    #  browsing shows the model under the cursor, playing the chosen one
    model = cursor if cursor >= 0 else chosen
    parts: list[RenderableType] = [
        model_list(chosen, cursor), gap(),
        heading(TOKENS_2, ALL_MODELS[model].name)]
    for text in EXAMPLES:
        parts.append(example(cuts[model]["examples"][text], text))
    parts += [gap(), heading(CACHE_STAGE_1),
              specials(cuts[model]["special"])]
    return stack(parts)


def model_list(chosen: int, cursor: int) -> Table:
    """The models: › where the keys are, ✓ on the chosen one.

    Args:
        chosen: the loaded model, counted from 0.
        cursor: the model the keys are on, or -1 for none.
    Returns:
        the list, one model per line.
    """
    lines: list[RenderableType] = []
    for index, spec in enumerate(ALL_MODELS):
        here = index == cursor
        line = Text("› " if here else "  ", style=PY)
        line.append("✓ " if index == chosen else "  ", style=OK)
        line.append(spec.name, style=PY if here else TEXT)
        if here:
            line.stylize(f"on {BAND}")
        lines.append(line)
    return stack(lines)


def example(pieces: list[list[Any]], text: str) -> Table:
    """One example: its text, its chips, their ids, the byte brace.

    Args:
        pieces: each token's id and text.
        text: the example text.
    Returns:
        the example as a small table.
    """
    lines = wrap_chips(pieces)
    if len(lines) > 1:
        #  too long: the text on its own line, the chips wrapped below
        grid = Table.grid()
        grid.add_column(no_wrap=True)
        grid.add_row(Text(text, style=GREY))
        for line in lines:
            top, ids, brace = chip_lines(line)
            grid.add_row(top)
            grid.add_row(ids)
            if brace.plain.strip():
                grid.add_row(brace)
        return grid
    grid = Table.grid(padding=(0, 1))
    grid.add_column(min_width=15, no_wrap=True)
    grid.add_column(no_wrap=True)
    top, ids, brace = chip_lines(pieces)
    grid.add_row(Text(q(text), style=GREY), top)
    grid.add_row("", ids)
    if brace.plain.strip():
        grid.add_row("", brace)
    return grid


def wrap_chips(pieces: list[list[Any]]) -> list[list[list[Any]]]:
    """Split the chips into lines of at most CHIP_WIDTH cells."""
    lines: list[list[list[Any]]] = [[]]
    used = 0
    for token_id, piece in pieces:
        width = max(cell_len(shown_piece(str(piece))),
                    len(str(token_id))) + 3
        if lines[-1] and used + width > CHIP_WIDTH:
            lines.append([])
            used = 0
        lines[-1].append([token_id, piece])
        used += width
    return lines


def chip_lines(pieces: list[list[Any]]) -> list[Text]:
    """Chips, ids under them, and a labelled brace under byte pieces."""
    top, ids, brace = Text(), Text(), Text()
    run, count = 0, 0
    for index, (token_id, piece) in enumerate(pieces):
        shown = shown_piece(str(piece))
        width = max(cell_len(shown), len(str(token_id))) + 2
        style = f"{TEXT} on {CHIP_A}" if piece else f"{GREY} on {CHIP_A}"
        top.append(center(shown, width), style=style)
        top.append(" ")
        ids.append(center(str(token_id), width), style=DIM)
        ids.append(" ")
        if piece != "":
            brace.append(" " * (width + 1))
            continue
        run, count = run + width + 1, count + 1
        if index + 1 == len(pieces) or pieces[index + 1][1] != "":
            brace.append("╰" + "─" * max(0, run - 3) + "╯", style=DIM)
            brace.append(CHIP_LINES_1.format(count=count), style=GREY)
            #  the only example cut into bytes is the dinosaur
            brace.append("🦖")
            run, count = 0, 0
    return [top, ids, brace]


def specials(tokens: list[list[Any]]) -> Text:
    """A model's special tokens as grey chips."""
    line = Text()
    for token_id, piece in tokens:
        line.append(f" {piece} ", style=f"{GREY} on {CHIP_A}")
        line.append(f" {token_id}   ", style=DIM)
    return line


#  ─── Masks: one row per mask the run built ─────────────────────────

#  a mask: rule, shape, how many tokens it allows, the first of them
Mask = tuple[str, str, int, list[str]]
#  a mask this small shows the tokens it allows, as chips
ZOOM_LIMIT = 1000


def percent(share: float) -> str:
    """A share with enough digits to never read 0.00%."""
    return f"{share:7.1%}" if share >= 0.01 else f"{share:7.3%}"


def mask_rows(view: RunView) -> list[Mask]:
    """Each mask the run built, strings first, then short shapes."""
    rows = []
    for name, mask in view.masks.items():
        rule, _, shape = name.partition(" ")
        #  the shape was saved as a Python literal: " 9" with its quotes
        label = ast.literal_eval(shape) if shape else ""
        rows.append((rule, label, mask.allowed, mask.sample))
    return sorted(rows, key=mask_order)


def mask_order(row: Mask) -> tuple[bool, int, str]:
    """Sort key: strings first (False sorts first), then short shapes."""
    return (row[0] != "String", len(row[1]), row[1])


def situation(rule: str, shape: str) -> str:
    """What a mask's shape means: what was written, what may come next."""
    if rule == "String":
        return STRING_SITUATIONS.get(shape, HALF_CHARACTER)
    if shape.endswith("9") and "." in shape:
        return DECIMALS
    return NUMBER_SITUATIONS.get(shape[-1:], "")


def masks(view: RunView) -> Slide:
    """One masked_table entry per rule, with how much it allows."""
    rows = mask_rows(view)
    slide = table(MASKS_1, "START", len(rows),
                  lambda count, cursor: masks_stage(view, rows, count,
                                                    cursor),
                  lambda index: mask_card(view, rows[index]), delay=0.3)
    slide.model = view.model
    return slide


def mask_card(view: RunView, row: Mask) -> Card:
    """A mask: its shape, how much it allows, which tokens.

    Args:
        view: the run's data the slides read.
        row: one mask row.
    Returns:
        the box of that mask.
    """
    rule, label, allowed, sample = row
    body: list[RenderableType] = [
        kv([(MASK_CARD_3, rule), (MASK_CARD_4, repr(label)),
            (MASK_CARD_5, f"{view.vocabulary - allowed:,}")]),
        Text(""), Text(situation(rule, label), style=TEXT), Text("")]
    if allowed <= ZOOM_LIMIT:
        body += [Text(MASK_CARD_6, style=GREY), chips(sample)]
    else:
        body += [Text(MASK_CARD_2, style=GREY), _banned()]
    return card(f"{rule} {label!r}", f"{allowed:,}",
                MASK_CARD_1.format(view.vocabulary), body, "blue")


def _banned() -> Table:
    """Tokens a string mask bans, and why, left-aligned."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(no_wrap=True, style=TEXT)
    grid.add_column(style=SOFT)
    for tokens, why in MASK_BANNED:
        grid.add_row(tokens, why)
    return grid


def masks_stage(view: RunView, rows: list[Mask], count: int,
                cursor: int) -> Table:
    """The rows so far; once all are in, how digits fold.

    Args:
        view: the run's data the slides read.
        rows: one row per mask.
        count: how many rows to show.
        cursor: the lit row, or -1 for none.
    Returns:
        the main part of the slide.
    """
    grid = columns()
    for column in ["rule", "shape", "situation", "allowed", "share"]:
        grid.add_column(column, no_wrap=True)
    for index, (rule, label, allowed, _) in enumerate(rows[:count]):
        grid.add_row(Text(rule, style=TEXT), Text(repr(label), style=TEXT),
                     Text(situation(rule, label), style=SOFT),
                     Text(f"{allowed:>7,}", style=TEXT),
                     Text(percent(allowed / view.vocabulary), style=GREY),
                     style=band(index == cursor))
    parts: list[RenderableType] = [
        heading(MASKS_STAGE_1, MASKS_STAGE_2),
        Text(MASKS_STAGE_3, style=SOFT),
        Text(MASKS_STAGE_4, style=GREY),
        gap(), grid]
    if count == len(rows):
        parts += [gap(), Text(MASKS_STAGE_5, style=GREY)]
    return stack(parts)


def strings() -> Slide:
    """The request bias, step by step on an example."""
    return reveal(
        "START", STRINGS_1, strings_card(),
        top=[heading(STRINGS_2,
                     STRINGS_3), gap(),
             Text.assemble((STRINGS_4, GREY), (BIAS_REQUEST, TEXT)), gap(),
             heading(STRINGS_5, STRINGS_6),
             string_pieces()],
        pieces=BIAS_STEPS, draw=string_steps,
        end=[gap(), string_result()], delay=0.9)


def strings_card() -> Card:
    """The rule of every step, always in view."""
    rows = Table.grid()
    rows.add_column()
    for when, what in STRING_RULES:
        rows.add_row(Text(when, style=GREY))
        rows.add_row(Text(f"  → {what}", style=TEXT))
        rows.add_row(Text(""))
    return card(STRINGS_CARD_1, str(len(STRING_RULES)), STRINGS_CARD_2, [rows])


def string_pieces() -> Text:
    """Every piece of the request, one line per first word."""
    words = BIAS_REQUEST.split()
    lines = Text()
    for start in range(len(words)):
        line = [" ".join(words[start:end])
                for end in range(start + 1, len(words) + 1)]
        if lines.plain:
            lines.append("\n")
        lines.append("  " + "  ·  ".join(line), style=SOFT)
    return lines


def string_steps(steps: Sequence[tuple[str, str, str]]
                 ) -> list[RenderableType]:
    """One row per token: written, what the pieces say, the pick."""
    if not steps:
        return []
    grid = columns()
    grid.add_column("written", no_wrap=True)
    grid.add_column(MATCHING_HEADER)
    grid.add_column("the model")
    for written, piece, why in steps:
        grid.add_row(Text(f' "{written}', style=TEXT), string_next(written),
                     Text.assemble((piece, f"{MODEL} on {CHIP_A}"),
                                   (f"\n{why}", SOFT)))
    return [gap(), grid]


def string_next(written: str) -> Text:
    """What each matching piece adds: those tokens get the push."""
    if not written:
        return Text(STRING_NEXT_2, style=GREY)
    line = chips(sorted(continuations(BIAS_REQUEST, written, ""), key=len),
                 SOFT)
    line.append(STRING_NEXT_1, style=OK)
    return line


def string_result() -> Text:
    """The string as the model wrote it."""
    line = Text(STRING_RESULT_1, style=GREY)
    line.append(' "', style=TEXT)
    for _, piece, _ in BIAS_STEPS:
        line.append(piece, style=MODEL)
    line.append(STRING_RESULT_2.format(len(BIAS_STEPS)), style=GREY)
    return line
