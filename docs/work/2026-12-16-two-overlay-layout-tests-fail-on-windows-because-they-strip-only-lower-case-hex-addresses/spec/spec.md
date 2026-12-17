# Spec: the overlay layout tests strip a function's address in either case

## Capability changes

None. A test-only change: no capability, taxonomy term or product behaviour changes. `capabilities.yaml` declares no
changes.

## Problem

`tests/test_overlay_layout.py`'s helper `without_addresses` (`:1703-1705`) turns drawn shapes into text with the functions'
addresses taken out, so that two drawings can be compared:

```python
return re.sub(r"<function \S+ at 0x[0-9a-f]+>", "<function>", repr(found))
```

Two tests compare drawings through it: `test_a_wrapped_row_that_fits_is_drawn_as_the_same_row_without_wrap` (`:1748`) and
`test_a_card_closed_or_open_with_every_line_shown_draws_as_today` (`:1826`). The shapes hold functions, so each `repr`
holds `<function ... at 0x...>`, with an address that differs between the two drawings.

Python writes that address with the C library's `%p`. On macOS it is lower case; on Windows it is upper case. Run on Windows,
Python 3.14.10, 2026-12-17: `repr` of a function gives `<function f at 0x000001E4282B3A00>`; the helper's pattern leaves it
as it is, and the same pattern with `[0-9a-fA-F]` gives `<function>`. So on Windows the addresses stay in, and the two
texts differ. Both tests fail on `origin/main` b5e334f3 (`pytest tests/test_overlay_layout.py -k "wrapped_row_that_fits or
every_line_shown_draws_as_today"`: 2 failed). They pass on the Mac (the request). An address made only of digits would
still match the lower-case pattern, so a Windows run can pass by chance.

### Sweep

Repository-wide, for patterns that match hexadecimal in lower case only, and for tests that compare `repr` text:

- `rg -n -e '0x\[0-9a-f\]' -e '\[0-9a-f\]\+' -e '\[a-f0-9\]' -e 'at 0x' leafpeek tests web/library/src` finds this
  helper and `leafpeek/tables/seen.py:20` (`FINGERPRINT = re.compile("[0-9a-f]+")`). That one reads names made by
  `leafpeek.builtin.slots.fingerprint`, which is `hashlib.sha256(...).hexdigest()[:16]` (`slots.py:137-139`), lower case
  on every system. It is not a defect.
- `tests/test_task_folders.py:183` (`[0-9a-f]{7,}`) matches a git commit id in the header of
  `leafpeek recording task-folders`. Git writes commit ids in lower case on every system. It is not a defect either.
- No other test compares the text of a `repr` (`rg -n "repr\(" tests` with an `assert` or `==` on the same line finds
  none), and none matches an object's or a function's address (`object at`, `function ... at`).

So the defect is in this one helper.

## Goals

1. `without_addresses` takes out a function's address whatever the case of its letters.
2. The two tests pass on Windows on every run, and still pass on the Mac.

## Non-goals

- Changing what the two tests compare, or the shapes they draw.
- Taking addresses out of anything but functions (`<function ... at 0x...>`). Today's shapes hold no other object whose
  `repr` has an address; a test that meets one fails and shows it.
- `leafpeek/tables/seen.py`'s `FINGERPRINT` (Sweep).

## Design

**D1.** The helper's pattern becomes `r"<function \S+ at 0x[0-9A-Fa-f]+>"`. Nothing else in the helper changes.

**D2. A test of the helper itself**, so that the case is checked on every system and not only where Python writes capitals:
`without_addresses` of a list holding two texts in the shape Python writes, one with a lower-case address and one with an
upper-case address, gives `<function>` for both. The test builds the texts itself, since the Mac never writes capitals.
Because `repr` of a `str` adds quotes, the test passes objects whose `repr` is that text (a small class with `__repr__`),
not strings.

## Acceptance criteria

1. On Windows, `pytest tests/test_overlay_layout.py -k "wrapped_row_that_fits or every_line_shown_draws_as_today"`
   passes (2 passed), and passes again in each of 5 runs in a row.
2. A new test in `tests/test_overlay_layout.py` checks D2: objects whose `repr` is `<function f at 0x7f3a2b1c>` and
   `<function g.<locals>.h at 0x000001E4282B3A00>` both come out as `<function>`. It fails with today's pattern (on every
   system) and passes with D1's.
3. The rest of `tests/test_overlay_layout.py` passes unchanged.
4. The full suite passes on Windows, with any failure that is already on `origin/main` named in the implement round.
5. `leafpeek check-rules leafpeek/` exits 0 and `tcw validate` reports no errors.

## Risks

- **None for players**: only a test file changes.
- **Another object with an address in its `repr`** may enter the shapes later. The test comparing drawings then fails on
  every system, which shows it; no change here hides it.
