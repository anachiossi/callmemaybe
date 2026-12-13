"""LEARN and START: the welcome, the act titles, the lessons."""

import json
from collections.abc import Sequence

from rich.align import Align
from rich.console import RenderableType
from rich.padding import Padding
from rich.table import Table
from rich.text import Text

from src.models import ALL_MODELS
from .content import (ABOUT, ABOUT_CARD_1, ACCENT_STEPS, ACTS, ACT_TITLE_1,
                      ART, CODE_VS_ML, CONSTRAINED_1, CONSTRAINED_2,
                      CONSTRAINED_3, CONSTRAINED_4, CONSTRAINED_5,
                      CONSTRAINED_CARD_1, CONSTRAINED_CARD_10,
                      CONSTRAINED_CARD_2, CONSTRAINED_CARD_3,
                      CONSTRAINED_CARD_4, CONSTRAINED_CARD_5,
                      CONSTRAINED_CARD_6, CONSTRAINED_CARD_7,
                      CONSTRAINED_CARD_8, CONSTRAINED_CARD_9,
                      CONSTRAINED_STEPS, DECODE_TITLE_1, INFERENCE,
                      JSON_CARD_1,
                      JSON_CARD_2, JSON_CARD_3, JSON_CARD_4, JSON_CARD_5,
                      JSON_CARD_6, JSON_CARD_7, JSON_CARD_8, JSON_CARD_9,
                      JSON_EXAMPLES, JSON_GROUPS_1, JSON_GROUPS_2,
                      JSON_GROUPS_3, JSON_GROUPS_4, JSON_WHAT, JSON_WHY,
                      LANGUAGE_MODEL, LEARNING_PARTS_1, LEARNING_PARTS_2,
                      LEARNING_PARTS_3, LEARNING_PARTS_4, LEGEND_1, LEGEND_2,
                      LLM_CARD_1, LLM_CARD_2, LLM_CARD_3, LLM_CARD_4,
                      LLM_CARD_5, LLM_CARD_6, LLM_INSIDE, LLM_INTRO_1,
                      LLM_STAGE_1, LLM_STAGE_2, LLM_STAGE_3, LLM_STEPS,
                      MACHINE_LEARNING_1, MACHINE_LEARNING_2, MERGE_STEPS,
                      MODELS_CARD_1, MODELS_CARD_2, MODELS_CARD_3,
                      MODELS_CARD_4,
                      MODELS_CARD_5, MODELS_CARD_6, MODEL_KINDS, NETWORK_FLOW,
                      NETWORK_WHAT, ONE_AT_A_TIME_1, ONE_AT_A_TIME_10,
                      ONE_AT_A_TIME_11, ONE_AT_A_TIME_12, ONE_AT_A_TIME_13,
                      ONE_AT_A_TIME_14, ONE_AT_A_TIME_15, ONE_AT_A_TIME_16,
                      ONE_AT_A_TIME_17, ONE_AT_A_TIME_18, ONE_AT_A_TIME_2,
                      ONE_AT_A_TIME_3, ONE_AT_A_TIME_4, ONE_AT_A_TIME_5,
                      ONE_AT_A_TIME_6, ONE_AT_A_TIME_7, ONE_AT_A_TIME_8,
                      ONE_AT_A_TIME_9, PICK_WAYS, PROMPTING_1,
                      PROMPTING_2, PROMPTING_3, PROMPTING_4, PROMPTING_5,
                      PROMPTING_6, PROMPTING_7, PROMPTING_8,
                      PROMPTING_CARD_1, PROMPTING_CARD_2, PROMPTING_CARD_3,
                      PROMPTING_CARD_4, PROMPTING_CARD_5, PROMPTS_KEPT,
                      EGGS, RESEARCH_1, RESEARCH_2,
                      RESEARCH_4, RESEARCH_CARD_1, RESEARCH_CARD_2,
                      RESEARCH_CARD_3, RESEARCH_CARD_4, RESEARCH_CARD_5,
                      RESEARCH_CARD_6, SIGNATURE, SPEED_TRICKS, STEP_MODEL,
                      STEP_PICK, TOKENS_1, TOKENS_2, TOKENS_3, TOKENS_4,
                      TOKENS_CARD_1, TOKENS_CARD_10, TOKENS_CARD_11,
                      TOKENS_CARD_12, TOKENS_CARD_2, TOKENS_CARD_3,
                      TOKENS_CARD_4, TOKENS_CARD_5, TOKENS_CARD_6,
                      TOKENS_CARD_7, TOKENS_CARD_8, TOKENS_CARD_9,
                      TOKEN_METHODS, TOKEN_PARTS_1, TOKEN_PARTS_2,
                      TOKEN_PARTS_3, TOKEN_PARTS_4, TOKEN_PARTS_5,
                      TOKEN_PARTS_6, TRAIN_NEEDS, TRAIN_REPEAT, TRAIN_STEPS,
                      VALID_CALLS_1, VALID_JSON_1, WELCOME_1, WORKED,
                      FAILED,
                      RESEARCH_6)
