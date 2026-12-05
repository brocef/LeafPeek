# Implement round 1: read NPC shops

The first implement round; there is no earlier rejection to answer. Commit a6a120a.

## What was done, by plan step

1. **Digits and the coin:** `templates/mesos.json` and `templates/shop.png`, cut from the recordings.
2. **The reader:** `leafpeek/builtin/shop.py`, with `tests/test_shop.py`.
3. **The recording:** `tests/test_shop_recording.py`.
4. **Built in:** `leafpeek/engine/loop.py`.
5. **Example, documents and records:** `examples/shop.py`, README, design 6.5, and the new capability.

## Acceptance criteria

1. **Met:** all 772 rows that nothing covers are read, each with a name and price from the list written down by eye.
2. **Met:** every row that was not read (387) had other colours in it. Checked once by hand over all frames, and on made pictures.
3. **Met:** 46,668 to 47,132, in the order of the sales.
4. **Met:** every 40th frame of every other recording, and the 12 frames before the shop opens.
5. **Met:** tested with every built-in extension.
6. **Met:** tested.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 355 passed, 4 skipped. `check-rules` and `tcw validate` are clean.

## What the plan or spec got wrong

- The plan's order was not followed exactly: the reader was registered (step 4) before the recording test was written (step 3).
- The spec file was saved only after the item had moved to plan, because its folder did not exist yet.

## Not known

- Other shops: other tabs on the left, or other colours.
- Pictures that are darker as a whole, which other captures sometimes are, would give `not_open`: the colours are compared exactly.

## Records changed

`reading/shops` added, Partial. The project declares no documentation entries.
