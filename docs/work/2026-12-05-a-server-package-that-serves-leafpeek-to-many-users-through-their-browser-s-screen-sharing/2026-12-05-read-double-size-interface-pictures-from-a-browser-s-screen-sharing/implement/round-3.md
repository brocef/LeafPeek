# Implement round 3

Answers `review/round-2.md`.

## What was done

- Finding 1: `corner(area)` in `leafpeek/engine/analysis.py` gives where an area starts in the picture `interface`
  gives; the learner and `test_the_interface_is_given_as_the_readers_saw_it` both use it. New test in
  `tests/test_learning.py`, `test_items_are_learned_from_a_doubled_picture_whose_blocks_start_a_row_down`: an item
  learned at normal size is recognised in a doubled picture one row down. Seen red with the old learner
  (`pixels[::scale, ::scale]`, `x // scale`) and green with the new one. The red comes from the pixel selection alone:
  for a block start of 0 or 1 the old corner formula gives the same numbers (review round 3), so `corner()` changes no
  result; it keeps the start's subtraction in one place. A first version, which learned and recognised
  both in the shifted picture, passed with the old learner too and was replaced.
- Finding 2: a comment on the item
  `2026-12-05-remember-where-a-browser-picture-s-doubled-blocks-start-so-each-frame-is-not-searched-four-times`.
- Finding 3: `docs/design.md`, "Near copies from a browser", now says the same path reads exact copies that the
  exact test turns down.

## Test result

Run just now: `.venv/bin/pytest -q`: 598 passed, 4 skipped. `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`:
0 errors.

## What the plan or spec got wrong

Nothing new beyond rounds 1 and 2.

## Records changed

`docs/design.md`.

## Rejections answered

`review/round-2.md`: findings 1 and 3 fixed here; 2 moved to the filed speed item.