from .engine import (BAD, DIM, GOLD, GREY, MODEL, OK, PY, SOFT, TEXT,
                     Card, Slide, art_line, card, chips, gap,
                     half_gap, heading, kv, page, stack, still, title_card)


def welcome() -> Slide:
    """The start page: the Makefile's art, centred in the stage."""
    parts: list[RenderableType] = [Align.center(art_line(line))
                                   for line in ART]
    parts += [Text(""), Text(""), Align.center(Text(SIGNATURE, style=SOFT))]
    return still(WELCOME_1, "LEARN", stack(parts), about_card())


def about_card() -> Card:
    """The side box: what the program does, then the 6 models."""
    body: list[RenderableType] = []
    for sentence in ABOUT:
        if body:
            body += [Text(""), Text("")]
        body += [Align.center(Text(line, style=TEXT)) for line in sentence]
    #  end credits: 3 empty lines, a small role, the names under it
    body += [Text(""), Text(""), Text(""),
             Align.center(Text(ABOUT_CARD_1, style=GREY))]
    for spec in ALL_MODELS:
        body += [Text(""), Align.center(Text(spec.name, style=PY))]
    return card(body=body)


def act_title(act: str, extra: Sequence[RenderableType] = ()) -> Slide:
    """An act's title card: block letters, its line, its steps in the box."""
    title, story, steps = ACTS[act]
    name = ACT_TITLE_1.format(list(ACTS).index(act) + 1, len(ACTS))
    return title_card(name, act, title, story, steps, extra)


def legend() -> Text:
    """The author key: white Python, yellow model."""
    return Text.assemble((LEGEND_1, PY), "     ",
                         (LEGEND_2, MODEL))


def decode_title(prompts: int) -> Slide:
    """Build Decode's title card, which also says how many prompts follow."""
    return act_title("DECODE", [
        Align.center(Text(DECODE_TITLE_1.format(prompts=prompts), style=GREY)),
        Text(""), Text(""), Align.center(legend())])


#  ─── LEARN: the knowledge the rest of the show stands on ───────────

def machine_learning() -> Slide:
    """Rules written or learned, the network, training, its costs."""
    end = [Text(INFERENCE, style=SOFT), gap(),
           Text(MACHINE_LEARNING_2, style=GOLD)]
    return page("LEARN", MACHINE_LEARNING_1, _models_card(),
                [*_learning_parts(), *end])


def _learning_parts() -> list[RenderableType]:
    """Who writes the rules, the network, training, what it needs."""
    return [stack([heading(""), _rules(), Text("")]),
            stack([heading(LEARNING_PARTS_1),
                   _flow(), Text(NETWORK_WHAT, style=SOFT), Text("")]),
            stack([heading(LEARNING_PARTS_2, LEARNING_PARTS_3),
                   _training(), Text(TRAIN_REPEAT, style=GREY), Text("")]),
            stack([heading(LEARNING_PARTS_4), _needs(), Text("")])]


def _rules() -> Table:
    """Normal programming against machine learning."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(no_wrap=True, style=PY)
    grid.add_column(style=SOFT)
    grid.add_column(style=GREY)
    for name, who, flow in CODE_VS_ML:
        grid.add_row(name, who, flow)
    return grid


def _flow() -> Text:
    """Numbers in, through the layers, numbers out."""
    line = Text()
    for index, step in enumerate(NETWORK_FLOW):
        if index:
            line.append(" → ", style=DIM)
        line.append(step, style=MODEL if step == "layer" else TEXT)
    return line


def _training() -> Table:
    """The 4 steps of training, each with its formal name."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(no_wrap=True, style=PY)
    grid.add_column(style=SOFT)
    grid.add_column(no_wrap=True, style=MODEL)
    for step, what, name in TRAIN_STEPS:
        grid.add_row(step, what, name)
    return grid


