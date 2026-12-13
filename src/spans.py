"""Spans of the request a string value may copy, written as JSON."""

import json
import re
from functools import lru_cache

#  a span may start or end inside these, at a word's edge
EDGE = "\"'.,?!:;()"


def continuations(prompt: str, written: str, after: str) -> list[str]:
    """What each span adds to the string written so far, closed as JSON."""
    found = []
    for option in _options(prompt, after):
        if option.startswith(written) and len(option) > len(written):
            found.append(option[len(written):])
    return found


#  asked again at every token of a value: built once per request
@lru_cache(maxsize=8)
def _options(prompt: str, after: str) -> tuple[str, ...]:
    """Every span as JSON writes it, closed, then what follows."""
    #  '"/home/user"' -> '/home/user",': JSON escapes, close, what follows
    return tuple(json.dumps(span, ensure_ascii=False)[1:] + after
                 for span in spans(prompt))


def spans(prompt: str) -> set[str]:
    """Every word-to-word span of the prompt."""
    starts, ends = _edges(prompt)
    found = set()
    for start in starts:
        for end in ends:
            if end > start:
                found.add(prompt[start:end])
    return found


def _edges(prompt: str) -> tuple[list[int], list[int]]:
    """Where a span may start and end: a word's edge, past any marks."""
    starts, ends = [], []
    for word in re.finditer(r"\S+", prompt):
        text = word.group()
        #  "'Hello" may start on the quote or after it; "3)'" end on the )
        lead = len(text) - len(text.lstrip(EDGE))
        tail = len(text) - len(text.rstrip(EDGE))
        starts += [word.start() + cut for cut in range(lead + 1)]
        ends += [word.end() - cut for cut in range(tail + 1)]
    return starts, ends
