"""The slide list of one run, and the app that plays it."""

from .choice import function_choice
from .decode import fill_prompt, prompt_tokens
from .values import values
from .engine import Show, Slide
from .learn import (act_title, constrained, decode_title, llm_intro,
                    machine_learning, one_at_a_time, prompting, research,
                    tokens,
                    valid_json, welcome)
from .prepare import cache, inputs, masks, strings
from .results import (benchmarks, compare, finale, output_calls,
                      output_errors, run_tests, thinking)
from .view import RunView


def slides_of(views: list[RunView], index: int) -> list[Slide]:
    """Every slide of the show, in order, for one model's run."""
    view = views[index]
    return [*learn_act(), *prepare_act(view), *decode_act(view),
            *results_act(views, view)]


def learn_act() -> list[Slide]:
    """LEARN: the welcome, then what the rest stands on."""
    return [welcome(), act_title("LEARN"),
            machine_learning(), llm_intro(), tokens(), one_at_a_time(),
            valid_json(), constrained(), prompting(), research()]


def prepare_act(view: RunView) -> list[Slide]:
    """START: the inputs, the models, the masks, the strings."""
    return [act_title("START"), inputs(view, "function"),
            inputs(view, "prompt"), cache(view), masks(view),
            per_model(strings(), view)]


def decode_act(view: RunView) -> list[Slide]:
    """DECODE: the same 4 slides for each prompt."""
    slides = [decode_title(len(view.prompts))]
    for index, prompt in enumerate(view.prompts):
        slides.append(prompt_tokens(view, index))
        #  a prompt that failed before any function was chosen stops here
        if prompt.function:
            slides += [function_choice(view, index), fill_prompt(view, index),
                       values(view, index)]
    return slides


def results_act(views: list[RunView], view: RunView) -> list[Slide]:
    """RESULTS: the numbers, the compare, the output files, the tests."""
    slides = [act_title("RESULTS"), benchmarks(view)]
    if len(views) > 1:
        slides.append(compare(views, view))
    slides += [thinking(), per_model(output_calls(view), view),
               per_model(output_errors(view), view),
               per_model(finale(view), view), run_tests()]
    return slides


def per_model(slide: Slide, view: RunView) -> Slide:
    """Mark a slide that m changes (it shows this model's run)."""
    slide.model = view.model
    return slide


def play(views: list[RunView], start: int = 0) -> None:
    """Open the slides; m switches between the views of a compare."""
    Show(lambda index: slides_of(views, index), len(views), start).run()