def _needs() -> Table:
    """Why training needs so much data and such chips."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(no_wrap=True, style=PY)
    grid.add_column(style=SOFT)
    for what, why in TRAIN_NEEDS:
        grid.add_row(what, why)
    return grid


def _models_card() -> Card:
    """Kinds of models, ours last."""
    name, flow = LANGUAGE_MODEL
    body: list[RenderableType] = [
        kv([*MODEL_KINDS, ("", ""), (name, Text(flow, style=GOLD))]),
        Text(""),
        Text(MODELS_CARD_4, style=SOFT),
        Text(""),
        kv([(MODELS_CARD_5, Text(MODELS_CARD_6, style=GOLD))])]
    return card(MODELS_CARD_1, MODELS_CARD_2, MODELS_CARD_3,
                body)


def llm_intro() -> Slide:
    """The pipeline step by step; inside the model, its 3 parts."""
    return page("LEARN", LLM_INTRO_1, llm_card(),
                [heading(LLM_STAGE_1, LLM_STAGE_2), gap(), _llm_steps(),
                 gap(), Text(LLM_STAGE_3, style=GOLD)])


def _llm_steps() -> Table:
    """Each step on its own line; the model's parts and the ways to pick
    under theirs."""
    steps = Table.grid(padding=(0, 1))
    steps.add_column(width=10, no_wrap=True)
    steps.add_column()
    for index, (word, line, style) in enumerate(LLM_STEPS):
        if index:
            steps.add_row(Text("  ↓", style=DIM), "")
        steps.add_row(Text(word, style=style), Text(line, style=SOFT))
        if word == STEP_MODEL:
            steps.add_row("", Padding(llm_inside(), (0, 0, 0, 1)))
        if word == STEP_PICK:
            steps.add_row("", Padding(_pick_ways(), (0, 0, 0, 1)))
    return steps


def _pick_ways() -> Table:
    """Greedy, ours; the other ways a decoder can pick."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(no_wrap=True, style=PY)
    grid.add_column(style=SOFT)
    for who, ways in PICK_WAYS:
        grid.add_row(who, ways)
    return grid


