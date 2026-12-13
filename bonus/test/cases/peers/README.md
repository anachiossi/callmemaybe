# peers

One job: does the decoder cope with a function list I did not design, the
way an evaluator's own `functions_definition.json` would look? Other naming
styles, 0 to 5 parameters, mixed types, other description wording.

Peer-inspired: the functions and prompts are based on tests other 42
students published, regrouped, adapted and labeled by me.

Sources (draft from `inquires/peers_origin/build.py`, to confirm):

- `ardsimm/call_me_maybe`, `data/input/multi_param_types`, `new_functions`,
  `extreme_edge_cases`: `fn_book_flight`, `fn_send_email`,
  `fn_schedule_reminder`, and their prompts.
- `mustafamoe/42`, `rank-3/call-me-maybe/tests/` (`changed_functions`,
  `changed_results`, `edge_results`): `set_reminder`, which became
  `fn_plan_task`, then `fn_home_do_task` (2026-12-05).
- `inquires/extra_cases/` (this repo, 2026-11-25): `fn_get_time`,
  `fn_get_time_zone` (now `fn_get_time_in_city`). TODO: who wrote it? Some names also appear in
  `noenttrs/CallMeMaybe` (`tests/eval/`).

## The list

One list of 6 functions, one run, 11 prompts: the same size as the
subject's set and the moulinette's. Every function is called by at least
one prompt; each expected call has a `category` and `tests` (what that
prompt checks).

| category | prompts | what it checks |
|---|---|---|
| look-alike names | 4 | `fn_get_date_and_time` or `fn_get_time_in_city`: the time with or without a city; a function with no parameters |
| many parameters | 3 | 4 to 5 parameters of 4 types, not in the function's order, long names (`passenger_name`, `has_luggage`), "no bags", which address is `to`, which is `cc` |
| minutes or days | 4 | `fn_schedule_reminder` (minutes, it only reminds) / `fn_home_do_task` (days, the house does it), "half an hour", "every 2 hours" (120 minutes), booleans worded "just once", "no need to tell me" |

## Cut on 2026-12-04

The list had 23 functions and 42 prompts. Cut to 6 and 11 so every set has
the same size. Kept: the look-alike pairs and the many-parameter
functions, the checks only this set makes.

Gone with the cut: accented values (`José`, `São Paulo`, `café`: `hard`
still has an emoji), parameters named `left` / `right`, `fn_check_status`,
SQL and currency services, smart home. The 42-prompt results stay in git
history (commit `ae245f0`, `data/output/tests/saved/`).

## Rewritten on 2026-12-05

Fewer prompts use the function's own words ("plan the task", "book a
flight"), but every value is written plainly: peers tests a function list
I did not design, not tricky wording (that is `hard`'s job).

- Tried and dropped the same day: a music pair in place of the time pair,
  and prompts with unit changes ("in two weeks") or
  "copy me at" for cc. qwen fell from 10/11 to 5/11: peers had become
  harder than `hard`.
- `fn_get_time_zone` became `fn_get_time_in_city`: nobody asks for the
  time zone of Tokyo, people ask what time it is in Tokyo.
- `fn_plan_task` became `fn_home_do_task`: "Have the smart home do a task
  by itself a number of days from now; optionally notify when it is
  done." A reminder only reminds, in minutes; the house does the task, in
  days ("Set the task 'water plants' after 3 days and send a notification.").

## Adapted

- `set_reminder` became `plan_task`, then `home_do_task` (2026-12-05), so
  it no longer reads like `fn_schedule_reminder`.
- Every name starts with `fn_` (2026-12-04): with mixed prefixes, the
  wrong picks went to the names without it.

## Not here, on purpose

- Schemas my other sets already test: the subject's (`subject`), the
  moulinette's (`moulinette`), the subject-style tools (`hard`).
- Number edge cases beyond the program's limits (`6.022e23`, 50 digits).
- Prompts with no clear answer ("Please help me with it.", "save between
  markers BEGIN … END").
