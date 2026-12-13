"""The slide engine: what a slide is, the 3 shapes, and the app."""

import json
from collections.abc import Callable, Sequence
from typing import Any

from pydantic import BaseModel, ConfigDict
from rich.align import Align
from rich.cells import cell_len
from rich.console import RenderableType
from rich.padding import PaddingDimensions
from rich.table import Table
from rich.text import Text
from textual import events
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.timer import Timer
from textual.widgets import Footer, Static

#  the house colours
PY = "bold white"
MODEL = "bold yellow"
BLUE = "#5fafff"
OK = "bold #00d75f"
BAD = "bold red"
FLAG = "bold #ff8700"
GREY = "#808080"
SOFT = "#b2b2b2"
DIM = "#585858"
TEXT = "white"
CHIP_A = "#3a3a3a"
CHIP_B = "#4e4e4e"
BAND = "#303030"
LIT = "#6c6c6c"
TRACK = "#262626"
GOLD = "bold #d7af00"
VIOLET = "#5f00d7"
TONES = {"py": PY, "model": MODEL, "blue": "bold " + BLUE, "bad": BAD}

#  the smallest terminal the slides fit in (columns, rows)
MIN_SIZE = (100, 30)

#  blank lines between two paragraphs of the stage
GAP = 2


#  ─── what a slide is made of ───────────────────────────────────────

class Card(BaseModel):
    """What the right-hand box shows: label, big digits, unit, details."""

    model_config = ConfigDict(arbitrary_types_allowed=True)
    label: str = ""
    big: str = ""
    unit: str = ""
    body: list[RenderableType] = []
    tone: str = "py"


def card(label: str = "", big: str = "", unit: str = "",
         body: Sequence[RenderableType] = (), tone: str = "py") -> Card:
    """A card from its parts in order (shorter than naming each)."""
    return Card(label=label, big=big, unit=unit, body=list(body), tone=tone)


class Picture(BaseModel):
    """One picture of the stage and the box, held for `delay` seconds.

    Attributes:
        make: draws stage and card only when shown (a slide with many steps).
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)
    stage: RenderableType = ""
    card: Card = Card()
    delay: float = 0.4
    make: Callable[[], tuple[RenderableType, Card]] | None = None

    def drawn(self) -> tuple[RenderableType, Card]:
        """The stage and the card, drawn now if they wait for it."""
        if self.make is not None:
            return self.make()
        return self.stage, self.card


class Slide(BaseModel):
    """A slide: the pictures it plays, then the ones up/down browses."""

    model_config = ConfigDict(arbitrary_types_allowed=True)
    title: str
    act: str
    steps: list[Picture]
    items: list[Picture] = []
    status: str = ""
    place: str = ""
    model: str = ""
    middle: bool = False
    flush: bool = False


#  a tree: steps, each with its parts, each part with its sub-parts
Branch = tuple[str, list[str]]
Tree = list[tuple[str, list[Branch]]]
#  turns the pieces shown so far into the stage's middle parts
Draw = Callable[[Sequence[Any]], list[RenderableType]]


#  ─── the 3 shapes: reveal, table (a stream builds its own steps) ───

def reveal(act: str, title: str, card: Card,
           top: Sequence[RenderableType], pieces: Sequence[Any],
           draw: Draw | None = None,
           bottom: Sequence[RenderableType] = (),
           end: Sequence[RenderableType] = (),
           delay: float = 0.4, start: int = 0) -> Slide:
    """A fixed top, then one more piece per step; the same box.

    Args:
        act: the act the slide belongs to.
        title: the slide's title.
        card: the box shown the whole time.
        top: the lines that never change.
        pieces: the pieces added one per step.
        draw: how to draw the pieces, or None to show them as they are.
            Defaults to None, so they show as they are.
        bottom: the lines under the pieces, while they come.
            Defaults to no lines.
        end: the lines shown once at the end, in place of bottom.
            Defaults to no lines.
        delay: how long each step lasts, in seconds. Defaults to 0.4 seconds.
        start: how many pieces the first step already shows. Defaults to 0.
    """
    shown = draw or list
    steps = []
    for count in range(start, len(pieces) + 1):
        stage = stack([*top, *shown(pieces[:count]), *bottom])
        steps.append(Picture(stage=stage, card=card, delay=delay))
    if end:
        stage = stack([*top, *shown(pieces), *end])
        steps.append(Picture(stage=stage, card=card, delay=delay))
    return Slide(title=title, act=act, steps=steps)


def page(act: str, title: str, card: Card,
         parts: Sequence[RenderableType],
         items: Sequence[Picture] = ()) -> Slide:
    """A slide that does not move: its parts at once, then the items."""
    first = Picture(stage=stack(parts), card=card, delay=0.1)
    return Slide(title=title, act=act, steps=[first], items=list(items))


def still(title: str, act: str, stage: RenderableType, card: Card) -> Slide:
    """A title card: one picture, centred, that does not move."""
    return Slide(title=title, act=act, middle=True,
                 steps=[Picture(stage=stage, card=card, delay=0.1)])


def title_card(name: str, act: str, title: Sequence[str], story: str,
               steps: Tree, extra: Sequence[RenderableType] = ()) -> Slide:
    """An act's title card: block letters, its line, its steps in the box."""
    parts: list[RenderableType] = [Align.center(art_line(row))
                                   for row in title]
    parts += [Text(""), Text(""), Align.center(Text(story, style=TEXT)),
              *extra]
    return still(name, act, stack(parts), card(body=[tree(steps)]))


