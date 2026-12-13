"""What the model may write next: value rules, and masks (allowed tokens)."""

import codecs

import numpy as np
from pydantic import BaseModel, ConfigDict

DIGITS = "0123456789"

#  how a text value starts
OPEN = ' "'


class Number(BaseModel):
    """A number, whole or decimal, written after '"key":' and a space.

    Attributes:
        max_tokens: most tokens one number may take.
    """

    integer: bool
    max_tokens: int = 20

    def can_become_number(self, number: str) -> bool:
        """True if more digits could still make it a valid number."""
        if number.startswith("-"):
            number = number[1:]
        if not number:
            return True
        whole, dot, fraction = number.partition(".")
        if not whole or not all(char in DIGITS for char in whole):
            return False
        if dot:
            if self.integer:
                return False
            if not all(char in DIGITS for char in fraction):
                return False
        return True

    def is_complete_number(self, number: str) -> bool:
        """True if it is already a valid number: "4" yes, "4." not yet."""
        #  nothing written yet, or only the sign
        if number in ("", "-"):
            return False
        #  "4." still needs its fraction
        if number.endswith("."):
            return False
        if not self.can_become_number(number):
            return False
        return True

    def continues(self, written: str, token: str) -> bool:
        """True if adding this token keeps a valid number going."""
        whole = written + token
        #  the value must start with the space after ':'
        if not whole.startswith(" "):
            return False
        if not self.can_become_number(whole[1:]):
            return False
        return True

    def closes(self, written: str, token: str) -> bool:
        """True if this token ends a finished number, with ',' or '}'.

        Args:
            written: the value written so far.
            token: the token to try next.
        Returns:
            True if the number is done and the token ends it.
        """
        if not written.startswith(" "):
            return False
        if not self.is_complete_number(written[1:]):
            return False
        #  after a number, JSON goes on with ',' or ends with '}'
        if not token.startswith((",", "}")):
            return False
        return True

    def kept(self, written: str, token: str) -> str:
        """The closing token (',' or '}') is JSON, not part of the value."""
        return ""

    def shape(self, written: str) -> str:
        """The mask depends on the shape, not the digits: " 265" -> " 9"."""
        shape = ""
        for char in written:
            mark = "9" if char in DIGITS else char
            #  a run of digits is one "9": " 26" and " 345" share a mask
            if not (mark == "9" and shape.endswith("9")):
                shape += mark
        return shape

    def drop_leading_zeros(self, written: str) -> str:
        """Remove the zeros JSON forbids at the start: " 05" -> " 5"."""
        number = written[1:]
        sign = "-" if number.startswith("-") else ""
        whole, dot, fraction = number.removeprefix("-").partition(".")
        whole = whole.lstrip("0") or "0"
        return " " + sign + whole + dot + fraction

    def add_decimal(self, written: str) -> str:
        """A "number" value always shows a decimal point: " 2" -> " 2.0"."""
        if self.integer or "." in written:
            return written
        return written + ".0"


class String(BaseModel):
    """A text value in quotes; the model writes the opening ' "' too.

    Attributes:
        after: what follows the closing quote, ',' (more values) or '}}' (end).
        max_tokens: most tokens one text value may take.
    """

    after: str
    max_tokens: int = 40

    def continues(self, written: str, token: str) -> bool:
        """True if the token keeps writing inside the quotes.

        Args:
            written: the value written so far.
            token: the token to try next.
        Returns:
            True if the text goes on inside the quotes with this token.
        """
        piece = self._piece(written, token)
        if piece is None:
            #  not opened yet: the token may only spell the opening
            return OPEN.startswith(written + token)
        text, close = piece
        #  it must not close the quotes, nor break a character
        return close < 0 and _bytes_state(
            pending(_content(written)) + text) != "bad"

    def closes(self, written: str, token: str) -> bool:
        """True if the token closes the quotes, anywhere in the token.

        Args:
            written: the value written so far.
            token: the token to try next.
        Returns:
            True if the token closes the quotes in a valid way.
        """
        piece = self._piece(written, token)
        if piece is None:
            return False
        text, close = piece
        if close < 0:
            return False
        #  the last character must be complete before the quote closes
        if _bytes_state(pending(_content(written)) + text[:close]) != "ok":
            return False
        #  never close after text + space: ' "' looks like a quote inside
        if _edge(_content(written) + text[:close]) == "a ":
            return False
        #  what follows the quote must be what comes next: ',' or '}}'
        return _fits(text[close:], '"' + self.after)

    def kept(self, written: str, token: str) -> str:
        """The part of a closing token that is still text of the value."""
        piece = self._piece(written, token)
        if piece is None:
            return ""
        text, close = piece
        #  ')",' keeps ')'; the opening part of ' "",' keeps ' "'
        return token[:len(token) - len(text) + close]

    def shape(self, written: str) -> str:
        """Which mask: not opened, after a backslash, mid-character, edge."""
        if len(written) < len(OPEN):
            return written
        content = _content(written)
        if _ends_escaped(content):
            return "\\"
        #  mid-character: the bytes still missing decide the mask
        missing = pending(content)
        if missing:
            return OPEN + missing
        #  otherwise only the ending matters: nothing, text, or text + space
        return OPEN + _edge(content)

    def inside(self, written: str, glued: bool = True) -> str:
        """The text between the quotes, without the stray first space.

        Args:
            written: the value written so far.
            glued: True to drop the space the model often puts first.
                Defaults to True.
        Returns:
            the text between the quotes, ready to put in JSON.
        """
        content = _content(written)
        #  ' " *' -> '*': the model often puts a space before the text;
        #  a value made only of spaces keeps them all
        if glued and _edge(content):
            content = content.removeprefix(" ")
        text = content
        #  stand-ins back to real characters (an unfinished one is dropped)
        text = text.encode("utf-8", "surrogateescape").decode(
            "utf-8", "ignore")
        return _literal_backslashes(text)

    def _piece(
        self, written: str, token: str
    ) -> tuple[str, int] | None:
        """Token text inside, where the quote closes (-1: no); None: bad."""
        whole = written + token
        if len(whole) < len(OPEN) or not whole.startswith(OPEN):
            return None
        text = whole[max(len(OPEN), len(written)):]
        escaped = _ends_escaped(_content(written))
        for index, char in enumerate(text):
            if escaped:
                #  \d or \U are not JSON escapes: inside() writes the \ twice
                escaped = False
                if ord(char) < 32:
                    return None
            elif char == "\\":
                escaped = True
            elif char == '"':
                return text, index
            #  a real line break or tab inside quotes is invalid JSON
            elif ord(char) < 32:
                return None
        return text, -1


