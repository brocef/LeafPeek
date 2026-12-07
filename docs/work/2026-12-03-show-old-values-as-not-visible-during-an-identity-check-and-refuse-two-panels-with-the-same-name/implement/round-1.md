# Implement, round 1

## What was done, by plan step

1. `tests/test_state.py`: `test_during_an_identity_check_no_old_value_is_shown_as_visible`; `tests/test_extension.py`:
   `test_two_different_panels_with_the_same_name_are_refused`. With HEAD's `state.py`, `analysis.py` and `loop.py` (stashed),
   both fail ("2 failed, 79 passed"); with the change both pass.
2. `state.py` `observe`: nothing visible when `_same_character` holds the frame back. `analysis.py`: `panels_by_name`, used by
   `analyse`. `loop.py`: `Engine.__init__` calls it.
3. `state/values` and `extensions/readers` descriptions; design 7.3.

## Tests, run just now

`pytest -q`: 768 passed, 4 skipped. `check-rules`: "No forbidden names found." `tcw validate`: 0 errors.

## What the plan or spec got wrong

Nothing.

## Records changed

`state/values`, `extensions/readers`, as `capabilities.yaml` declares.

## Autonomous decisions

Made during an unattended run (the owner away); no advisor was consulted, as the request named both fixes and the design
(7.3, "keep their last accepted value ... not currently visible") already says what a hidden value looks like. Choices: the
same panel object listed by two extensions is accepted (the built-ins could share one); the refusal is a `ValueError`, like
other mistakes found when an engine is made.

Note: the working tree also holds the uncommitted changes of three other items (`slots.py`; `names.json`; `build_templates.py`),
none in the files of this one.
