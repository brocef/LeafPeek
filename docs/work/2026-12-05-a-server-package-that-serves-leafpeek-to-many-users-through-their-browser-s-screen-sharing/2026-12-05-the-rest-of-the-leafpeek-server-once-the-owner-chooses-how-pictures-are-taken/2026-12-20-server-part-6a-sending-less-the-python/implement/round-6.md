# Implement, round 6

Branch `server-part-6a`, on the owner's Mac. It answers the four small findings of the second review of round 5.

## 1: a picture that was read could count as new

`PushInput.submit` moved `_shown` before it unpacked. After a `P` with a good head and a damaged PNG, the picture read before was sent again under its number and counted as new, so a misread in it confirmed itself.

- **`_shown` now moves only when a picture was unpacked.** `Process._picture` is not cleared.
- **Several threads can hand pictures over.** A repeat can arrive while its first copy is still being unpacked. So what each such picture shows is kept in `_unpacking` until it is taken, refused or overtaken, and a repeat means the
  newest one there, else `_shown`.
- **Without `--less`** the reviewer's fixed row of messages gives the same 4,657 bytes as on `main`.
- **For other programs that use `PushInput`:** `again=True` after a refused picture now means the last one that was taken. Its description says so.

## 2: the strip that decides nothing

`test_a_strip_that_decides_nothing_in_between_does_not` now reads its `H`, and fails when such a strip counts as agreement.

## 3: rules without a test

- The number is not kept from an `H` whose strip is refused (three ways), nor from a refused `P`. The second could not be noticed before the repair of finding 1.
- `resized` clears `_away` and `_due`: seen in what is asked for while the next `P` waits for the engine.
- `resized` clears `_want_whole` and `_tries`: **no message shows these two**, since the `P` that is wished then clears them too. Their tests look at the fields.

## 4: the guide

- After a refused `R`, a `P` is wished while `scale` is `null`, else a first whole.
- While `scale` is `null`, new pictures go as `P` and no `H` is sent; `R` is still allowed.

## Left as it is

Three quick changes of the interface's size end the saving. It was not among the spec's risks, and is now.

## How the tests were seen failing

- The tests for finding 1 were written first: five failed before the repair.
- Then each rule was broken alone, also three about the threads. Each was noticed.

## Test results

- Parts, asking, the check strip, the host process, inputs (`test_engine.py`, `test_browser_share.py`), host, engine, state and the fixed-sleeps check, `-n 2`: **1010 passed**. Their timing tests, in one process: **18 passed**.
- Before that, once, every test file that names `PushInput`: 3,572 passed, 3 skipped, 1 failed. The failure was the fixed-sleeps check, about a wait in a new test; that wait is changed.
- `check-rules leafpeek/` exits 0; `tcw validate`: 0 errors.
- Not run: the full suite, Windows.