def table(title: str, act: str, size: int,
          stage: Callable[[int, int], RenderableType],
          row_card: Callable[[int], Card], end_card: Card | None = None,
          delay: float = 0.4, rows: int | None = None,
          grow_card: Callable[[int], Card] | None = None) -> Slide:
    """Build a table slide that grows a part per step; up/down lights a row.

    Args:
        title: the slide's title.
        act: the act the slide belongs to.
        size: how many parts the table grows to.
        stage: draws the table from how many parts and the lit row.
        row_card: makes the box of one row.
        end_card: the box shown once the table is full, or None.
            Defaults to None.
        delay: how long each step lasts, in seconds. Defaults to 0.4 seconds.
        rows: how many rows up/down walks (one per part by default, 0 for
            none). Defaults to None.
        grow_card: the box while a part appears (that row's box by default).
            Defaults to None.
    """
    grown = grow_card or row_card
    steps = [Picture(stage=stage(count, -1), card=grown(count - 1),
                     delay=delay) for count in range(1, size + 1)]
    if end_card is not None:
        steps.append(Picture(stage=stage(size, -1), card=end_card,
                             delay=0.2))
    walked = size if rows is None else rows
    items = [Picture(stage=stage(size, row), card=row_card(row))
             for row in range(walked)]
    return Slide(title=title, act=act, steps=steps, items=items)


#  ─── small drawing helpers ─────────────────────────────────────────

def stack(parts: Sequence[RenderableType], expand: bool = True) -> Table:
    """Stack renderables (expand=False keeps them as wide as the widest)."""
    #  rich: Table.grid is a table with no borders, for alignment only
    grid = Table.grid(expand=expand)
    grid.add_column()
    for part in parts:
        grid.add_row(part)
    return grid


def columns(padding: PaddingDimensions = (0, 1)) -> Table:
    """A table with grey column titles and no borders."""
    return Table(box=None, header_style=GREY, padding=padding,
                 show_edge=False)


def kv(rows: Sequence[tuple[str, str | Text]]) -> Table:
    """Grey labels on the left, values on the right."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(style=GREY, no_wrap=True)
    grid.add_column(justify="right")
    for label, value in rows:
        grid.add_row(label, value)
    return grid


def heading(title: str, note: str = "") -> Text:
    """A heading inside the stage: grey title, dim note."""
    line = Text(title, style=GREY)
    if note:
        line.append(f"   {note}", style=DIM)
    return line


def gap(lines: int = GAP) -> Text:
    """A paragraph break on the stage: blank lines."""
    return Text("\n" * (lines - 1))


def half_gap() -> Text:
    """A small break on the stage: one blank line, half a gap."""
    return Text("")


def band(lit: bool) -> str:
    """The lit row's background, else none."""
    return f"on {BAND}" if lit else ""