def llm_inside() -> Table:
    """The 3 parts of the model."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(no_wrap=True, style=PY)
    grid.add_column(style=SOFT)
    for title, what in LLM_INSIDE:
        grid.add_row(title, what)
    return grid


def llm_card() -> Card:
    """The size of a model, and what size costs."""
    return card(LLM_CARD_1, "175", LLM_CARD_2, [
        kv([(LLM_CARD_3, Text(LLM_CARD_6, style=GOLD))]),
        Text(""),
        Text(LLM_CARD_4, style=GREY),
        Text(LLM_CARD_5, style=SOFT),
        ], "model")


def one_at_a_time() -> Slide:
    """Why an LLM writes token by token, and what made it fast."""
    top = [heading(ONE_AT_A_TIME_4, ONE_AT_A_TIME_5),
           Text(ONE_AT_A_TIME_6, style=TEXT),
           gap(), heading(ONE_AT_A_TIME_7)]
    pieces = [Text.assemble((f"{name:<22}", PY), (idea, SOFT))
              for name, idea in SPEED_TRICKS]
    end = [gap(), Text(ONE_AT_A_TIME_8,
                       style=TEXT),
           gap(), Text(ONE_AT_A_TIME_9, style=GOLD)]
    box = card(ONE_AT_A_TIME_1, "2,522", ONE_AT_A_TIME_2, [
        kv([(ONE_AT_A_TIME_10, ONE_AT_A_TIME_11), (ONE_AT_A_TIME_12,
                                                   ONE_AT_A_TIME_13),
            (ONE_AT_A_TIME_14, ONE_AT_A_TIME_15)]),
        Text(""),
        kv([(ONE_AT_A_TIME_16, Text(ONE_AT_A_TIME_18, style=GOLD))]),
        Text(ONE_AT_A_TIME_17, style=SOFT)])
    return page("LEARN", ONE_AT_A_TIME_3, box, [*top, *pieces, *end])


def tokens() -> Slide:
    """What a token is, why, the common methods, byte-level and merges."""
    top = [heading(TOKENS_2, TOKENS_3),
           Text(TOKENS_4, style=TEXT),
           gap()]
    return page("LEARN", TOKENS_1, _tokens_card(), [*top, *_token_parts()])


def _token_parts() -> list[RenderableType]:
    """The methods, byte-level (ours), then the grouping."""
    methods = Table.grid(padding=(0, 2))
    methods.add_column(no_wrap=True, style=PY)
    methods.add_column(style=SOFT)
    for name, what in TOKEN_METHODS:
        ours = GOLD if name == "byte-level" else None
        methods.add_row(Text(name, style=ours or PY),
                        Text(what, style=ours or SOFT))
    byte = stack([heading(TOKEN_PARTS_1), Text(
        TOKEN_PARTS_2,
        style=SOFT), Text("")])
    return [stack([heading(TOKEN_PARTS_3), methods, Text("")]),
            byte,
            stack([heading(TOKEN_PARTS_4, TOKEN_PARTS_5),
                   _merges(MERGE_STEPS), half_gap(),
                   _merges(ACCENT_STEPS), half_gap(), Text(
                TOKEN_PARTS_6,
                style=GREY)])]


def _merges(steps: list[list[str]]) -> Text:
    """A token built by merges, on one line: bytes, then fewer pieces."""
    line = Text()
    for index, step in enumerate(steps):
        if index:
            line.append("  →  ", style=GREY)
        line.append_text(chips(step))
    return line


def _tokens_card() -> Card:
    """Show words to tokens, roughly."""
    body: list[RenderableType] = [
        kv([(TOKENS_CARD_3, TOKENS_CARD_4), (TOKENS_CARD_5, TOKENS_CARD_6),
            (TOKENS_CARD_7, TOKENS_CARD_8),
            (TOKENS_CARD_9, TOKENS_CARD_10)]),
        Text(""),
        Text(TOKENS_CARD_11,
             style=SOFT),
        Text(""),
        Text(TOKENS_CARD_12, style=SOFT)]
    return card(TOKENS_CARD_1, "151", TOKENS_CARD_2, body)


def json_ok(text: str) -> bool:
    """True if json.loads accepts the text."""
    try:
        json.loads(text)
    except json.JSONDecodeError:
        return False
    return True


def valid_json() -> Slide:
    """What JSON is, then what json.loads accepts and refuses."""
    return page("LEARN", VALID_CALLS_1, _json_card(),
                [heading(VALID_JSON_1), Text(JSON_WHAT, style=TEXT),
                 gap(), Text(JSON_WHY, style=SOFT), gap(),
                 *_json_groups(JSON_EXAMPLES)])


def _json_card() -> Card:
    """The 6 kinds of value."""
    kinds = Table.grid(padding=(0, 2))
    for kind, example in [("string", '"hi"'), ("number", "2.0"),
                          ("boolean", "true"), ("null", "null"),
                          ("list", "[1, 2]"), ("object", JSON_CARD_4)]:
        kinds.add_row(Text(kind, style=GREY), Text(example, style=TEXT))
    #  the 2 characters with a job inside a string, and the escapes
    marks = Table.grid(padding=(0, 2))
    for mark, job in [('"', JSON_CARD_5), ("\\", JSON_CARD_6),
                      ('\\"', JSON_CARD_7), ("\\\\", JSON_CARD_8),
                      ("\\n", JSON_CARD_9)]:
        marks.add_row(Text(mark, style=TEXT), Text(job, style=SOFT))
    body: list[RenderableType] = [
        Align.center(kinds), Text(""),
        Text(JSON_CARD_3, style=GREY, justify="center"),
        Align.center(marks)]
    return card(JSON_CARD_1, "6", JSON_CARD_2, body)


def _json_groups(shown: Sequence[tuple[str, str]]) -> list[RenderableType]:
    """The allowed group, then the refused group."""
    allowed = [e for e in shown if json_ok(e[0])]
    refused = [e for e in shown if not json_ok(e[0])]
    return [heading(JSON_GROUPS_1, JSON_GROUPS_2),
            _json_group(allowed, True), gap(),
            heading(JSON_GROUPS_3, JSON_GROUPS_4),
            _json_group(refused, False)]


def _json_group(examples: list[tuple[str, str]], ok: bool) -> Table:
    """One line per example: mark, the JSON, why."""
    rows = Table.grid(padding=(0, 1))
    rows.add_column(no_wrap=True)
    rows.add_column(no_wrap=True, min_width=26)
    rows.add_column()
    for text, why in examples:
        rows.add_row(Text("✓" if ok else "✘", style=OK if ok else BAD),
                     Text(text, style=TEXT if ok else SOFT),
                     Text(why, style=GREY))
    return rows


def constrained() -> Slide:
    """What constrained decoding is, in simple words."""
    top = [heading(CONSTRAINED_1.lower(), CONSTRAINED_2),
           Text(CONSTRAINED_3, style=TEXT),
           gap(), heading(CONSTRAINED_4)]
    pieces = [Text.assemble((f"{name:<10}", PY), (what, SOFT))
              for name, what in CONSTRAINED_STEPS]
    end = [gap(), Text(CONSTRAINED_5, style=GOLD)]
    return page("LEARN", CONSTRAINED_1, _constrained_card(),
                [*top, *pieces, *end])


def _constrained_card() -> Card:
    """A curiosity: the format with and without rules."""
    return card(CONSTRAINED_CARD_1, "100%", CONSTRAINED_CARD_2, [
        kv([(CONSTRAINED_CARD_3, CONSTRAINED_CARD_4),
            (CONSTRAINED_CARD_5, CONSTRAINED_CARD_6)]),
        Text(""),
        kv([(CONSTRAINED_CARD_7, Text("100%", style=GOLD)),
            (CONSTRAINED_CARD_8, Text(CONSTRAINED_CARD_9, style=BAD))]),
        Text(""),
        Text(CONSTRAINED_CARD_10, style=SOFT)])


def prompting() -> Slide:
    """Each model's best prompt, and how one letter changes the answer."""
    return page("LEARN", PROMPTING_1, _prompting_card(),
                [heading(PROMPTING_2), Text(PROMPTING_3, style=TEXT), gap(),
                 heading(PROMPTING_4, PROMPTING_5), _prompts_kept(), gap(),
                 heading(PROMPTING_6, PROMPTING_7), _eggs(), gap(),
                 Text(PROMPTING_8, style=GOLD)])


