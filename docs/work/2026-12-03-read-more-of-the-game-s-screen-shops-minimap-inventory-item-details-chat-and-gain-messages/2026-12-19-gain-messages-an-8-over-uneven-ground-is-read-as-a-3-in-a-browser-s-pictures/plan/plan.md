# Plan: refuse a digit that could be another one

The rule and its numbers are in the spec, "Advised: compare only the pixels in which two digits differ". The tests pass after each step.

The branch `item-second-try` changes the item part of the same file. So the code stays in one new function beside `_phrase`, the tests in a file of their own, and the documents get paragraphs of their own.

## Steps

1. **Tests that fail today,** in a new file `tests/test_gain_digits.py`:
   - the 60 cases of criterion 1 are not read: EXP 8, 518, 85 and 68844 with 3, 4 or 5 pixels of an 8 a little too dark, exact and from a browser at the four starts;
   - 85 mesos over made ground, sent at normal size, is never read as 35;
   - a line of each kind with 3s and 8s is still read right, in each way;
   - a 3 with bright pixels beside it that cast no shadow is still read as a 3.
   - Proof: the first two fail, the other two pass.
2. **The rule,** in `leafpeek/builtin/gain_messages.py`:
   - a function that says whether a digit could be another one, with its three numbers as named constants, and the pixels in which the digits differ worked out once per font set;
   - one condition more in `_phrase`, after today's check.
   - Proof: all tests of step 1 pass, and so do the existing tests of the messages, with no number in them changed.
3. **The comparison with today's reading,** with scripts outside the repository: all recorded message areas, exact and at the four starts at double and normal size; a fresh set of 24,000 made lines (criteria 2 to 4); and
   the real pictures from Chrome on Windows of 2026-12-19. Each difference goes into the implement round, without names.
4. **Records and documents** (below).
5. **The time,** last, old and new in turns. The computer is not quiet, so only the ratio counts.

## Documentation Sync

- `docs/design.md` **[Design-Decision]:** a paragraph in section 8.4.
- `docs/release-notes/upcoming/2026-12-19-gain-messages-an-8-over-uneven-ground-is-read-as-a-3-in-a-browser-s-pictures.md` **[User-Visible]:** a note under Fixed.
- `docs/capabilities/helpers/gain-messages/tcw-capability.yaml`: its text on limits.
- `docs/compatibility.md` **[Compatibility]:** the row for messages from Chrome on Windows, as a reader's limit from a browser changes.
- No other entry fires: no command, setting, event or interface changes.

## Verification

- The test files that use the messages: `test_gain_digits`, `test_gain_messages`, `test_gain_checks`, `test_gain_lit_letters`, `test_gains_names`, `test_gains`, `test_browser_gains`, `test_windows_fonts` and `test_font_sets`.
- `python -m leafpeek check-rules leafpeek/` and `tcw validate`.
- Not checked by tests: the recordings and the real pictures, which stay in the owner's data folder (step 3).
