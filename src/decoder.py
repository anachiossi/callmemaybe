"""One prompt, start to end: choose the function, fill its values."""

import json
import time

from pydantic import ValidationError

from .errors import FailedCall, PromptError
from .constraints import Masks
from .llm_cache import LLMCache
from .schema import FunctionCall, FunctionCatalog, FunctionDefinition, Prompt
from .prompt import PREFILL, build_prompt, prompt_parts
from .choose import choose
from .fill import parameter_value
from .limits import check_size
from .trace import RECORDER
from .trace_steps import (trace_chosen, trace_end, trace_prompt, trace_value,
                          trace_values_prompt)

# The chosen function + this many others, while writing the values.
SHORTLIST_OTHERS = 2


def build_answer(
    cache: LLMCache, masks: Masks, fn_catalog: FunctionCatalog, prompt: Prompt
) -> FunctionCall | FailedCall:
    """Return the call for one prompt, or why it failed.

    Args:
        cache: the loaded model and its token table.
        masks: the saved lists of allowed tokens.
        fn_catalog: the functions the model may call.
        prompt: the request to answer.
    Returns:
        the finished call, or why it failed.
    """
    answer = ""
    began = time.perf_counter()
    try:
        #  the prompt in labelled parts: joined for the model, kept for show
        parts = prompt_parts(cache.model, fn_catalog, prompt)
        start = "".join(text for _, text in parts)
        trace_prompt(cache, prompt, parts, start)
        check_size(cache, fn_catalog, start, prompt.prompt)
        function, ranking = _choose_function(cache, fn_catalog, start)
        values_start = _values_prompt(cache, fn_catalog, prompt, function,
                                      ranking)
        answer = function.name + '", "parameters": {'
        params = list(function.parameters.items())
        for index, (key, param) in enumerate(params):
            answer += json.dumps(key) + ":"
            text = values_start + answer
            #  what JSON writes after this value: ',' or the last '}}'
            after = "}}" if index == len(params) - 1 else ","
            RECORDER.begin_value(key, param.type)
            value = parameter_value(cache, masks, text, param.type,
                                    prompt.prompt, after)
            trace_value(value)
            answer += value + ", "
        answer = answer.removesuffix(", ") + "}}"
        result: FunctionCall | FailedCall = parse_answer(
            fn_catalog, prompt, answer)
    except PromptError as error:
        result = FailedCall(
            prompt=prompt.prompt,
            generated=PREFILL + answer,
            error=str(error),
        )
    trace_end(result, began)
    return result


def _values_prompt(
    cache: LLMCache, fn_catalog: FunctionCatalog, prompt: Prompt,
    function: FunctionDefinition, ranking: list[str]
) -> str:
    """The shorter prompt for the values: the chosen function + 2 others."""
    shortlist = _shortlist(fn_catalog, function.name, ranking)
    trace_chosen(function.name, shortlist)
    values_start = build_prompt(cache.model, shortlist, prompt)
    trace_values_prompt(cache, values_start)
    return values_start


def _choose_function(
    cache: LLMCache, fn_catalog: FunctionCatalog, start: str
) -> tuple[FunctionDefinition, list[str]]:
    """Let the model pick the function; return it and the options ranked."""
    #  '"' closes the name in the JSON, as in 'fn_add"'
    options = [name + '"' for name in fn_catalog.names]
    chosen, ranking = choose(cache, start, options)
    name = chosen[:-1]
    function = fn_catalog.get(name)
    if function is None:
        raise PromptError(f"function {name} not found")
    return function, ranking


def _shortlist(
    fn_catalog: FunctionCatalog, name: str, ranking: list[str]
) -> FunctionCatalog:
    """The top-scored other functions, then the chosen one last."""
    #  ranking holds 'fn_add"': the '"' closes the name in the JSON
    close = [option[:-1] for option in ranking if option[:-1] != name]
    close = close[:SHORTLIST_OTHERS]
    #  chosen last was never worse in the tests; chosen first was worse
    names = list(reversed(close)) + [name]
    keep = []
    for kept_name in names:
        function = fn_catalog.get(kept_name)
        if function is not None:
            keep.append(function)
    return FunctionCatalog(functions=keep)


def parse_answer(
    fn_catalog: FunctionCatalog, prompt: Prompt, answer: str
) -> FunctionCall:
    """Turn the generated JSON text into a checked FunctionCall.

    Args:
        fn_catalog: the functions the model may call.
        prompt: the request that was answered.
        answer: the JSON text the model wrote after the fixed start.
    Returns:
        the checked call.
    Raises:
        PromptError: the text is not a valid call.
    """
    try:
        data = json.loads(PREFILL + answer)
        call = FunctionCall.model_validate({
            "prompt": prompt.prompt,
            "name": data["name"],
            "parameters": data["parameters"],
        })
    except (json.JSONDecodeError, KeyError, ValidationError) as error:
        raise PromptError(f"invalid answer {answer!r}: {error}") from error
    fn_catalog.check_call(call)
    return call
