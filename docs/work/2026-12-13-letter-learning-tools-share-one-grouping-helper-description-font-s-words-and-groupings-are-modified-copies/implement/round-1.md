# Implement round 1

Done on the Mac on 2026-12-14, on branch `build-letters` (from `plan-letters`, rebased on origin/main at bf43ec1), following
the spec and plan as rewritten after the plan reviews (review comment of 2026-12-14 19:24:28).

## Step 1: the comparison comments

Above `_words` in `leafpeek/tools/minimap_font.py` and in `leafpeek/tools/description_font.py`: a comment naming the other
file's copy, the three shared parts (the widest-gap test, the cut loop, the `combinations` loop), the table of W1, W2, G1, G2
and what `_groupings` returns, written as "here" and "there" from that file's side, why W1, G1 and G2 exist, that W2 is a
side effect to be fixed by its own item, that a fix to a shared part must be made in both copies, and that the two become one
helper once description-font learns touching letters. Above `_groupings` in each file: a two-line pointer to the table and
the other copy.

## Step 2: the minimap `_words` docstring

It no longer says "Each word may have one piece fewer than its letters". It now says the allowance is checked over the whole
line (one word may be short by more than one piece if another is not), and that a line with fewer gaps than spaces is cut at
every gap it has (W2).

## Step 3: the follow-up items

- (a) `leafpeek.work/2026-12-14-description-font-learns-touching-letter-pairs-the-tt-of-attack-and-the-two-letter-learning-tools-then-share`,
  medium priority, referencing this item and carrying Codex's three conditions.
- (b) `leafpeek.work/2026-12-14-minimap-font-refuses-a-line-with-fewer-gaps-than-spaces-w2-silently-drops-words-and-both-letter-tools-refuse`,
  low priority.

## Step 4: checks, run just now

- `git diff -U0 -- leafpeek/`, filtered to changed lines that do not start with `#`: only the two old and four new lines of
  the minimap `_words` docstring. Every other changed line is a comment. As a second check, the syntax tree of each file
  (Python's `ast`, with docstrings blanked) is identical before (origin/main) and after: `True` for both files.
- `PYTHONPATH=$PWD /Users/brian/Projects/LeafPeek/.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_minimap_font.py tests/test_description_font.py`:
  40 passed.
- `PYTHONPATH=$PWD /Users/brian/Projects/LeafPeek/.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- `git diff --check`: clean.

## What the plan or spec got wrong

- The first spec and plan (the full merge) were replaced, as the review comment records. Nothing in the rewritten plan
  turned out wrong while doing it.
- The request written for item (a) first said "the callers add letters while they iterate" as the reason to read `known`
  lazily. That is not true today: minimap `learn` takes each `_groupings` result as a whole list, and description `_fits`
  passes a fresh dictionary to each call. Corrected before committing to say no caller does that today, but the merged
  helper must keep reading `known` as it goes.

## Records changed

No capability or taxonomy record changes (spec, Capability changes). Spec and plan rewritten; two comments added (the
review findings and decision, and a QA plan that replaces the one written for the full merge); two new items filed.

## Documentation Sync

`CLAUDE.md` has no Documentation Sync section and the project declares no documentation entries; `docs/design.md` does not
describe these functions' internals. No document changes.

## Rejections answered

None by round file: this is the first implement round. It answers the plan reviews recorded in the comment of 2026-12-14
19:24:28 (Codex REJECT, adversarial spec reviewer NOT READY).

## Autonomous decisions

- **W2 is called a side effect, not deliberate**, in the comments and the spec. The brief asked for the differences to be
  called deliberate; W2 silently drops words and is filed as a defect (item b), so calling it deliberate would mislead the
  next reader. W1, G1 and G2 are called deliberate.
- **The full table sits above `_words` only**; above `_groupings` a two-line pointer refers to it, so the table is not
  written four times.
- **The table is written from each file's side** ("here" and "there"), so it reads correctly wherever it is found.
- **A new QA plan comment** replaces the one written for the full merge, whose dry-run scenarios no longer apply.
- **The request of this item is left as written**: it records what was asked; the spec says why less is done.
