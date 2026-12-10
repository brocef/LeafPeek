# Plan: Names font: check each letter's left and right empty columns against other players' name tags

The measurement is done (spec, Measurement) and found nothing to correct, so the plan only pins and records it. Three
steps; the tests pass after each.

## Steps

1. **Pin the confirmed end spacings in tests.** In `tests/test_names_font.py`:
   - widen the module docstring to name this item as well, and repeat its rule: only single characters, pairs of two
     characters, "1 f" and numbers come from the recordings, never a name;
   - add `test_the_end_spacings_confirmed_by_the_game`, with two literal dictionaries, character to number: `BEFORE` for
     `0 1 2 3 4 5 6 7 9 A B C D E F G H J K L M N O P R S T V W X Y Z a b c d e f g h i k l m n o p q r s t u v w x y z
     ' + , - . :`, and `AFTER` for the same characters without `X`. Copy each value from
     `leafpeek/builtin/templates/names.json` as it stands at commit d73b861 (the font was measured as it was then), and
     assert `{c: font().glyphs[c].before for c in BEFORE} == BEFORE` and the same for `after`. Its docstring says the
     values were fixed by the left and right margins of 2 columns in 57 name tags and carried across exact pairs in tags
     and player shop lines (2026-12-10), and that Q, U, j, 8 and the `after` of X were not seen;
   - add `test_the_gaps_after_a_1_are_the_game_s`, parametrized `("1 f", [6])` and `("1,", [4])`, measured as
     `test_the_gaps_around_v_and_j_are_the_game_s` does (with `columns(font().draw(text))`).

   Done when `.venv/bin/pytest -q tests/test_names_font.py` passes, and fails when `f`'s `after` in `names.json` is
   set to 0 or `1`'s to 2 (try each by hand, then put the file back and check `git diff --quiet
   leafpeek/builtin/templates/names.json`). Spec criteria 2, 3, 4.

2. **Record the check in the design.** In `docs/design.md` section 9 ("Two kinds of text in the game"), after the
   paragraph that begins "The installed game also ships a font of its own", add a paragraph: other characters' and
   monsters' name tags are this font in white on a box 16 rows high that darkens what is behind it to 3/8, sized to the
   text's advance plus 4 columns, the text's first letter's space beginning 2 columns in; checked on 2026-12-10 across
   6,741 frames (57 tags agreeing, none disagreeing), every character seen has its left and right empty columns fixed,
   which the seller centring check relies on; Q, U, j and 8 at either end and X at the end were not seen. Done when the
   paragraph is there and holds no name. Spec criterion 5.

3. **Name the unconfirmed letters in the capability.** Read `docs/capabilities/reading/player-shops/tcw-capability.yaml`
   just before changing it (other items edit it), and set its Gaps with
   `tcw capabilities set reading/player-shops --field Gaps=...`, keeping the text exactly as it stands then and adding,
   after "a name the game centres with other rounding is left unread.", the sentence: "Each letter's empty columns at a
   name's ends were checked against other characters' name tags, except Q, U, j and 8 (at either end) and X (at the
   end), which were not seen: a seller whose name begins or ends with one may be left unread." Status stays Partial.
   Done when `tcw validate` is clean. Spec criterion 6.

## Documentation Sync

- `CLAUDE.md` and `AGENTS.md` declare no documentation entries, and `tcw work docs` reports none.
- `docs/design.md`: step 2.
- Capability `reading/player-shops`: step 3.
- `docs/recordings.md`, `README.md`: nothing about the font's spacing; no change.

## Verification

- Run `.venv/bin/pytest -q` (in the background; several minutes) and `.venv/bin/leafpeek check-rules leafpeek/`; both
  must pass (spec criterion 7).
- `git diff --stat` touches only `tests/test_names_font.py`, `docs/design.md`, the capability record and this item's
  folder (spec criterion 1).
- The measurement itself cannot be a test: it needs the recordings, which show other players' names and stay out of the
  repository. Its numbers are in the spec. To repeat it on new recordings, follow the spec's "Finding the tags" and take a
  disagreement as real only when at least two sightings agree on it and a look at the pixels shows the box's own edge (dark
  background beside a box makes it look wider).
- No owner capture is needed. A Free Market capture showing a name tag that begins or ends with Q, U, j or 8, or ends with
  X, would close the remaining gap; it can be checked whenever one turns up.
