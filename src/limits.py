"""Size limits: refuse an input if its longest possible answer can't fit."""

import json

from .constraints import Number, Rule, String
from .errors import FileError, PromptError
from .llm_cache import LLMCache
from .prompt import build_prompt
from .schema import FunctionCatalog, Prompt
from .settings import MAX_INPUT_TOKENS


def check_catalog(cache: LLMCache, fn_catalog: FunctionCatalog) -> None:
    """Before any prompt: stop if the functions alone are already too long."""
    #  the full text with an empty request: the functions and frame only
    empty = build_prompt(cache.model, fn_catalog, Prompt(prompt=""))
    try:
        check_size(cache, fn_catalog, empty)
    except PromptError as error:
        raise FileError(f"functions definition too big: {error}") from error


def check_size(
    cache: LLMCache, fn_catalog: FunctionCatalog, start: str, prompt: str = ""
) -> None:
    """Refuse if the prompt plus its longest possible answer is too long.

    Args:
        cache: the loaded model and its token table.
        fn_catalog: the functions the model may call.
        start: the full prompt text.
        prompt: the request, used to size the text values.
            Defaults to an empty text.
    Raises:
        PromptError: the prompt plus its longest answer does not fit.
    """
    #  the text so far + the longest answer it can get
    ceiling = answer_ceiling(cache, fn_catalog, prompt)
    needed = len(cache.encode(start)) + ceiling
    #  the model's own limit: it cannot read more than this at once
    if needed > cache.model.context:
        raise PromptError(
            f"needs up to {needed} tokens, "
            f"{cache.model.name} reads {cache.model.context}"
        )
    #  our limit (settings.py): longer inputs would make a run too slow
    if needed > MAX_INPUT_TOKENS:
        raise PromptError(
            f"needs up to {needed} tokens, "
            f"MAX_INPUT_TOKENS is {MAX_INPUT_TOKENS}"
        )


def value_ceiling(cache: LLMCache, rule: Rule, prompt: str) -> int:
    """Most tokens one value can take: its rule's cap, or the whole request."""
    #  a budget, so a value that never closes stops instead of looping;
    #  the request's length, but never under 40 (text) or 20 (numbers)
    whole = len(cache.encode(json.dumps(prompt, ensure_ascii=False)))
    return max(rule.max_tokens, whole)


def answer_ceiling(
    cache: LLMCache, fn_catalog: FunctionCatalog, prompt: str
) -> int:
    """The longest answer any function could get: fixed text + every value.

    Args:
        cache: the loaded model and its token table.
        fn_catalog: the functions the model may call.
        prompt: the request.
    Returns:
        the most tokens an answer may take.
    """
    longest = 0
    for function in fn_catalog.functions:
        #  the fixed text of the answer: name, keys, brackets
        keys = [json.dumps(key) + ":" for key in function.parameters]
        frame = function.name + '", "parameters": {' + ", ".join(keys) + "}}"
        params = function.parameters.values()
        values = sum(_value_ceiling(cache, param.type, prompt)
                     for param in params)
        longest = max(longest, len(cache.encode(frame)) + values)
    return longest


def _value_ceiling(cache: LLMCache, param_type: str, prompt: str) -> int:
    """Most tokens the model can write for one value of this type."""
    if param_type in ("integer", "number"):
        return value_ceiling(cache, Number(integer=True), prompt)
    if param_type == "string":
        #  + 2: the opening and closing quotes
        return value_ceiling(cache, String(after=","), prompt) + 2
    #  true or false: at most 2 tokens (lists and objects are refused later)
    return 2