def _prompts_kept() -> Table:
    """One row per model: the prompt it gets, what the tests said."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(no_wrap=True, style=MODEL)
    grid.add_column(no_wrap=True, style=PY)
    grid.add_column(style=SOFT)
    for model, prompt, why in PROMPTS_KEPT:
        grid.add_row(model, prompt, why)
    return grid


def _eggs() -> Table:
    """The egg prompt: one letter or one number, another function."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(no_wrap=True, style=SOFT)
    grid.add_column(no_wrap=True)
    for prompt, pick, ok in EGGS:
        grid.add_row(prompt, Text(pick, style=OK if ok else BAD))
    return grid


def _prompting_card() -> Card:
    """One letter, and what else the prompts taught."""
    return card(PROMPTING_CARD_1, "1", PROMPTING_CARD_2, [
        Text(PROMPTING_CARD_3, style=SOFT),
        Text(""),
        Text(PROMPTING_CARD_4, style=SOFT),
        Text(PROMPTING_CARD_5, style=SOFT)])


def research() -> Slide:
    """The ideas measured: what worked, what didn't."""
    return page("LEARN", RESEARCH_1, _research_card(),
                [Text(RESEARCH_2, style=TEXT), gap(), heading(RESEARCH_4),
                 *_phases(WORKED), gap(), heading(RESEARCH_6),
                 *_phases(FAILED)])


def _phases(groups: Sequence[tuple[str, Sequence[tuple[str, str, str]]]]
            ) -> list[Text]:
    """Each phase's name, then its ideas, one line each."""
    lines: list[Text] = []
    for phase, ideas in groups:
        lines.append(Text(phase, style=DIM))
        lines.extend(_idea(*idea) for idea in ideas)
    return lines


def _idea(name: str, what: str, result: str) -> Text:
    """One measured idea: name, what it does, what it changed."""
    style = {"speed": GOLD, "accuracy": OK}.get(result, BAD)
    return Text.assemble((f"  {name:<17}", PY), (f"{what:<48}", SOFT),
                         (result, style))


def _research_card() -> Card:
    """The research, in numbers and rules."""
    body: list[RenderableType] = [
        Text(RESEARCH_CARD_3, style=SOFT),
        Text(RESEARCH_CARD_4, style=SOFT),
        Text(RESEARCH_CARD_5, style=SOFT),
        Text(""),
        Text(RESEARCH_CARD_6, style=GREY)]
    return card(RESEARCH_CARD_1, "38", RESEARCH_CARD_2, body)
