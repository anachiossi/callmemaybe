"""Writing one value: the model's tokens, one by one, under a rule."""

import json
import time

import numpy as np

from .errors import PromptError
from .constraints import OPEN, Masks, Number, Rule, String, pending
from .llm_cache import LLMCache
from .choose import choose
from .spans import continuations
from .heal import heal
from .limits import value_ceiling
from .trace import RECORDER, Step
from .trace_steps import trace_fill

# Added to a string token that goes on copying the request.
REQUEST_BIAS = 2.0


def parameter_value(
    cache: LLMCache, masks: Masks, text: str, param_type: str, prompt: str,
    after: str
) -> str:
    """Return the JSON text of one parameter value.

    Args:
        cache: the loaded model and its token table.
        masks: the saved lists of allowed tokens.
        text: the prompt and answer written so far.
        param_type: the type of the value (integer, number, boolean, string).
        prompt: the request, to copy words from.
        after: what comes after the value, ',' or '}}'.
    Returns:
        the value as JSON text.
    Raises:
        PromptError: the type is unknown or the value cannot be written.
    """
    if param_type in ("integer", "number"):
        rule = Number(integer=param_type == "integer")
        written = _fill(cache, masks, text, rule, prompt)
        number = rule.add_decimal(rule.drop_leading_zeros(written))
        if number != written:
            #  Python rewrites the number: 2 -> 2.0, 05 -> 5
            RECORDER.add_step(Step(by="python", text=number, mask="fix"))
        return number
    if param_type == "boolean":
        value, _ = choose(cache, text, [" true", " false"])
        return value
    if param_type == "string":
        value = _string_value(cache, masks, text, prompt, after)
        return OPEN + value + '"'
    raise PromptError(f"parameter type {param_type} is not supported")


def _fill(
    cache: LLMCache, masks: Masks, text: str, rule: Rule, prompt: str,
    request: tuple[str, str] | None = None
) -> str:
    """Let the model write one value that follows the rule, to its end."""
    steps = value_ceiling(cache, rule, prompt)
    written, closed = _fill_steps(cache, masks, text, rule, steps,
                                  request=request)
    if not closed:
        raise PromptError(
            f"value not closed after {steps} tokens: {written!r}"
        )
    return written


def _fill_steps(
    cache: LLMCache, masks: Masks, text: str, rule: Rule, steps: int,
    request: tuple[str, str] | None = None
) -> tuple[str, bool]:
    """Ask for up to `steps` tokens; return the text and if it ended."""
    written = ""
    #  cut the prompt into tokens once, then add each picked token as is
    token_ids = cache.encode(text)
    for _ in range(steps):
        allowed, shape = masks.allowed(rule, written)
        if not allowed.any():
            raise PromptError(f"no token can follow {written!r}")
        #  one score per token, in token id order, so scores[i], allowed[i]
        #  and cache.table[i] all mean token i
        began = time.perf_counter()
        logits = cache.llm.get_logits_from_input_ids(token_ids)
        scores = np.array(logits)
        pushed = _bias_request(cache, scores, written, request)
        #  ~ flips the mask (numpy's "not"): forbidden tokens get -inf
        scores[~allowed] = -np.inf
        _finish_character(scores, written, pushed)
        #  argmax gives the place of the top score, which is the token's id
        best_id = int(np.argmax(scores))
        best_token = cache.table[best_id]
        closes = rule.closes(written, best_token)
        #  Python writes the closing JSON
        kept = rule.kept(written, best_token) if closes else ""
        trace_fill(cache, rule, (scores, allowed, shape),
                   (best_id, pushed, closes, kept), began)
        if closes:
            return written + kept, True
        written += best_token
        token_ids.append(best_id)
    return written, False


def _bias_request(
    cache: LLMCache, scores: np.ndarray, written: str,
    request: tuple[str, str] | None
) -> set[int]:
    """Add REQUEST_BIAS to the tokens that copy the request; return them."""
    if request is None:
        return set()
    prompt, after = request
    pushed = _pushed_ids(cache, written, prompt, after)
    for token_id in pushed:
        scores[token_id] += REQUEST_BIAS
    return pushed


def _finish_character(
    scores: np.ndarray, written: str, pushed: set[int]
) -> None:
    """Half a character copied from the request: only its own bytes next."""
    if not pending(written) or not pushed:
        return
    ids = list(pushed)
    if not np.isfinite(scores[ids]).any():
        return
    kept = scores[ids]
    scores[:] = -np.inf
    scores[ids] = kept


def _pushed_ids(
    cache: LLMCache, written: str, prompt: str, after: str
) -> set[int]:
    """Return the tokens still copying the request (none before the value)."""
    inside = _value_text(String(after=after), written, prompt, after)
    #  compared in bytes, as the tokens are: half of a 🦖 copies too
    written_half = pending(written).encode("utf-8", "surrogateescape")
    #  the first token with text is the model's own choice, without bonus
    #  (half a character counts as text, so the rest of it gets the bonus)
    if not inside.strip() and not written_half:
        return set()
    ids: set[int] = set()
    for piece in _span_starts(cache, prompt, (inside, after), written_half):
        ids.update(cache.by_text.get(piece, []))
    return ids


def _span_starts(
    cache: LLMCache, prompt: str, value: tuple[str, str], written_half: bytes
) -> set[str]:
    """Every start of what could come next from the request."""
    inside, after = value
    starts: set[str] = set()
    for rest in continuations(prompt, inside, after):
        raw = rest.encode("utf-8")
        #  keep only the copies that go on from the half character written
        if not raw.startswith(written_half):
            continue
        #  past the longest token no start can be one token
        raw = raw[len(written_half):len(written_half) + cache.longest]
        for end in range(1, len(raw) + 1):
            starts.add(raw[:end].decode("utf-8", "surrogateescape"))
    return starts


def _string_value(
    cache: LLMCache, masks: Masks, text: str, prompt: str, after: str
) -> str:
    """The model writes the string, then Python heals if needed."""
    rule = String(after=after)
    written = _fill(cache, masks, text, rule, prompt, request=(prompt, after))
    return _healed(_value_text(rule, written, prompt, after), prompt)


def _value_text(rule: String, written: str, prompt: str, after: str) -> str:
    """The text inside the quotes, with a first space if the request has it."""
    text = rule.inside(written)
    whole = rule.inside(written, glued=False)
    #  "'   three'": a span starts with these spaces, so they are the value
    if whole != text and continuations(prompt, whole, after):
        return whole
    return text


def _healed(value: str, prompt: str) -> str:
    """The request's own text for a slip ('hi' for "hi"), traced."""
    try:
        text = json.loads('"' + value + '"')
    except json.JSONDecodeError:
        return value
    healed = json.dumps(heal(text, prompt), ensure_ascii=False)[1:-1]
    if healed != value:
        RECORDER.add_step(Step(by="python", text=healed, mask="heal"))
    return healed
