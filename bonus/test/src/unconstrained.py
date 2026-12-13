"""The test baseline: the same prompt, the model writes the JSON alone.

    uv run python -m bonus.test.src.unconstrained [python -m src options]

No masks and no trace. make test UNCONSTRAINED=true runs it to compare.
"""

import json
import sys
import time

import numpy as np

#  the program's own steps, so only the decoding differs from python -m src
from src.__main__ import (_load_inputs, _load_model, _parse_args,
                          _print_loaded, _print_prompt, _print_summary,
                          _write_outputs)
from src.decoder import parse_answer
from src.errors import FailedCall, FileError, ModelError, PromptError
from src.limits import answer_ceiling, check_size
from src.llm_cache import LLMCache
from src.prompt import PREFILL, prompt_parts
from src.schema import FunctionCall, FunctionCatalog, Prompt

#  the constrained run never needs it: Python writes the JSON frame there
FORMAT = ('\nAnswer with JSON only: {"name": "<function>", "parameters": '
          '{"<parameter>": <value>}}')


def main(argv: list[str] | None = None) -> int:
    """Load, decode without masks, write; return the exit code.

    Prints its progress and any error on the terminal.

    Args:
        argv: the command line words, or None to read the real ones.
            Defaults to None.
    Returns:
        the exit code, 0 when all went well, 1 on an error.
    """
    settings = _parse_args(argv)
    start = time.perf_counter()
    try:
        fn_catalog, prompts, report = _load_inputs(settings)
        _print_loaded(settings, fn_catalog, prompts)
        cache = _load_model(settings, fn_catalog)
        print(f"model {settings.model.name} loaded (unconstrained, "
              "no trace)", flush=True)
        solved, failed = _run_prompts(cache, fn_catalog, prompts)
        report.failed_calls.extend(failed)
        _write_outputs(settings, solved, report)
    except (FileError, ModelError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    #  safety net: any bug becomes one line, not a traceback
    except Exception as error:
        print(f"error: unexpected: {error}", file=sys.stderr)
        return 1
    _print_summary(settings, len(solved), len(prompts), start)
    return 0


def _run_prompts(
    cache: LLMCache, fn_catalog: FunctionCatalog, prompts: list[Prompt]
) -> tuple[list[dict[str, object]], list[FailedCall]]:
    """Decode every prompt without masks; return (solved, failed)."""
    solved = []
    failed = []
    for number, prompt in enumerate(prompts, start=1):
        result = build_free_answer(cache, fn_catalog, prompt)
        _print_prompt(number, len(prompts), result)
        if isinstance(result, FailedCall):
            failed.append(result)
        else:
            solved.append(result.model_dump())
    return solved, failed


def build_free_answer(
    cache: LLMCache, fn_catalog: FunctionCatalog, prompt: Prompt
) -> FunctionCall | FailedCall:
    """Greedy over the whole vocabulary; the answer is checked afterwards.

    Args:
        cache: the loaded model and its token table.
        fn_catalog: the functions the model may call.
        prompt: the request to answer.
    Returns:
        the finished call, or why it failed.
    """
    answer = ""
    try:
        start = _prompt_text(cache, fn_catalog, prompt)
        check_size(cache, fn_catalog, start, prompt.prompt)
        cap = answer_ceiling(cache, fn_catalog, prompt.prompt)
        answer = _generate(cache, start, cap)
        return parse_answer(fn_catalog, prompt, answer)
    except PromptError as error:
        return FailedCall(prompt=prompt.prompt, generated=PREFILL + answer,
                          error=str(error))


def _prompt_text(
    cache: LLMCache, fn_catalog: FunctionCatalog, prompt: Prompt
) -> str:
    """The program's own prompt, with the format line after the functions."""
    text = ""
    for kind, piece in prompt_parts(cache.model, fn_catalog, prompt):
        text += piece
        if kind == "functions":
            text += FORMAT
    return text


def _generate(cache: LLMCache, start: str, cap: int) -> str:
    """Best token each step, until a special token, a whole object or cap."""
    ids = cache.encode(start)
    answer = ""
    for _ in range(cap):
        logits = cache.llm.get_logits_from_input_ids(ids)
        #  logits may be longer than the vocabulary: only real tokens
        best = int(np.argmax(np.asarray(logits[:len(cache.table)])))
        if best in cache.special:
            return answer
        ids.append(best)
        answer += cache.table[best]
        if _object_closed(answer):
            return answer
    raise PromptError(f"cut off at {cap} tokens: {PREFILL + answer!r}")


def _object_closed(answer: str) -> bool:
    """True once the prefill and the answer read as one whole JSON object."""
    if not answer.endswith("}"):
        return False
    try:
        json.JSONDecoder().raw_decode(PREFILL + answer)
    except json.JSONDecodeError:
        return False
    return True


if __name__ == "__main__":
    sys.exit(main())
