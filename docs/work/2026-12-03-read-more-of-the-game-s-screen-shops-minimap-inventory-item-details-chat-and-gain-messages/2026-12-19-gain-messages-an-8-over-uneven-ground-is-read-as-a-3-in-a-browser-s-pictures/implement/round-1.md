# Implement, round 1

Branch `eight-three`, worktree `.claude/worktrees/eight-three`. Code in commit 1af848f7, on top of main at bc2a4d6b. Merging is left to whoever moves the item on.

## What was done

1. **Tests first,** in `tests/test_gain_digits.py`. Without the rule 62 of its 139 cases failed: the 60 of criterion 1, and 85 mesos over brown ground read as 35 at two starts. The other 77 guard lines that must still be read.
2. **The rule:** `_could_be_another` and one condition in `_phrase` (`leafpeek/builtin/gain_messages.py`). The line is refused; no other digit is chosen. The item part of the file is not touched.
3. **Records and documents:** design section 8.4, the capability's text, the row for Chrome on Windows in `docs/compatibility.md`, and a release note.

## Against the criteria

| Criterion | Result |
|---|---|
| 1. The 60 made cases | none is read |
| 2. Recorded lines, own capture | 5,201 readings in 3,983 areas, items included: all the same |
| 3. 85 read as 35 | refused at both starts where it happened |
| 4. 24,000 fresh made lines | 82 wrong before, 1 now; 20 of 18,711 right exact lines lost (0.11 %) |
| 5. Existing tests | pass, no number changed |
| 6. Documents | written |
| 7. Item lines | the 489 recorded item readings are the same |

**The recorded lines as from a browser:** 14,038 EXP and meso readings at double size are the same at all four starts. At normal size 2 of 6,601 changed, and both are the 35.

**Fresh made lines in detail** (a seed not used before):

| Picture | Wrong before | Wrong now | Right before | Lost |
|---|---|---|---|---|
| Own capture | 5 | 1 | 18,711 | 20 |
| Double size | 25 | 0 | 121,995 | 84 |
| Double size, ground at full resolution | 7 | 0 | 29,609 | 17 |
| Normal size | 45 | 0 | 26,379 | 0 |

The one that stays is party EXP 39 read as 33, in own capture at strength 0.7.

## Real pictures from Chrome on Windows

All 495 pictures of 2026-12-19 (three shares, double size, all lined up) were read before and after. The message area was found in each, and **none of them shows a message**: no line place ends in a bracket. So there is no
difference, and these pictures say nothing about the rule.

## Tests

- `test_gain_digits`, `test_gain_messages`, `test_gain_checks`, `test_gain_lit_letters`, `test_gains_names`, `test_gains`, `test_browser_gains`, `test_windows_fonts`, `test_font_sets`: **816 passed, 3 skipped** in 115 s. The 3 need
  the owner's 240 pictures from Windows.
- `check-rules leafpeek/` and `tcw validate` pass. The full suite was not run.

## Cost

Reading six messages takes about 1.12 times as long as before, 0.3 ms more. It was measured in turns on a computer that was not quiet (spec, "Cost").

## What the plan or spec got wrong

- The spec expected about 0.2 ms more, from a short try. The built code takes nearer 0.3 ms.
- The spec says that the cases that stay come from a strength estimated too high. That holds for most. A 3 that looks like a 0 at normal size does not fit it, and the cause of the new 39 read as 33 was not looked into.

## Still open

- The rule was never checked on a real browser picture with a message.
- Chrome on Windows names another colour conversion (smpte170m) than the one `tests/chrome_like.py` uses (BT.709, from the Mac). What that means for the messages was not looked at.
- The QA plan is in the spec and not yet posted as a comment.