def _content(written: str) -> str:
    """What the model wrote after the opening ' "'."""
    return written[len(OPEN):]


def _edge(content: str) -> str:
    """How the value ends: '' nothing yet, 'a' text, 'a ' text + space."""
    #  'a' stands for any text, as '9' for any digits in a Number shape
    if not content.strip():
        return ""
    return "a " if content.endswith(" ") else "a"


def _bytes_state(text: str) -> str:
    """'ok', 'pending' (a character half written) or 'bad' (broken bytes)."""
    #  stand-ins back to their exact bytes (surrogateescape)
    raw = text.encode("utf-8", "surrogateescape")
    try:
        raw.decode("utf-8")
        return "ok"
    except UnicodeDecodeError:
        pass
    try:
        #  this decoder accepts an unfinished last character
        codecs.getincrementaldecoder("utf-8")().decode(raw, final=False)
        return "pending"
    except UnicodeDecodeError:
        return "bad"


def pending(text: str) -> str:
    """The bytes of a half-written last character, as stand-ins, or ''."""
    raw = text.encode("utf-8", "surrogateescape")
    decoder = codecs.getincrementaldecoder("utf-8")()
    try:
        decoder.decode(raw, final=False)
    except UnicodeDecodeError:
        return ""
    waiting: bytes = decoder.getstate()[0]
    return waiting.decode("utf-8", "surrogateescape")


def _fits(rest: str, expected: str) -> bool:
    """True if what follows the quote in the token is what comes next."""
    #  whitespace is free in JSON: '",\n' fits '",'
    mine = "".join(rest.split())
    theirs = "".join(expected.split())
    return mine.startswith(theirs) or theirs.startswith(mine)


#  letters a backslash may escape in JSON (\u is left as written)
ESCAPES = '"\\/bfnrt'


def _literal_backslashes(text: str) -> str:
    r"""A backslash before a normal letter is a real one: \d -> \\d."""
    #  the model means the characters (regex \d, path C:\Users),
    #  JSON needs that backslash written twice
    out = []
    index = 0
    while index < len(text):
        char = text[index]
        follow = text[index + 1:index + 2]
        if char != "\\" or not follow:
            #  a lone last backslash: the next token says what it is
            out.append(char)
            index += 1
        elif follow in ESCAPES:
            out.append(char + follow)
            index += 2
        else:
            out.append("\\\\")
            index += 1
    return "".join(out)


def _ends_escaped(text: str) -> bool:
    """True if text ends with a backslash still waiting for its letter."""
    #  \\ is one written backslash: an odd count leaves one waiting
    run = len(text) - len(text.rstrip("\\"))
    return run % 2 == 1


#  a value's rule: a number or a text
Rule = Number | String


class Masks(BaseModel):
    """Which tokens each rule allows, per shape: built once, then reused.

    Attributes:
        masked_table[(rule, shape)]: one True/False per token.
        model_config: lets pydantic store numpy arrays it cannot check.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    table: list[str]
    masked_table: dict[tuple[str, str], np.ndarray] = {}

    def allowed(
        self, rule: Rule, written: str
    ) -> tuple[np.ndarray, str]:
        """The allowed tokens for this rule and text, and the situation.

        Args:
            rule: what kind of value is being written.
            written: the value written so far.
        Returns:
            one True or False per token, and the shape used as the key.
        """
        #  a pydantic object can't be a dict key, so we key on its text:
        #  "Number(integer=True, max_tokens=20)"
        rule_text = repr(rule)
        #  " 265" -> " 9": numbers of the same shape share a mask
        shape = rule.shape(written)
        rule_shape = (rule_text, shape)
        #  first time this rule meets this shape: build the mask once
        if rule_shape not in self.masked_table:
            self.masked_table[rule_shape] = self._build_mask(rule, written)
        return self.masked_table[rule_shape], shape

    def _build_mask(self, rule: Rule, written: str) -> np.ndarray:
        """Check every token against the rule: True if it may come next."""
        allowed = []
        for token in self.table:
            if not token:
                allowed.append(False)
            else:
                allowed.append(
                    rule.continues(written, token)
                    or rule.closes(written, token)
                )
        return np.array(allowed, dtype=bool)
