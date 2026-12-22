# Implement, round 1 (2026-12-22)

Branch `named-input`, worktree `.claude/worktrees/named-input`. No rejection to answer: this is the first round.

## The cause

A class attribute `pictures_from = "windows"` replaces the property of `PushInput` in that class, and its check with it. `PushInput.__init__`
then always set the object's own value, None when nothing was given, which hid the name.

## What was done

- `PushInput.__init_subclass__` (`leafpeek/engine/inputs.py`) keeps the name a class gives and puts the property back. So the name is checked
  when the class is made, and the check still applies to its objects. A class with a property of its own is left alone.
- `PushInput.__init__` sets the name only when the program gives one. None given there leaves the class's name;
  `frames.pictures_from = None` afterwards still clears it.
- `docs/displays.md` says that a class may name its computer.

Not covered: a value assigned to a class after it was made (`FromWindows.pictures_from = ...`) still replaces the property.

## Other classes looked at

- `LocalCapture`, `Replay`, `Clips` and `SharedInput` have a property of their own, and nothing sets it: no fault.
- `Waiting`, `Faulty` and `Closing` in `tests/test_engine.py` are built on `FrameInput` and name no computer: no fault.
- `examples/` builds no class on either.

## Test results

- Before the fix: `test_the_pictures_come_from_the_computer_of_the_input` failed, and so did the two new tests in `tests/test_start_set.py`.
- After it, the 28 test files that name `pictures_from`, `PushInput` or `FrameInput`: with `-n 2`, 2464 passed, 1 skipped, 0 failed; their
  timing tests in one process, 64 passed, 0 failed.
- `check-rules` exits 0. `tcw validate`: 0 errors, 2 warnings (this item has no spec or plan, on purpose).

## What the plan or spec got wrong

There is neither. The request says enough.

## Records

No capability or term changes. No release note: the fault came with a merge of today and was in no release.