def bar(share: float, width: int, colour: str = BLUE) -> Text:
    """A bar on a dark track, with 1/8 cell precision.

    Args:
        share: how full the bar is, from 0 to 1.
        width: the bar's width, in cells.
        colour: the colour of the bar. Defaults to blue.
    Returns:
        the bar as text.
    """
    eighths = round(max(0.0, min(1.0, share)) * width * 8)
    if share > 0 and eighths == 0:
        eighths = 1
    full, part = divmod(eighths, 8)
    shown = "█" * full
    if part:
        shown += "▏▎▍▌▋▊▉"[part - 1]
    line = Text(shown, style=f"{colour} on {TRACK}")
    line.append(" " * (width - cell_len(shown)), style=f"on {TRACK}")
    return line


def plural(count: int, word: str) -> str:
    """A word with an s when the count is not 1."""
    return word if count == 1 else word + "s"


def center(text: str, width: int) -> str:
    """Text centred in `width` cells (never cut)."""
    room = max(0, width - cell_len(text))
    return " " * (room // 2) + text + " " * (room - room // 2)


def lines_of(text: Text, width: int) -> int:
    """How many lines a text takes at this width."""
    return max(1, -(-cell_len(text.plain) // width))


def seconds_text(seconds: float) -> str:
    """Format seconds for the big digits (one decimal under 10, else whole)."""
    return f"{seconds:.1f}" if seconds < 10 else f"{seconds:.0f}"


def shorten(text: str, width: int, mark: str = "[...]") -> str:
    """Text cut to `width` cells, the cut marked."""
    if cell_len(text) <= width:
        return text
    return text[:max(0, width - len(mark))] + mark


def art_line(line: str) -> Text:
    """One art line: the █ letters gold, their shadow violet."""
    text = Text()
    for char in line:
        text.append(char, style=GOLD if char == "█" else VIOLET)
    return text


def tree(steps: Tree) -> Text:
    """Each step in white, its parts on ├ └ branches, sub-parts below."""
    out = Text()
    for step, parts in steps:
        if out:
            out.append("\n")
        out.append(step + "\n", style=PY)
        for index, (part, subs) in enumerate(parts):
            last = index == len(parts) - 1
            out.append("└ " if last else "├ ", style=DIM)
            out.append(part + "\n", style=TEXT)
            for number, sub in enumerate(subs):
                #  under the last part there is no │ to continue
                out.append("  " if last else "│ ", style=DIM)
                out.append("└ " if number == len(subs) - 1 else "├ ",
                           style=DIM)
                out.append(sub + "\n", style=SOFT)
    return out


def centred(lines: Sequence[RenderableType]) -> list[RenderableType]:
    """Each line centred on its own."""
    return [Align.center(line) for line in lines]


def spaced(shown: Sequence[RenderableType]) -> list[RenderableType]:
    """Join pieces with an empty line between each two."""
    parts: list[RenderableType] = []
    for line in shown:
        if parts:
            parts.append(Text(""))
        parts.append(line)
    return parts


def pad(lines: Sequence[RenderableType],
        rows: int) -> list[RenderableType]:
    """Empty lines added at the end: every state keeps the same height."""
    return [*lines, *[Text("")] * (rows - len(lines))]


def q(text: str) -> str:
    """A string in JSON double quotes (the show's one quoting style)."""
    return json.dumps(text, ensure_ascii=False)


def shown_piece(piece: str) -> str:
    """How a token is drawn: visible space and new line, ◌ for none."""
    return piece.replace(" ", "␣").replace("\n", "↵") if piece else "◌"


def chips(pieces: Sequence[str], style: str = TEXT) -> Text:
    """Draw tokens as chips, in alternating shades with a 1-cell gap."""
    line = Text()
    for index, piece in enumerate(pieces):
        shade = CHIP_A if index % 2 == 0 else CHIP_B
        line.append(shown_piece(piece), style=f"{style} on {shade}")
        line.append(" ")
    return line


#  square block digits, 3 rows: corners are square, every digit 3 wide
SQUARE = {
    "0": ["█▀█", "█ █", "▀▀▀"], "1": ["▀█ ", " █ ", "▀▀▀"],
    "2": ["▀▀█", "█▀▀", "▀▀▀"], "3": ["▀▀█", " ▀█", "▀▀▀"],
    "4": ["█ █", "▀▀█", "  ▀"], "5": ["█▀▀", "▀▀█", "▀▀▀"],
    "6": ["█▀▀", "█▀█", "▀▀▀"], "7": ["▀▀█", "  █", "  ▀"],
    "8": ["█▀█", "█▀█", "▀▀▀"], "9": ["█▀█", "▀▀█", "▀▀▀"],
    ",": [" ", " ", "▜"], ".": [" ", " ", "▀"],
    "-": ["   ", "▀▀▀", "   "], " ": [" ", " ", " "],
    "M": ["█▄ ▄█", "█ ▀ █", "▀   ▀"], "+": [" ▄ ", "▀█▀", "   "],
}


def square(number: str, style: str) -> Text:
    """A number in the square font; other characters are skipped."""
    glyphs = [SQUARE[char] for char in number if char in SQUARE]
    rows = [" ".join(glyph[row] for glyph in glyphs) for row in range(3)]
    #  a % stays a normal character, beside the middle row
    if number.endswith("%"):
        rows = [rows[0] + "  ", rows[1] + " %", rows[2] + "  "]
    return Text("\n".join(rows), style=style)


#  ─── the app ───────────────────────────────────────────────────────

#  builds every slide for one model (its index in the compare)
Build = Callable[[int], list[Slide]]

CSS = f"""
Screen {{ background: ansi_default; }}
#progress {{ height: 3; border: double {VIOLET}; padding: 0 1; }}
#body {{ height: 1fr; }}
#stage {{ width: 1fr; height: 100%; border: double {VIOLET};
          padding: 1 2 0 2; border-title-align: left;
          scrollbar-size-vertical: 1; scrollbar-background: {TRACK};
          scrollbar-color: {VIOLET}; }}
#stage.flush {{ padding: 0 2; }}
#stage.center #stage-body {{ height: 1fr; content-align: center middle; }}
#stage-body {{ height: auto; }}
#too-small {{ display: none; height: 1fr; content-align: center middle; }}
Screen.small #too-small {{ display: block; }}
Screen.small #progress, Screen.small #body {{ display: none; }}
#box {{ width: 35%; min-width: 42; height: 100%; border: double {VIOLET};
        padding: 1 3; align-vertical: middle; overflow-y: auto;
        scrollbar-size-vertical: 1; scrollbar-background: {TRACK};
        scrollbar-color: {VIOLET}; }}
#box.numbered {{ align-vertical: top; padding: 2 3 0 3; }}
#box > * {{ width: 100%; text-align: center; }}
#card-label {{ color: {GREY}; margin-bottom: 1; }}
#card-unit {{ color: {GREY}; margin-top: 1; margin-bottom: 1; }}
Footer {{ background: ansi_default; }}
Footer .footer-key--key {{ background: ansi_default; color: ansi_white;
                           text-style: bold; }}
Footer .footer-key--description {{ color: {GREY}; }}
"""


#  textual requires an App subclass: the one class that is not pydantic
class Show(App[None]):
    """Progress bar on top, the stage and its side box, the keys below."""

    ENABLE_COMMAND_PALETTE = False
    ansi_color = True
    CSS = CSS
    BINDINGS = [
        Binding("enter,right", "next", "next", key_display="⏎ →"),
        Binding("left", "previous", "back", key_display="←"),
        Binding("down", "browse(1)", "browse", key_display="↑↓",
                priority=True),
        Binding("up", "browse(-1)", "browse", show=False, priority=True),
        Binding("f", "finish", "finish"),
        Binding("r", "jump", "results"),
        Binding("space", "pause", "pause", key_display="␣"),
        Binding("m", "next_model", "model"),
        Binding("q", "quit", "quit"),
    ]

    def __init__(self, build: Build, models: int = 1, model: int = 0,
                 speed: float = 1.0) -> None:
        """The slides of the first model, nothing playing yet."""
        super().__init__()
        self.build, self.models, self.model = build, models, model
        self.slides = build(model)
        self.speed = speed
        self.index = 0
        self.step = 0
        self.cursor = -1
        self.timer: Timer | None = None
        self.paused = False
        self.waiting = False

    def compose(self) -> ComposeResult:
        """The 4 zones, top to bottom."""
        yield Static(id="progress")
        with Horizontal(id="body"):
            with VerticalScroll(id="stage"):
                yield Static(id="stage-body")
            with Vertical(id="box"):
                yield Static(id="card-label")
                yield Static(id="card-big")
                yield Static(id="card-unit")
                yield Static(id="card-body")
        yield Static(f"make the terminal at least {MIN_SIZE[0]}×"
                     f"{MIN_SIZE[1]} (q quits)", id="too-small")
        yield Footer()

    def on_mount(self) -> None:
        """Start the first slide once the widgets exist."""
        self._enter(0)

    def on_resize(self, event: events.Resize) -> None:
        """Swap the slides for a notice when the terminal is too small."""
        small = (event.size.width < MIN_SIZE[0]
                 or event.size.height < MIN_SIZE[1])
        self.screen.set_class(small, "small")
        self.call_after_refresh(self._chrome)

    def check_action(self, action: str,
                     parameters: tuple[object, ...]) -> bool | None:
        """Offer f while a slide plays, r before the results, m for models."""
        slide = self.slides[self.index]
        if action == "finish":
            return self.playing
        if action == "jump":
            return 0 <= self._first("RESULTS") and slide.act == "DECODE"
        if action == "next_model":
            return self.models > 1 and bool(slide.model)
        return True

    @property
    def playing(self) -> bool:
        """Tell whether steps of this slide are still to come."""
        return self.step < len(self.slides[self.index].steps)

    def action_next(self) -> None:
        """Go to the next slide."""
        if self.index + 1 < len(self.slides):
            self._enter(self.index + 1)

    def action_previous(self) -> None:
        """Replay the previous slide from its start."""
        if self.index > 0:
            self._enter(self.index - 1)

    def action_browse(self, move: int) -> None:
        """Next picture now while playing; else move the cursor or scroll."""
        if self.playing:
            if not self.paused:
                self._advance()
            return
        items = self.slides[self.index].items
        if not items:
            self.query_one("#stage", VerticalScroll).scroll_relative(
                y=move, animate=False)
            return
        if self.cursor < 0:
            self.cursor = 0 if move > 0 else len(items) - 1
        else:
            self.cursor = max(0, min(len(items) - 1, self.cursor + move))
        self._draw(items[self.cursor])

    def action_finish(self) -> None:
        """Show this slide's last picture now."""
        self._enter(self.index, played=True)

    def action_jump(self) -> None:
        """Skip ahead to the first slide of the results."""
        self._enter(self._first("RESULTS"))

    def action_pause(self) -> None:
        """Hold or resume the animation."""
        self.paused = not self.paused
        if not self.paused and self.waiting:
            self.waiting = False
            self._advance()

    def action_next_model(self) -> None:
        """Show this slide, already played, with the next model's run."""
        self.model = (self.model + 1) % self.models
        self.slides = self.build(self.model)
        self._enter(min(self.index, len(self.slides) - 1), played=True)

    def _first(self, act: str) -> int:
        """The index of an act's first slide (-1: none)."""
        acts = [slide.act for slide in self.slides]
        return acts.index(act) if act in acts else -1

    def _enter(self, index: int, played: bool = False) -> None:
        """Play this slide from its start (played: show its last picture)."""
        if self.timer is not None:
            self.timer.stop()
        steps = self.slides[index].steps
        start = max(len(steps) - 1, 0) if played else 0
        self.index, self.step, self.cursor = index, start, -1
        self.waiting = False
        self.query_one("#stage", VerticalScroll).scroll_home(animate=False)
        self._advance()

    def _advance(self) -> None:
        """Show the next picture and schedule the one after."""
        if not self.query("#stage"):
            return
        if self.timer is not None:
            self.timer.stop()
        if self.paused:
            self.waiting = True
            return
        steps = self.slides[self.index].steps
        if not self.playing:
            return
        picture = steps[self.step]
        self.step += 1
        self._draw(picture)
        if self.playing:
            self.timer = self.set_timer(picture.delay * self.speed,
                                        self._advance)

    def _draw(self, picture: Picture) -> None:
        """Put a stage and a card on screen, then the frame around them."""
        stage, box = picture.drawn()
        self.query_one("#stage-body", Static).update(stage)
        self._fill_box(box)
        self._chrome()
        self.refresh_bindings()
        #  a list that plays keeps its newest line in view
        if self.playing and not self.slides[self.index].items:
            scroll = self.query_one("#stage", VerticalScroll)
            self.call_after_refresh(scroll.scroll_end, animate=False)

    def _fill_box(self, card: Card) -> None:
        """Fill the box: label, big digits, unit on fixed rows, then body."""
        numbered = bool(card.big)
        self.query_one("#box").set_class(numbered, "numbered")
        parts = [("#card-label", card.label), ("#card-unit", card.unit)]
        for name, text in parts:
            widget = self.query_one(name, Static)
            widget.update(text)
            widget.display = numbered or bool(text)
        big = self.query_one("#card-big", Static)
        big.update(square(card.big, TONES.get(card.tone, PY)))
        big.display = numbered
        self.query_one("#card-body", Static).update(
            Align.center(stack(card.body, expand=False)))

    def _chrome(self) -> None:
        """Redraw the progress bar and the titles on the borders."""
        if not self.query("#stage"):
            return
        slide = self.slides[self.index]
        top = self.query_one("#progress", Static)
        top.update(progress(slide.act, self.index, len(self.slides),
                            top.content_size.width or 96))
        stage = self.query_one("#stage", VerticalScroll)
        stage.border_title = border_title(slide, stage.size.width - 4)
        stage.set_class(slide.middle, "center")
        stage.set_class(slide.flush, "flush")
        named = slide.model if self.models > 1 and slide.model else ""
        self.query_one("#box", Vertical).border_title = (
            Text(f" {named} · m: next model ", style=PY) if named else "")


def progress(act: str, index: int, count: int, width: int) -> Text:
    """One download bar: the act, 0% on the first slide, 100% on the last."""
    #  one slide only: it is the last one, so the bar is full
    share = index / (count - 1) if count > 1 else 1.0
    label = Text(f"{act}  ", style=PY)
    percent = Text(f"  {share:.0%}".rjust(6), style=PY)
    room = max(1, width - label.cell_len - percent.cell_len)
    return Text.assemble(label, bar(share, room, VIOLET), percent)


def border_title(slide: Slide, width: int) -> Text:
    """The slide's title on the left, its status and place on the right.

    Args:
        slide: the slide shown.
        width: the width of the border, in cells.
    Returns:
        the title as text.
    """
    title = Text(f" {slide.title} ", style=PY)
    if slide.status:
        room = width - title.cell_len - len(slide.place) - 4
        right = f' "{shorten(slide.status, room)}"{slide.place}'
        title.append("═" * max(1, width - title.cell_len - len(right)),
                     style=VIOLET)
        title.append(right, style=PY)
    return title
