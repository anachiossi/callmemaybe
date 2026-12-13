# call me maybe · tester

Tests the project only through the command the subject requires, without
importing its code:

```sh
uv run python -m src --functions_definition F --input I --output O
```

- `--model X` (or `make test MODEL=X`): adds `--model X` to that command.
  Without it, the program's own default model runs, saved as `default`.
- `--mode` picks which decoding runs:
  - `constrained` (default): the program itself, with the masks.
  - `unconstrained`: `python -m bonus.test.src.unconstrained`, the same model
    and prompt without masks, so the model writes the JSON alone.
  - `both`: each set twice, once each way, to compare.
    `make test UNCONSTRAINED=true` uses `both`.
- `errors` always runs constrained: the input checks are the same.

So the same tester also works on any other call me maybe project
(`--project PATH`).

## Use

From the root of the project:

```sh
make test                       # errors + subject, on qwen
make test CASES=errors          # one set of cases
make test CASES="errors hard"   # several
make test CASES=all             # every set
make test MODEL=granite         # another model
make test MODEL=all             # the 6 models, one after the other: a grid
make test UNCONSTRAINED=true    # also decoded unconstrained (no masks)
make test PATIENCE=2            # the tester waits twice as long
make test FORCE=true            # run again the sets already in saved/

uv run python bonus/test/src/run_tests.py errors          # one check
uv run python bonus/test/src/run_tests.py all             # everything
uv run python bonus/test/src/run_tests.py --model qwen smol   # a grid
uv run python bonus/test/src/run_tests.py --project /other/project
```

One file, `src/run_tests.py`. It needs pydantic, so it runs through `uv`
(this repo's environment); plain `python3` only prints how to start it.

Every run saves its trace in the tested project,
`bonus/test/results/<date-time>/` (also after Ctrl-C, not in git):
`output.txt` (everything the terminal showed), `results.json` (per model
and mode: checks, right answers, seconds, each prompt's verdict) and the
program's answer files.

## Saved results: a set never runs twice for nothing

Same set files, same code, same model, same mode and same machine give the
same answers. So each finished set is kept in
`bonus/test/saved/<machine>/<run>/<set>.json` (in git), with its
fingerprint:

| part | what changes it |
| --- | --- |
| `set` | the set's files: functions, prompts, expected calls |
| `code` | `src/`, `uv.lock`, `pyproject.toml`, `bonus/test/src/unconstrained.py` |
| `model`, `mode` | `MODEL=`, `UNCONSTRAINED=true` |
| `machine` | the CPU, its threads, the memory (`i7-10510u-6t-10gb`) |

Same fingerprint: the set is not run, its saved output is printed again
(`↺ saved result of ...`) and counted. Anything different: the set runs
and replaces its saved file. A set stopped by Ctrl-C or a time limit is
never saved. When every set came from `saved/`, no dated folder is made.
The tester does not count itself: after changing how it scores, use
`FORCE=true`. `--machine` prints this machine's folder name.

Each machine folder also has a `results.json` with all its sets, the file
`make show-tests` and `make show-unhinged` read.

## The checks

| Check | What it checks |
| --- | --- |
| `errors` | 17 broken inputs (missing, empty, not UTF-8, folder, unreadable, bad JSON, `[]`, only bad entries, unsafe names, unknown option, unwritable output): a message, never a traceback, never a broken output; only bad entries must stop the run |
| `subject` | the subject's 11 prompts, one run: finished, no traceback, valid JSON (one call per prompt, in order, exactly `prompt` / `name` / `parameters`, known function, right parameter names and types); then each call against `expected.json`: 90% right, in under 5 min |
| `moulinette` | its private set (6 functions, 11 prompts): the same, with strict types (`number` must be a float, `integer` an int) and its own scale (100% PERFECT, 70% PASSED) |
| `peers` | 11 prompts on 6 functions I did not design (see `cases/peers/README.md`), per category, each miss with what it tests |
| `hard` | 11 tricky prompts on 6 functions, per category; `"also"` lists other right calls |

`--patience N` multiplies the tester's own waits (how long before it stops
a stuck run), never the subject's 5 min limit.

### How answers are compared

- Matched by prompt text: a skipped prompt shifts no other.
- Numbers: `2` and `2.0` are the same; `true` is not `1`.
- Regex calls: many regexes are right, so both run with `re.sub` and the
  results are compared, not the regex text.
- A miss shows what came, or `no call` with the program's own reason.
