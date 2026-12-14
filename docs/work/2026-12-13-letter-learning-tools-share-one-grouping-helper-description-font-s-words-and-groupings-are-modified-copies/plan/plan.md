# Plan: the two copies of the letter-grouping code say how they differ

Follows the spec (`spec/spec.md`). The base is origin/main at bf43ec1. No code line changes.

## Step 1. The comparison comments

**Changes** `leafpeek/tools/minimap_font.py` and `leafpeek/tools/description_font.py`, comments only.

- Above `_words` in each file: a comment naming the other file's `_words` and `_groupings`, naming the three shared parts
  (the widest-gap test, the cut loop, the `combinations` loop), giving the table of W1, W2, G1, G2 and what `_groupings`
  returns, written as "here" and "there" from that file's side, saying why W1, G1 and G2 exist, that W2 is a side effect to
  be fixed by its own item, that a fix to a shared part must be made in both, and that the two become one helper once
  description-font learns touching letters.
- Above `_groupings` in each file: two lines pointing at the table and at the other copy.

## Step 2. The minimap `_words` docstring

**Changes** the docstring of `minimap_font._words`: replace "Each word may have one piece fewer than its letters, for two
that touch" with what line 87 checks (the whole line may have fewer pieces than its letters less one per word, so one word
may be short by more than one piece if another is not) and add W2 (a line with fewer gaps than spaces is cut at every gap
it has).

## Step 3. The follow-up items

`tcw work new` for (a), medium priority, "description-font learns touching letter pairs (the tt of Attack), and the two
letter-learning tools then share one grouping helper", referencing this item and stating Codex's three conditions (read
`known` as the generator goes, not from a copy taken up front; record exceptions by type and message; generate any
expected file inside the guarded test harness and keep it small: function-level cases, groupings as placements plus
counts); and (b), low priority, "minimap-font refuses a line with fewer gaps than spaces (W2 silently drops words) and both
letter tools refuse an empty word (a double space) with a message instead of a traceback".

## Step 4. Checks

- `git diff -U0 origin/main -- leafpeek/` shows only comment lines (starting with `#`) and docstring lines.
- `PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_minimap_font.py tests/test_description_font.py`
  passes.
- `PYTHONPATH=$PWD .venv/bin/leafpeek check-rules leafpeek/` exits 0.
- `tcw validate` reports no errors.

## Documentation Sync

`CLAUDE.md` has no Documentation Sync section and the project declares no documentation entries. `docs/design.md` does not
describe these functions' internals, and no decision about either tool changes, so no document changes.

## Verification (what the tests cannot check)

Nothing: no code line changes. The Windows PC needs no run for this item, for the same reason.
