*This project has been created as part of the 42 curriculum by anade-mo.*

# call me maybe

## Description

A small language model (Qwen3-0.6B, the default and mandatory one)
receives a request in human language text and answers it with a
function call in JSON, choosing from a given list of available functions.

Models this small often write broken JSON, invent functions or
mistake a parameter. This project uses **constrained decoding**:
the program, written in Python, intervenes token by token to guarantee
the correct JSON structure without impairing each model's choices.

- Input: `data/input/functions_definition.json` (the functions) and
  `data/input/function_calling_tests.json` (the requests).
- Output: `data/output/function_calls.json` (one call per request) and
  `data/reports/errors.json` (input entries refused, requests that failed).
- Extra: every run also writes `bonus/traces/trace.json`, a record of each step
  of the run, which `make show` replays.

## Instructions

Requirements: Python 3.10+, [uv](https://docs.astral.sh/uv/), about 3 GB of
disk for one model. On 42 computers the Makefile puts the virtual environment,
the uv cache and the models in `/goinfre`.

```sh
make install      # create the venv and install the dependencies
make run          # Qwen3-0.6B on data/input -> data/output/function_calls.json
make help         # every command
```

To run directly:

```sh
uv run python -m src \
    --functions_definition data/input/functions_definition.json \
    --input data/input/function_calling_tests.json \
    --output data/output/function_calls.json \
    --model qwen
```

`--model`: `qwen` (default), `smol`, `granite`, `lfm`, `olmo`, `llama`.

A broken input never stops the run: a bad function or request goes to
`data/reports/errors.json` and the others go on.

## Example usage

```text
$ make run
5 functions loaded from data/input/functions_definition.json
11 prompts loaded from data/input/function_calling_tests.json
loading model Qwen3-0.6B...
prompt 1/11 decoded: {"prompt": "What is the sum of 2 and 3?", "name": "fn_add_numbers", "parameters": {"a": 2.0, "b": 3.0}}
...
prompt 11/11 decoded: {"prompt": "Substitute the word 'cat' with 'dog' in 'The cat sat on the mat with another cat'", "name": "fn_substitute_string_with_regex", "parameters": {"source_string": "The cat sat on the mat with another cat", "regex": "cat", "replacement": "dog"}}
trace saved to bonus/traces/trace.json
Qwen3-0.6B: 11/11 prompts solved in 4m 35s -> data/output/function_calls.json
```

Every other command, by what it is for:

| for | command | what it does |
|---|---|---|
| run | `make run MODEL=smol` | the same run with another model |
| | `make run MODEL=all` | the 6 models one after the other, into `bonus/traces/compare_<time>/` |
| watch | `make show` | replays the newest run step by step in the terminal |
| | `make show-compare` | the newest `make run MODEL=all`: the 6 models compared |
| test | `make test` | the tester on Qwen: broken inputs, then the subject's prompts |
| | `make test CASES=X MODEL=Y` | X: `errors` `subject` `moulinette` `peers` `hard` `all`; Y: a model or `all` |
| | `make test UNCONSTRAINED=true` | each set also decoded without the masks, to compare |
| | `make test FORCE=true` | run again the sets that already have a saved result |
| | `make test PATIENCE=N` | N times longer time limits (a slow computer: 2 or 3) |
| watch tests | `make show-tests` | the saved test results as slides |
| | `make show-unhinged` | the same, with the masks next to without |
| check | `make lint` / `make lint-strict` | flake8 and mypy, subject flags / `--strict` |
| | `make debug` | the default run under pdb |
| | `make clean` | remove `__pycache__` and tool caches |

More on the show: [`bonus/show/README.md`](bonus/show/README.md);
More on the tester: [`bonus/test/README.md`](bonus/test/README.md).

## Algorithm explanation

The 5-minute time limit for the given set (requests + functions) forces a
balance between speed and accuracy. We soon learned that each model call is
expensive in time, and since each call resends the whole prompt, so is the
prompt's length in tokens.

For speed, the program keeps model calls to a minimum: it writes the next
token itself whenever it is predictable, and leaves every real decision to
the model. Token tables are built once per model, and masks are boolean
arrays cached by shape, to be reused.

For accuracy, the prompts were engineered to find the shortest and most
efficient format for each model, based on its chat and tool training.

During decoding, the program masks the impossible tokens for each part of
the answer and boosts the most likely values by changing the scores of the
tokens (logits). This is the core of constrained decoding. Token choice is
greedy, for reproducible runs: the best token always wins.

1. **Prompt**: gives the inputs with the instructions, in each model's chat
   format, and always ends with the beginning of the answer `{"name": "`.
2. **Function name**: the model chooses only where the names differ; the
   masks force it to pick one of the functions in the list.
3. **Shortlist**: once a function is chosen, the prompt gets shorter. The
   list of functions keeps the chosen one and the next 2 best, with the
   chosen one last: ~25% fewer tokens, a gain in speed and precision.
4. **Values**: for each type, masks, boosts and healing are applied:
   - number / integer: only tokens that keep a valid JSON number, then `,`
     or `}`; `2` becomes `2.0` for a number.
   - boolean: the model picks ` true` or ` false`.
   - string: only tokens that keep a valid JSON string; tokens that copy the
     request get +2 (*request bias*), and a copy with a small slip (case,
     accents, quotes) is *healed* back to the request's text.
5. **Limits**: to fit a realistic time budget and to stop answers that never
   end, length limits are applied at different phases.
6. **Check**: pydantic checks the function calls; a request that fails goes
   to `data/reports/errors.json`.

Tests are fundamental to analyse the accuracy of the answers: without the
expected answer, only deviations can be reported, which is what the end of
`make show` does.

## Design decisions

- **Empirical.** Every idea was tested before being implemented, and the
  tests were rerun after every change.
- **Models**: support for small models with byte-level tokenizers, each
  with its own prompt format saved as a template.
- **One file, one job**: a pragmatic design, with clear and simple names.
- **Error reports**, for resilience: bad inputs and failed answers are
  skipped and reported.
- **Show**: a didactic slide style, a friendly interface built to last.
  It replays the last run's traces and never loads a model. It works only
  for this project.
- **Tester**: it can run on any call me maybe project.

## Performance analysis

Measured on a 42 school PC (i7-13700, CPU only). 4 sets of 11 requests:
subject, moulinette, peers, hard (44 scored).

All models produced 100% valid JSON and never crashed on the 17 broken
inputs.

**Qwen3-0.6B (mandatory):** subject 11/11 in **54 s** (limit 5 min).
All sets 42/44 = **95%** (goal 90%).

To measure the effect of constrained decoding, the same requests were run
without masks. The models received the same prompt with one additional
instruction to write JSON (`make test UNCONSTRAINED=true`). The results:

Right answers out of 44, and the time for all 44 requests:

| model | right, with masks | right, without masks | time, with masks | time, without masks |
|---|---|---|---|---|
| Qwen3-0.6B | **42** (95%) | 29 | 4.2 min | 11.6 min |
| Granite-4.0-350M | 38 | 14 | 3.3 min | 8.7 min |
| Llama-3.2-1B | 38 | 2 | 7.4 min | 20.4 min |
| LFM2-350M | 30 | 4 | 3.8 min | 19.1 min |
| SmolLM2-360M | 28 | 5 | 2.3 min | 8.3 min |
| OLMo-2-1B | 28 | 11 | 7.6 min | 25.6 min |

The masks make every model better, up to 19x (Llama: 2 -> 38). Without
masks the runs are also 2.6x to 5x slower, because the models ramble until they
hit the token cap.

**Speed-ups** (each one measured, kept only if no answer was lost):

| change | gain |
|---|---|
| functions as signature lines, not JSON | ~59% fewer tokens per call|
| skip a step when only one token fits | ~50% fewer model calls |
| shortlist for values (chosen + 2) | ~25% fewer tokens per call |
| masks cached by shape (`" 265"` -> `" 9"`) | ~8 s per run |
| model gets its own token ids back, no re-encode | ~20-30% faster run |

## Challenges faced

Oh, the wonders of precarious hardware! I started this project on a laptop
with WSL Ubuntu, 10 GB of RAM and 4 cores, so the 5-minute limit was real.
It compelled me to optimize the code and investigate every tiny opportunity
to speed it up.

When I had a first version ready, I ran the program on the 42 school
computers, and they were almost 5x faster. At this point any ordinary
human would sit down, relax and push it, but not me: I had just won
4 minutes of time budget to improve accuracy. I could even try other models,
with different weights. It was the first step into bonus territory.

To judge the accuracy, tests were inevitable, and they opened a long
iterative process: different test sets brought both flaws and new ideas
to the surface. After each change or fix, everything had to be
rerun, to check that we were not ruining answers that were already good.
That is the core challenge I faced: models this small are sensitive,
precarious and fairly unpredictable. Some changes affected all models,
others only one. My favorite example? A typo on a request input ("equaly")
made the model pick not the wrong, but the right answer! When I corrected it
to "equally", the model failed again. 😅

To make the differences visible, I created a "show" mode that replays the
traces of a run, step by step. It evolved into a nostalgic *Textual* TUI,
with slides that echo old PowerPoint presentations. The tests deserved a
show too, so the show became a template, and the same fun and colorful
slides now display the test results.

For the sake of my own sanity, test results are saved: tests rerun only
when the code or the inputs change, and results can be checked and shown
without running them again. And for a final touch, why not test how the
models would do without any constraints? You'll see a lot of red in those
results, but they prove that prompting alone would never make perfect JSON.

What makes my approach to this project unique is the focus on accuracy.
I pushed each model as far as I could, learned its strengths and weaknesses,
and had the patience to give solutions time to flourish.

## Testing strategy

So 100% valid JSON is one thing, but how do you know a model is right?
Just for fun, I tried letting the model itself judge its own answers.
Guess what? that didn't work!
So I built a tester (`bonus/test/src/run_tests.py`) with expected answers.
Each set has prompts (`prompts.json`), functions (`functions.json`) and
expected outputs (`expected.json`).
The tester runs the subject's command, `uv run python -m src ...`,
so it works on any call me maybe project (`--project PATH`).

Five sets of tests. The first one covers all the common input errors.
The other four have the same size, 11 requests and 5 to 6 functions each,
so times and scores are comparable.

| set | what it checks |
|---|---|
| `errors` | input missing, empty, not UTF-8, a folder, bad JSON, `[]`, only bad entries, unsafe names, unwritable output. A clear message, never a traceback |
| `subject` | the subject's 11 prompts: valid JSON, exact keys and types, 90% right, under 5 min |
| `moulinette` | the moulinette's 11 prompts: big decimals, booleans, SQL, file paths, templates with quotes and escapes |
| `peers` | function lists in other 42 students' styles: other names, 0 to 5 parameters, mixed types |
| `hard` | tricky ones: numbers given in reverse order, written in words, operations named indirectly, hard strings, counting, regex. Similar functions |

- **Reality check: models without constraints!** `make test UNCONSTRAINED=true` runs the
  same sets with the masks off (`bonus/test/src/unconstrained.py`). Obviously slower.
- **Same input, same code, same result:** a finished set is saved in
  `bonus/test/saved/<machine>/` with a fingerprint (set files, code, model,
  mode, machine). Nothing changed? It is replayed. One line of code changed?
  It runs again and replaces the saved result.
- **Patience has limits:** a set that hangs for long is stopped and scored 0
  (`PATIENCE=N` raises the tolerance, for slower computers).

## Bonus

### ✅ Support for multiple LLM models beyond Qwen/Qwen3-0.6B

6 models, each with its own chat tags and the tool prompt that tested best
(`src/models.py`).
Try: `make run MODEL=granite`, `make run MODEL=all`.

### ✅ Performance optimizations (caching, batching)

Caching: masks, encodings, token table. No batching.
Other optimizations: fewer and shorter model calls.
Try: `make run` (54 s at school).

### ✅ Advanced error recovery mechanisms

Healing, half characters, number fixes; a failed request never stops the
run (`src/heal.py`, `src/fill.py`, `src/errors.py`).
Try: `make test CASES=errors`.

### ✅ Comprehensive test suite

5 sets, 6 models, with and without masks (`bonus/test/`).
Try: `make test`, `make show-tests`.

### ✅ Visualization of the generation process

The run replayed token by token: scores, masks, what Python wrote
(`bonus/show/`). Try: `make show`, `make show-unhinged`.

### ✅ Demonstration of how encoding and decoding integrate with constrained decoding

The show's Tokens and Masks slides: ids, token texts, masks, picks, step
by step (with the SDK's encoder). Try: `make show`.

### ❌ Recoding the tokenizer: avoiding direct use of encode and decode in the main code, instead using get_logits_from_input_ids and get_path_to_vocab_file

### ❌ Public implementation of tokenizer encode and optional decode methods

### ❌ Support for complex nested function arguments


## Resources

- The subject and the provided `llm_sdk`.
- Model cards on Hugging Face: [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B),
  [SmolLM2-360M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct),
  [Granite-4.0-350M](https://huggingface.co/ibm-granite/granite-4.0-350m),
  [LFM2-350M](https://huggingface.co/LiquidAI/LFM2-350M),
  [OLMo-2-1B](https://huggingface.co/allenai/OLMo-2-0425-1B-Instruct),
  [Llama-3.2-1B-Instruct](https://huggingface.co/unsloth/Llama-3.2-1B-Instruct)
  (an open copy of Meta's):
  chat templates and tool formats.
- [Hugging Face: chat templates](https://huggingface.co/docs/transformers/chat_templating).
- Constrained decoding: [SGLang, jump-forward decoding](https://arxiv.org/abs/2312.07104),
  [XGrammar](https://arxiv.org/abs/2411.15100),
  [DOMINO](https://arxiv.org/abs/2403.06988).
- [Guidance: token healing](https://guidance.readthedocs.io/en/latest/example_notebooks/tutorials/token_healing.html).
- [JSON (RFC 8259)](https://www.rfc-editor.org/rfc/rfc8259).
- [numpy](https://numpy.org/doc/), [pydantic](https://docs.pydantic.dev/),
  [uv](https://docs.astral.sh/uv/),
  [Textual](https://textual.textualize.io/), [Rich](https://rich.readthedocs.io/).


### 42 Peers' Hall of Fame
- Other students' public call me maybe repositories that did things differently:
  - own tokenizer: [HoussamMrabet](https://github.com/HoussamMrabet/call-me-maybe) (explained in a companion doc), [driss-lktf](https://github.com/driss-lktf/call-me-maybe) (vocab cached per model), [eduardaseragioli](https://github.com/eduardaseragioli/call_me_maybe) (encode/decode demo), [shoffman010](https://github.com/shoffman010/Call_Me_Maybe) (with the browser replay), [VniiD](https://github.com/VniiD/Call_Me_Maybe) (with a logit cache).
  - other models: [anachiossi](https://github.com/anachiossi/callmemaybe) (6 models, a prompt template for each), [driss-lktf](https://github.com/driss-lktf/call-me-maybe) (any Hugging Face model).
  - visualization: [anachiossi](https://github.com/anachiossi/callmemaybe) (replay slides), [shoffman010](https://github.com/shoffman010/Call_Me_Maybe) (browser replay), [VniiD](https://github.com/VniiD/Call_Me_Maybe) (HTML trace), [spacotto](https://github.com/spacotto/CallMeMaybe) (state machine), [eduardaseragioli](https://github.com/eduardaseragioli/call_me_maybe) (mask view), [driss-lktf](https://github.com/driss-lktf/call-me-maybe) (live trace), [sousampere](https://github.com/sousampere/42_call_me_maybe_v1.2) (visualizer), [martinnsanzz](https://github.com/martinnsanzz/Call-Me-Maybe) (visual mode).
  - nested arguments: [driss-lktf](https://github.com/driss-lktf/call-me-maybe) (recursive values), [marekmacku](https://github.com/marekmacku/call-me-maybe) (keys as fixed text), [shoffman010](https://github.com/shoffman010/Call_Me_Maybe) (item and property schemas), [VniiD](https://github.com/VniiD/Call_Me_Maybe) (recursive), [Yan-Carrel](https://github.com/Yan-Carrel/call_me_maybe) (typed, plus a regex path), [eduardaseragioli](https://github.com/eduardaseragioli/call_me_maybe) (honest about its limits), [HoussamMrabet](https://github.com/HoussamMrabet/call-me-maybe) (nested test cases), [codebit-hub](https://github.com/codebit-hub/Call_me_maybe) (complex arguments), [spacotto](https://github.com/spacotto/CallMeMaybe) (nested-state tests).
  - tests: [Giannicl](https://github.com/Giannicl/call_me_maybe) (unit tests, fake model), [HoussamMrabet](https://github.com/HoussamMrabet/call-me-maybe) (hostile catalogue), [marekmacku](https://github.com/marekmacku/call-me-maybe) (random and NaN scores), [zaimon95](https://github.com/zaimon95/call-me-maybe) (accuracy report).
  - interesting ideas: [shoffman010](https://github.com/shoffman010/Call_Me_Maybe) (browser replay), [VniiD](https://github.com/VniiD/Call_Me_Maybe) (logit cache), [gusthsb](https://github.com/gusthsb/Call_me_maybe) (token pre-indexing), [noenttrs](https://github.com/noenttrs/CallMeMaybe) (number-token list), [HoussamMrabet](https://github.com/HoussamMrabet/call-me-maybe) (run statistics), [Giannicl](https://github.com/Giannicl/call_me_maybe) (two decoding stages), [marekmacku](https://github.com/marekmacku/call-me-maybe) (quote bias).
  - lean code: [codebit-hub](https://github.com/codebit-hub/Call_me_maybe), [MohamedSafa](https://github.com/MohamedSafa/callMeMaybe), [atalayerdgn](https://github.com/atalayerdgn/callmemaybe), [sousampere](https://github.com/sousampere/42_call_me_maybe_v1.2).
  - test data for the `peers` set: [ardsimm](https://github.com/ardsimm/call_me_maybe), [mustafamoe](https://github.com/mustafamoe/42), [noenttrs](https://github.com/noenttrs/CallMeMaybe).
  - also read: [Baderahriz](https://github.com/Baderahriz/callmemaybe2), [spacotto](https://github.com/spacotto/CallMeMaybe).

### How AI was used

Claude Code was used for organization, study, research, testing, code review,
and code generation for specific tasks:

- **Learning:** introductory lessons on how LLMs work, and debates on the
  current state of the big models.
- **Research:** each model's official chat and tool format, and papers on
  constrained decoding. The choice of the models that joined the project,
  based on license, size, particularities and tokenizer type.
- **Code:** most of the tester and the show was written with AI and
  reviewed by me in small steps.
- **Experiments:** monitoring and analysing the long test runs on 6 models
  while I was busy (or asleep), and small test scripts to check my many
  ideas.
- **Housekeeping:** folder structure, progress tracking, documentation in
  Notion, the skeleton of this README, resources links and the correction
  of my (poor) grammar.

> *Claude: I only ever picked the next token; she decided which ones were
> allowed.*
