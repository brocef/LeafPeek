# Implement round 1

The first round. There is no rejection to answer.

## What was done

**Step 1: the tests that show the defect (commit b8ecd42).** These went into `tests/test_shop_covers.py`:
- `test_the_report_s_row_reads`, with both font sets. It draws the report's row ("Painting of Zombie Mush...", "1 for 249,999
  mesos"). It puts row-1's item picture in the slot, because a slot showing only background reads no count. It pastes row-3's
  piece of the description box (the box's first ten columns) right after the name's last ink. With the Mac's letters that
  last ink is at column 146, as in the report.
- `refused_cases`:
  - The loops now stop at the last dot and the last ink of "mesos".
  - It gained a case where a black outline touches a whole name's last letter.
- `test_a_cover_after_the_text_is_read` gained four read cases:
  - a plain block right after the last dot;
  - a plain block right after the price's last "s";
  - a black outline that touches the last dot;
  - a column the colour of the ink that looks like a fourth dot, three columns after the last dot.

The report test and the first two read cases failed on today's code. Both runs of each failed:
`4 failed, 2 passed` for `-k "report or refused or after_the_text"`.

**Step 2: the rule (commit 72647f9).** In `leafpeek/builtin/player_shop.py`, the old test for whether a text is complete
moved, unchanged, into `_complete(ink, edge, price)`. When ink is in the column just before the cover, `_row_line` first
reads the line without that column. Only when that gives None does it read the line with the column included. The comment
at that branch states why the second reading is safe. The module docstring's sentence about the outline is rewritten.

**Step 3: the wider sweeps (commit b8ecd42).**
- `real_covers` now also uses the three description pieces. It uses the price line's rows when sweeping prices.
- New test: `test_the_hand_round_a_shortened_name_s_dots_never_gives_a_wrong_line`. It places all seven hand forms at every
  height from 31 rows above the line to 10 below. At each height, the hand's leftmost pixel within the line goes at every
  column from 6 before the first dot to 3 after the last. Per font set that is 36,704 placements with the Mac's letters and
  36,456 with the Windows letters. 4,896 of them read.
- A shared fixture, `cached_text`, and a helper, `sample_names`, replace the cache that used to sit inside the sweep. The two
  sweeps together take about 48 seconds for both font sets, within the budget.
- I broke the rule on purpose, so that the second reading accepted any text. Six tests went red:
  - both runs of `test_a_cover_that_could_hide_a_letter_is_refused`;
  - both runs of `test_real_covers_never_give_a_wrong_line`;
  - both runs of the new hand sweep.

  I then put the rule back.

**Step 4: records, replay and checks (commit 72647f9).**
- The Gaps in `docs/capabilities/reading/player-shops/tcw-capability.yaml` gained the new wording from the spec.
  `description.md` is unchanged: its wording ("after a name shortened with '...', after a whole 'N for P mesos'") is still
  true.
- Mac replay (criterion 5): a scratch script read all 6,841 frames in `~/LeafPeekData/recordings`, read-only. It compared the
  old `_row_line` from `origin/main` with the new one on every line. Output: `frames 6841 covered lines 97 changed 0`.

## Test results (commands run just now)

- `tests/test_shop_covers.py tests/test_player_shop.py`: `163 passed in 188.21s`. Both sweeps printed their counts:
  - the real-covers sweep read 17,517 lines with the Mac's letters and 17,521 with the Windows letters, against 17,465 and
    17,469 before the change;
  - the hand sweep read 4,896 placements with each font set, the same number as before the change.
- Full suite (`PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`): `2 failed, 3076 passed, 46 skipped`.
  - `test_minimap.py::test_speed` is a timing test, and the run shared the machine with other builders. Run alone with
    `test_tasks.py`, it passed: `1 failed, 80 passed`, and the one failure is the next item.
  - `test_tasks.py::...[shop-identical-pages.yaml]` fails on this branch's base. That task file names a work item at its old
    place, before the backlog moved it. `origin/main` has fixed it since (fed8933), and this branch does not touch `tasks/`.
- `leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- The spec's criterion 2, as first written, listed "a black outline touching the last dot" as a case that must be refused.
  It reads "Gold Moon Sh..." under today's code and under the new rule. The first reading leaves the outline out, and the
  dot before it is whole, so that is the true text. I moved it to the read cases (spec and plan corrected in b8ecd42). The
  spec reviewer found the same thing.
- Plan step 1 first allowed for a slot of plain background. That slot reads no count, so the test uses row-1's item picture
  instead (spec and plan corrected).
- After the spec review I made these corrections (c0f6ec3):
  - The spec now names the description box's edge colour as an alternative, and says why it was not chosen.
  - Plan step 1 names which two read cases fail on today's code.
  - Plan step 3 gives the hand sweep a time budget, and says that the description pieces are cut at the line's end.

## Spec review (one round, adversarial-spec-reviewer)

Verdict: proceed. It found the rule sound. It checked the font facts again, and it ran its own sweep of the hand around the
dots: 0 wrong readings out of more than 49,000 that read.

Accepted:
- Criterion 2's outline case: fixed, as above.
- Step 1's "done when": fixed.
- The hand sweep's time budget: fixed.
- The description piece cut at the line's end: fixed (`described` already cut it).
- The colour alternative: it is now named in the spec, with the reason it was not chosen.

The reviewer also reported that `player_shop.py` had a second reading that accepted any text. That was my deliberate break
(plan step 3), seen in the middle of that step. I put the rule back before any commit, and the committed file has
`_complete(ink, edge, price)` (checked with `git show HEAD:leafpeek/builtin/player_shop.py`). I rejected nothing.

## Records changed

- `docs/capabilities/reading/player-shops/tcw-capability.yaml` (Gaps).
- No taxonomy change.

## Autonomous decisions

- **The rule**: first read without the column, then, only if that gives None, read with it included. I chose this over
  telling covers apart by their colours, or by whether a dark column goes on above and below the line. It needs nothing
  known about the cover, it keeps every reading of today, and the font argument limits what it can add. The sweeps check
  that argument.
- **Prices too**: a price's last "s" right against a cover with no outline is read by the same rule. The request was about
  names, but the same argument covers prices, and a price line is always "N for P mesos".
- **The report's case was built from drawn letters**, with row-3's real description piece from the Windows crops, because
  the report's frame is gone. No collection task was added. The Mac replay and both font sets cover the rest, and QA's
  scenario 1 checks the real game.
