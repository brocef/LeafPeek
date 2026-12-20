# Implement round 1

Branch `own-short-form`, worktree `.claude/worktrees/own-short-form`, from main 9c24c92e.

## What was built

- **The rule** (`_the_one` in `leafpeek/builtin/gain_messages.py`). When several forms of names fit a line, each is looked up with
  `items.identify`. The line is read as the whole name when all of them are that one item. One form that fits is told as before.
- **A hidden beginning** is now looked for before every form that fits, not only the one read.
- **Records:** the `helpers/gain-messages` capability, `docs/design.md` 8.4, the Windows row of `docs/compatibility.md`, and a release
  note.

## What the request and earlier documents got wrong

- The request says about 8 names. It is **5**, with the Mac's letters: Blue, Green, Red and White Seraphis, and Summer Capris.
- Bloody Mantis, Umber Mantis and Dark Seraphis stay unread. Their shortened form can also be Bloody Mantis Pants, Umber Mantis Pants
  and Dark Seraphim.
- With the Windows letters no whole name had this fault, so nothing changes there for whole names.
- 67 shortened forms (Mac's letters) and 12 (Windows letters) had the same fault the other way round, such as "Battle Crossbo...".
  They are now read too.
- The earlier item lists 81 and 111 names that another name stops. Three on each list are wider than the message area, so no name
  fits them at all. The capability now says 76 and 111, counted as before.

## Before and after, line by line

| Lines | Letters | Lines | Read before | Read differently now | Newly read | Wrong |
|---|---|---|---|---|---|---|
| Every form of every name, dark ground | Mac's | 21,141 | 19,752 | 0 | 72 | 0 |
| Every form of every name, dark ground | Windows | 21,123 | 19,567 | 0 | 12 | 0 |
| Whole names, 4 grounds, 2 strengths, as a browser sends them | Mac's | 41,592 | 38,675 | 0 | 29 | 0 |
| Whole names, 4 grounds, 2 strengths, as a browser sends them | Windows | 41,592 | 38,452 | 0 | 0 | 0 |

In the first two rows "wrong" means any item but the one shown, and the 72 are the 5 names and the 67 shortened forms.

**Recorded pictures**, each read with both sets of letters. None reads differently, strength included, and no line is newly read:

- 51 pictures from Chrome in `browser-check`: 41 lines, 5 of them items (Mac's letters);
- the 60 crops of 2026-12-18 from Chrome on Windows: 130 lines, 8 of them items (Windows letters);
- 923 recorded frames, sent as a browser sends them: 1,153 lines, 256 of them items (Mac's letters).

## Tests

- New, in `tests/test_gain_messages.py`. 13 failed on the old code: the 5 names on dark and grey ground, a shortened form with both
  sets of letters, and Blue Seraphis on pale sky with a made table.
- The others expect a line to stay unread or never be wrong, so they pass on the old code. Each was seen failing with a rule taken
  out, in memory:
  - any whole name that fits is taken: 5 fail, among them the 3 names above and "Red Legolia Pan...";
  - only the read form's longer names are looked at: the hidden-beginning test fails.
- `test_gain_messages.py` and `test_gains.py`: 295 passed.
- `test_gains.py`, `test_browser_gains.py`, `test_items.py`, `test_browser_recordings.py` and `test_rules.py`: 219 passed, 3 skipped.
- `check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.

## Not done

- The 3 skipped tests need the owner's 240 pictures, which are on the Windows PC. They should be run there.
- The whole suite was not run; the orchestrator runs it.
- The QA plan is in the spec. It was not posted as a comment, as the orchestrator posts comments.
- No real picture of any of the 5 names exists, so they were only tried on made pictures.

## Autonomous decisions

- **Shortened forms are read as the whole name** when both fit. The order said to read a line when every fit stands for one item, and
  these do. The helper already told the full name for such a form.
- **The whole name must be among the forms that fit.** Two shortened forms of one item alone leave the line unread. This never
  happened on the lines above.
- **The hidden-beginning check covers every form that fits**, which is stricter than the order asked.
- **The made table of the tests** now replaces the table's index, so that `items.identify` sees it as well.
