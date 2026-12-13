# The show

Slides in the terminal that replay what the program did. They read the
saved files only: no model is loaded, nothing runs again.

## Run it

| command | what it shows |
|---|---|
| `make show` | the last `make run` (or the newest `make run MODEL=all` folder) |
| `make show-compare` | the newest `make run MODEL=all` folder, always |
| `make show-tests` | the saved `make test` results, as slides |
| `make show-unhinged` | the same tests, with the masks and without them |

`make show` reads `bonus/traces/trace.json`, or a compare folder from
`bonus/traces/`. The test shows read `bonus/test/saved/<machine>/results.json`.
The terminal needs at least 100 × 30 cells.

## Keys

| key | what it does |
|---|---|
| → or ⏎ | next slide |
| ← | the slide before, from its start |
| ↑ ↓ | while a slide plays: the next picture now; after: walk its rows |
| space | pause, then go on |
| f | finish the slide's animation now |
| r | jump to the results (during the prompts) |
| m | the same slide for the next model (after `make run MODEL=all`) |
| q | quit |

## The screen

A progress bar on top (the act, and how far the show is), the stage on
the left, the side box with the big number on the right, the keys at the
bottom.

## The files (`bonus/show/src/`)

| file | what it holds |
|---|---|
| `__main__.py` | starts `make show`: reads the trace, opens the app |
| `engine.py` | what a slide is, the 3 slide shapes, the app and its keys |
| `view.py` | reads the trace once into plain data for the slides |
| `show.py` | the slide list, act by act |
| `learn.py` | the welcome, the act titles, the LEARN slides |
| `prepare.py` | the inputs, the models, the masks, the strings |
| `decode.py` | the prompt token by token, the shorter prompt |
| `choice.py` | the function choice, step by step |
| `values.py` | the values, written token by token |
| `results.py` | benchmarks, compare, thinking, the output files, time |
| `content.py` | the fixed texts and numbers |
| `tests.py` | starts `make show-tests` and `make show-unhinged` |
| `testdata.py` | the tester's sets and small helpers on its runs |
| `testtables.py` | the test tables: every run, each set, the masks |

The measured data the slides show is in `bonus/show/data/`
(`tokenizers.json`, `thinking.json`).
