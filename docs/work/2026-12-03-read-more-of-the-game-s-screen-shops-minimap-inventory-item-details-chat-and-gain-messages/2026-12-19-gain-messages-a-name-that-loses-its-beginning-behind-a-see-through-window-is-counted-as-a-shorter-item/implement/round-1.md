# Implement round 1

Branch `lost-beginning`, made from `item-second-try` at ed520df2, with main merged in for this item's folder. Nothing changed in `leafpeek/platform/`, the dependencies or `Gains`.

## What was done

- **The rule:** `_there` in `leafpeek/builtin/gain_messages.py` asks for 15% of the line's strength (`FAINT`) instead of 30%. That is the whole change: the check for a longer name existed, and its number was
  just what a see-through window leaves.
- **Tests** in `tests/test_gain_checks.py`, 54 cases, with both sets of letters. The 18 about a name under a window failed before the change.
- **Documents:** `docs/design.md` section 8.4, the capability's gaps, a release note. `docs/compatibility.md` is not touched, as what works on Windows is the same.

## Did it happen in play?

In no recording on this computer: 9 of 161 item lines in 2,298 own pictures have a name that ends a longer one, and all 9 really say Leaf (looked at by eye). At most 8% of the edge of a longer name's
letters is there in any of them, where 50% is needed.

## Before and after

- **Every recording here:** 2,167 own pictures with a message area (686 lines) and the 240 kept browser pictures (687 lines). Every line, with its strength, and `gain_unread` are the same. No line changes.
- **Made lines,** 43,416 places, Windows letters:

| | Before | After |
|---|---|---|
| Wrong names, see-through window | 21 | **0** |
| Wrong names, solid window | 23 | 23 |
| Right lines, see-through window | 500 | 500 |
| Right whole lines | 19,203 | 19,203 |
| One letter changed, read as a known name | 6 | 6 |

  0.10 and 0.20 give the same counts as 0.15.

## Each part broken once

In memory, over the two test files nearest to it:

| Broken | Cases that fail |
|---|---|
| the number back at 0.3 | 18 or more |
| the number at 0.05 | 6 |
| no contrast asked for | 42 or more |
| half of the edge made 0.9 | 6 |
| half of the edge made 0.05 | 6 |
| not measured against the line's strength | 6 |
| the check left out | 26 or more |

Four of these passed unnoticed at first; the tests for a faded line, a beginning of which a part shows nothing, and ground with a pattern were added for them. "Or more": counted before those were added.

## What stays wrong

A solid window, or the mouse pointer, over the beginning (23 made lines); a longer name the tables lack; and a scrap that is no item ("eaf"), told as `item_not_in_table` after two equal readings, as before.

## Not done

The Mac's recordings were not searched, and the full suite was not run on this branch.

## Time

The whole analysis over the same 120 pictures as for `item-second-try`, its reader and this one in turns, the median of 8 each, two runs:

| | Before | After | Ratio | Pictures over 5% by themselves |
|---|---|---|---|---|
| first run | 19.65 ms | 19.67 ms | 1.001 | 2 (the largest 1.07) |
| second run | 18.94 ms | 18.95 ms | 1.001 | 0 |

No difference that can be measured. MapleStory was closed, no tests ran, and no other program used more than 14% of one of the 16 cores; the browser share was open and idle.

## Tests

- `tests/test_gain_checks.py`, `tests/test_gain_second_try.py` and the tests that read the documents, on the final code: 220 passed, 5 skipped.
- All test files that touch gain messages, with the rule in but before the last 24 cases were added: 4,056 passed, 291 skipped, 1 failed. The failure is
  `tests/test_plugins.py::test_misbehaving_plugins_do_not_disturb_the_others`: it waited 4.6 seconds where 3 are allowed, at the lowest priority beside a full suite and the made lines. Alone, that
  file passed three times in a row (104 passed, 2 skipped). It has nothing to do with the rule.
- `check-rules leafpeek/`: exit 0. `tcw validate`: only the known errors about `capabilities-start.yaml`.
