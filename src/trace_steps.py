"""What the decoder adds to the trace, in the order a prompt goes."""

import time

import numpy as np

from .constraints import Rule
from .llm_cache import LLMCache
from .errors import FailedCall
from .schema import FunctionCall, FunctionCatalog, Prompt
from .trace import RECORDER, MaskTrace, Step


def trace_prompt(
    cache: LLMCache, prompt: Prompt, parts: list[tuple[str, str]], text: str
) -> None:
    """Trace a new prompt: its parts and every token (id, text)."""
    if RECORDER.run is None:
        return
    ids = cache.encode(text)
    #  decode() drops special tokens: their text comes from the cache
    tokens = [(token_id, cache.special.get(token_id)
               or cache.llm.decode([token_id])) for token_id in ids]
    RECORDER.begin_prompt(prompt.prompt, parts, tokens)


def trace_options(
    cache: LLMCache, options: list[str], option_tokens: dict[str, list[int]]
) -> None:
    """Trace the options as tokens, and the start they all share.

    Args:
        cache: the loaded model and its token table.
        options: the texts the model may pick from.
        option_tokens: the extra tokens of each option.
    """
    if RECORDER.run is None:
        return
    first = options[0]
    added = "".join(cache.table[token] for token in option_tokens[first])
    shared = first[:len(first) - len(added)]
    pieces: dict[str, list[str]] = {}
    for option in options:
        tokens = [cache.table[token] for token in option_tokens[option]]
        if shared:
            tokens = [shared] + tokens
        pieces[option] = tokens
    RECORDER.set_options(pieces)
    if shared:
        RECORDER.add_step(Step(by="python", text=shared))


def trace_choose_step(
    cache: LLMCache, allowed: set[int], scores: np.ndarray, best: int,
    began: float
) -> None:
    """Trace one model call: the winner and each option's next token.

    Args:
        cache: the loaded model and its token table.
        allowed: the tokens the model could pick.
        scores: the model's score for every token.
        best: the token picked.
        began: when the step started, in seconds.
    """
    if RECORDER.run is None:
        return
    ranked = sorted(allowed, key=lambda token: scores[token], reverse=True)
    #  the best tokens of the whole vocabulary, before the mask
    favourites = _best_ids(scores, 20)
    unmasked = [(cache.table[int(t)], round(float(scores[t]), 2))
                for t in favourites if cache.table[int(t)]][:5]
    RECORDER.add_step(Step(
        by="model", text=cache.table[best],
        best_score=round(float(scores[best]), 2),
        ranking=[(cache.table[t], round(float(scores[t]), 2))
                 for t in ranked[:5]],
        ranking_unmasked=unmasked,
        seconds=round(time.perf_counter() - began, 3)))


def _best_ids(scores: np.ndarray, count: int) -> np.ndarray:
    """The ids of the highest scores, best first, without a full sort."""
    #  argpartition finds the top ones in any order; only they get sorted
    best = np.argpartition(scores, -count)[-count:]
    return best[np.argsort(scores[best])[::-1]]


def trace_last_tokens(cache: LLMCache, rest: list[int]) -> None:
    """Trace the winner's last tokens: one option left, no call."""
    if rest:
        RECORDER.add_step(Step(by="python",
                               text="".join(cache.table[t] for t in rest)))


def trace_chosen(name: str, shortlist: FunctionCatalog) -> None:
    """Trace the chosen function and the shortlist of the values prompt."""
    current = RECORDER.current()
    if current is not None:
        current.chosen = name
        current.shortlist = shortlist.names


def trace_values_prompt(cache: LLMCache, text: str) -> None:
    """Trace the length of the shorter values prompt."""
    current = RECORDER.current()
    if current is not None:
        current.values_prompt_tokens = len(cache.encode(text))


def trace_fill(
    cache: LLMCache, rule: Rule,
    scored: tuple[np.ndarray, np.ndarray, str],
    picked: tuple[int, set[int], bool, str], began: float
) -> None:
    """Trace one model token: top 3, the bonus, the mask, the time.

    Args:
        cache: the loaded model and its token table.
        rule: what kind of value is being written.
        scored: the scores, the allowed tokens, and the mask key.
        picked: the token picked, the bonus tokens, if it ends the value,
            and the part kept.
        began: when the step started, in seconds.
    """
    if RECORDER.run is None:
        return
    scores, allowed, shape = scored
    best_id, pushed, closes, kept = picked
    mask = f"{type(rule).__name__} {shape!r}"
    _trace_mask(cache, mask, allowed)
    best3 = _best_ids(scores, 3)
    own = None
    if pushed:
        #  the model's own favourite: the best allowed token with no bonus
        own_scores = scores.copy()
        own_scores[list(pushed)] -= RECORDER.run.request_bias
        own_id = int(np.argmax(own_scores))
        if own_id != best_id:
            own = (cache.table[own_id], round(float(own_scores[own_id]), 2))
    best_token = cache.table[best_id]
    RECORDER.add_step(Step(
        by="model", text=best_token,
        best_score=round(float(scores[best_id]), 2),
        ranking=[(cache.table[int(i)], round(float(scores[i]), 2))
                 for i in best3],
        bonus=best_id in pushed, without_bonus=own, closes=closes,
        kept=kept,
        mask=mask, allowed_count=int(allowed.sum()),
        seconds=round(time.perf_counter() - began, 3)))


def _trace_mask(cache: LLMCache, mask: str, allowed: np.ndarray) -> None:
    """Trace a mask the first time it is used: its size, a few tokens."""
    run = RECORDER.run
    if run is None or mask in run.masks:
        return
    sample = [cache.table[int(i)] for i in np.flatnonzero(allowed)[:12]]
    run.masks[mask] = MaskTrace(allowed=int(allowed.sum()), sample=sample)


def trace_value(value: str) -> None:
    """Trace the JSON text a value ended with."""
    current = RECORDER.current()
    if current is not None and current.values:
        current.values[-1].json_text = value


def trace_end(result: FunctionCall | FailedCall, began: float) -> None:
    """Trace how the prompt ended: its answer or its error, and time.

    Args:
        result: the finished call, or why it failed.
        began: when the prompt started, in seconds.
    """
    current = RECORDER.current()
    if current is None:
        return
    current.seconds = round(time.perf_counter() - began, 2)
    if isinstance(result, FailedCall):
        current.error = result.error
    else:
        current.answer = result.model_dump()
