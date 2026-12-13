"""The full text the model reads for one request."""

import json

from .models import LLMModel
from .schema import FunctionCatalog, FunctionDefinition, Prompt

INSTRUCTION = "Call the function that answers the request.\nFunctions:\n"

#  the answer's first words, written for the model: it goes on from here
PREFILL = '{"name": "'


def build_prompt(
    model: LLMModel, fn_catalog: FunctionCatalog, prompt: Prompt
) -> str:
    """Instructions, functions, the request, then the answer's start."""
    parts = prompt_parts(model, fn_catalog, prompt)
    return "".join(text for _, text in parts)


def prompt_parts(
    model: LLMModel, fn_catalog: FunctionCatalog, prompt: Prompt
) -> list[tuple[str, str]]:
    """The same text in labelled pieces, so the show can colour each one.

    Args:
        model: the model, for its chat tags.
        fn_catalog: the functions the model may call.
        prompt: the request.
    Returns:
        the pieces of the text, each with its label.
    """
    return [
        ("frame", model.system_open),
        ("system", model.tools_open or INSTRUCTION),
        ("functions", _functions_text(model, fn_catalog)
         + model.tools_close),
        ("frame", model.turn_close + model.user_open),
        ("user", prompt.prompt),
        ("frame", model.turn_close + model.assistant_open),
        ("prefill", PREFILL),
    ]


def _functions_text(model: LLMModel, fn_catalog: FunctionCatalog) -> str:
    """One signature line per function, or JSON where the model wants it."""
    if model.tools_json:
        return json.dumps([function.model_dump(mode="json", exclude_none=True)
                           for function in fn_catalog.functions],
                          ensure_ascii=False)
    return "\n".join(_signature(function) for function in fn_catalog.functions)


def _signature(function: FunctionDefinition) -> str:
    """One line: name(param: type, ...) - description."""
    params = ", ".join(
        f"{name}: {param.type}" for name, param in function.parameters.items()
    )
    return f"{function.name}({params}) - {function.description}"
