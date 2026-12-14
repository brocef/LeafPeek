# Spec: the two copies of the letter-grouping code say how they differ, and stay where they are

Written 2026-12-14 with the owner away, and rewritten the same day after the reviews of the first version (see "Alternatives
considered" and the review comment of 2026-12-14). Line numbers are at commit bf43ec1.

## Capability changes

None. No capability record changes, and no taxonomy term is added, changed or removed. `tools/description-font` keeps its
text, including "Letters that touch (tt in Attack) are set aside", which stays true.

## Problem

Two commands learn letters from pictures, and the code that cuts a line into words (`_words`) and groups each word's pieces
of ink into letters (`_groupings`) exists twice:

- `leafpeek/tools/minimap_font.py`: `_words` (81-98), `_same` (101-102), `_units` (105-109), `_groupings` (112-136).
- `leafpeek/tools/description_font.py`: `_words` (64-81) and `_groupings` (87-102). The bold-letters plan says these were
  copied from minimap-font's on purpose.

No third copy exists (searched for `combinations(range`, `key=lambda i: -gaps`, `def _words`, `def _groupings` and every
caller of `columns(` in `leafpeek/` and `tools/`).

The request asked for one shared helper so that a fix is made once. Comparing the copies line by line shows that they
share only about 15 lines (the test that the spaces are the widest gaps, the loop that cuts the line into words, and the
loop over `combinations`), and differ in four ways that change results, plus the shape of what `_groupings` returns:

| | minimap-font | description-font |
|---|---|---|
| **W1. Too few pieces** | refused only when the *whole line* has fewer pieces than its letters less one per word (87) | refused when *any word* has fewer pieces than its letters (79-80) |
| **W2. Fewer gaps than spaces** | not refused: the line is cut at every gap it has, giving fewer words than the text (89-97) | refused (72) |
| **G1. Touching pairs** | with `pairs=True`, one adjacent pair may be one entry of one piece (`_units`, 105-109; rules 123-126) | never |
| **G2. A new letter with a known pair's ink** | refused whenever `known` holds a two-letter entry (131-133) | never checked |
| **What `_groupings` returns** | `(inks, gaps)` (136) | a list of `(letter, first column, one past the last)` (100) |

W1, G1 and G2 are deliberate: minimap titles have letters that touch (the Wa of Warning), and description-font does not
learn touching letters yet. W2 is a side effect of minimap-font's W1 allowance; it cannot be reached through the minimap
command with any of the 364 titles in the maps table, but can be reached by calling `learn` or `_words` directly, where the
words left over are silently dropped.

The minimap `_words` docstring also says "Each word may have one piece fewer than its letters", but line 87 checks the
whole line, not each word.

The real risk is not that a fix has failed to reach the other copy (the history shows none has: the touching-pair rules
were added to minimap-font only because only its titles need them), but that someone fixing one copy does not know the
other exists, or does not know which differences are on purpose.

## Goals

1. Above each copy's `_words` and `_groupings`, a short plain-language comment names the other file's copy, gives the
   comparison table above (W1, W2, G1, G2, and what `_groupings` returns), says that the differences are deliberate (W2
   being a side effect, to be fixed by its own item), and says that a fix to the shared part (the widest-gap test, the cut
   loop, the `combinations` loop) must be made in both copies.
2. The minimap `_words` docstring says what the code does: the allowance for touching letters is checked over the whole
   line, and a line with fewer gaps than spaces is cut at every gap it has.
3. Two follow-up items are filed: the merge, tied to description-font learning touching letters; and the W2 and empty-word
   fixes.

## Non-goals

- Moving or merging any code. Every line of code stays as it is.
- Changing any behaviour, including W2 (filed separately).

## Design

Comments and one docstring only, in `leafpeek/tools/minimap_font.py` and `leafpeek/tools/description_font.py`. The table
in each file is written from that file's side ("here" and "there"), so it reads the right way round wherever it is found.
The full table sits above `_words`; above `_groupings` a two-line comment points at it and at the other copy.

## Acceptance criteria

1. Each file has the comparison comment above `_words` and the pointer comment above `_groupings`, each naming the other
   file.
2. The minimap `_words` docstring no longer says each word may have one piece fewer; it says the check is over the whole
   line, and describes W2.
3. `git diff` of `leafpeek/` shows only added or changed comment lines and docstring lines: no code line changes.
4. `tests/test_minimap_font.py` and `tests/test_description_font.py` pass unchanged; `leafpeek check-rules leafpeek/` exits
   0; `tcw validate` reports no errors.
5. The two follow-up items exist: (a) medium priority, description-font learns touching letter pairs and the two tools then
   share one helper, stating the three conditions from Codex's review; (b) low priority, minimap-font refuses a line with
   fewer gaps than spaces and both tools refuse an empty word with a message.

No characterisation test is needed: no code line changes, so no behaviour can change. Criterion 3 is the proof.

## Alternatives considered

- **Do nothing.** Rejected: the copies give no sign that the other exists, and the minimap docstring is wrong. A reader
  fixing one copy has no way to learn about the other or about which differences are deliberate.
- **The full merge** (the first version of this spec: a shared module `leafpeek/tools/letter_groups.py`, switches for W1,
  W2, G1 and G2, and a characterisation test with an expected-results file). Rejected for now, for these reasons:
  - no fix has ever failed to reach the other copy;
  - all four differences are deliberate or side effects of deliberate ones, so the shared module would be mostly switches
    around about 15 shared lines;
  - the characterisation test's expected file, recording full ink pictures for every grouping, would be over 1 MB;
  - Codex found three defects in that plan: the description-font wrapper took a copy of `known` when called, while today's
    generators read it as they go, which changes behaviour for a caller that changes `known` while iterating; exceptions
    were not to be recorded by type and message; and the expected file was to be written by a script outside the tests'
    guarded harness (`tests/conftest.py`);
  - the natural time to merge is when description-font learns touching pairs (the tt of Attack): then G1 and G2 mostly
    stop being differences, and the shared part grows. That is follow-up item (a), which carries Codex's three points as
    conditions.

## Decisions taken without the owner

- **The smaller version.** The orchestrator decided on 2026-12-14 to take the adversarial spec reviewer's smaller version:
  comments, the docstring fix, and two follow-up items.
- **W2 is called a side effect, not deliberate.** It drops words silently and is filed as a defect (item b), so the comment
  says so rather than calling it on purpose.
