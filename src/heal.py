"""Healing: a slightly wrong copy of the request gets its exact words back."""

import json
import unicodedata

from .spans import spans

#  quote and dash characters that the category check below would miss,
#  because Unicode sorts them under another heading: ' ‚ „ and the minus −
QUOTES = "'‚„"
DASHES = "−"


def heal(value: str, prompt: str) -> str:
    """Replace the value with the request's own words, if they match.

    Args:
        value: the text the model wrote.
        prompt: the request.
    Returns:
        the request's matching words, or the value as it was.
    """
    pieces = spans(prompt)
    #  empty, or already copied exactly: nothing to fix
    if not value or value in pieces:
        return value
    simplified = simplify(value)
    found = {piece for piece in pieces if simplify(piece) == simplified}
    #  no match, or two pieces match: keep what the model wrote
    if len(found) != 1:
        return value
    return found.pop()


def simplify(text: str) -> str:
    """Erase the small differences: case, accents, quote style, spaces."""
    #  split 'é' into 'e' plus its accent, then throw the accent away
    split = unicodedata.normalize("NFKD", text)
    bare = "".join(c for c in split if not unicodedata.combining(c))
    plain = "".join(_mark(char) for char in bare).casefold()
    #  several spaces in a row become one; none at the start or end
    return " ".join(plain.split())


def _mark(char: str) -> str:
    """Turn every kind of quote into ", every dash into -."""
    #  Unicode labels each character with a 2-letter kind: "—" is "Pd"
    kind = unicodedata.category(char)
    #  Pi = opening quote (‘ “ «), Pf = closing quote (’ ” »)
    if char in QUOTES or kind in ("Pi", "Pf"):
        return '"'
    #  Pd = dash (‐ – —)
    if char in DASHES or kind == "Pd":
        return "-"
    #  Cc = invisible control character, like a line break: written the
    #  way it appears inside a request, as backslash + n
    if kind == "Cc":
        return json.dumps(char, ensure_ascii=False)[1:-1]
    return char
