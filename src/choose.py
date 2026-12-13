"""Let the model pick one option among fixed texts, token by token."""

import time

import numpy as np

from .llm_cache import LLMCache
from .trace_steps import (trace_choose_step, trace_last_tokens,
                          trace_options)


def choose(
    cache: LLMCache, text: str, options: list[str]
) -> tuple[str, list[str]]:
    """Let the model pick one option; also return all of them, best first.

    Args:
        cache: the loaded model and its token table.
        text: the prompt text written so far.
        options: the texts the model may pick from.
    Returns:
        the picked option, and all options sorted best first.
    """
    base, option_tokens = _split_option_tokens(cache, text, options)
    trace_options(cache, options, option_tokens)
    candidates = list(options)
    #  one option means no model call, so the file's order is the ranking
    ranking = list(options)
    chosen: list[int] = []
    while len(candidates) > 1:
        token_index = len(chosen)
        allowed = _next_tokens(candidates, option_tokens, token_index)
        if len(allowed) == 1:
            best = allowed.pop()
            #  only one token fits, so Python writes it, no model call
            trace_last_tokens(cache, [best])
        else:
            best, scores = _ask_model(cache, base + chosen, allowed)
            #  the first call scores every option, so it ranks them all
            if token_index == 0:
                ranking = _rank_options(options, option_tokens, scores)
        chosen.append(best)
        candidates = _matching_options(
            candidates, option_tokens, token_index, best
        )
    trace_last_tokens(cache, option_tokens[candidates[0]][len(chosen):])
    return candidates[0], ranking


def _split_option_tokens(
    cache: LLMCache, text: str, options: list[str]
) -> tuple[list[int], dict[str, list[int]]]:
    """Cut the tokens in two: the start all options share, what each adds."""
    all_ids = [cache.encode(text + option) for option in options]
    start = _shared_start(all_ids)
    base = all_ids[0][:start]
    #  zip pairs each option with its ids (same order)
    option_tokens = {
        option: ids[start:] for option, ids in zip(options, all_ids)
    }
    return base, option_tokens


def _shared_start(all_ids: list[list[int]]) -> int:
    """Return how many ids every list has in common at the start."""
    shortest = min(len(ids) for ids in all_ids)
    count = 0
    while count < shortest and all(
        ids[count] == all_ids[0][count] for ids in all_ids
    ):
        count += 1
    return count


def _next_tokens(
    candidates: list[str], option_tokens: dict[str, list[int]],
    token_index: int
) -> set[int]:
    """Return the tokens the options still in play can have at this place."""
    next_ids = set()
    for candidate in candidates:
        ids = option_tokens[candidate]
        #  a shorter option has no token here
        if len(ids) > token_index:
            next_ids.add(ids[token_index])
    return next_ids


def _ask_model(
    cache: LLMCache, ids: list[int], allowed: set[int]
) -> tuple[int, np.ndarray]:
    """One model call: the best allowed token, and every score."""
    began = time.perf_counter()
    #  one array, made once: the choice, the ranking and the trace use it
    scores = np.array(cache.llm.get_logits_from_input_ids(ids))
    best = max(allowed, key=lambda token: scores[token])
    trace_choose_step(cache, allowed, scores, best, began)
    return best, scores


def _rank_options(
    options: list[str], option_tokens: dict[str, list[int]],
    scores: np.ndarray
) -> list[str]:
    """Sort the options by the score of their first token, best first."""
    return sorted(
        options,
        key=lambda option: scores[option_tokens[option][0]],
        reverse=True,
    )


def _matching_options(
    candidates: list[str], option_tokens: dict[str, list[int]],
    token_index: int, best: int
) -> list[str]:
    """Keep the options whose token at this place is the one just picked."""
    still_possible = []
    for candidate in candidates:
        if (len(option_tokens[candidate]) > token_index
                and option_tokens[candidate][token_index] == best):
            still_possible.append(candidate)
    return still_possible
