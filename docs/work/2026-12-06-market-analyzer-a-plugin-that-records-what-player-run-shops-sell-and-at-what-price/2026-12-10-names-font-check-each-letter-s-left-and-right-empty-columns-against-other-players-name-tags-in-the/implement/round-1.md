# Implement round 1

## What was done

1. **Tests** (`tests/test_names_font.py`). The module docstring now names this item as well and repeats its rule: only
   single characters, pairs of two characters, "1 f" and numbers come from the recordings, never a name. Added
   `test_the_end_spacings_confirmed_by_the_game`, with literal `BEFORE` (63 characters: `0 1 2 3 4 5 6 7 9 A B C D E F G H
   J K L M N O P R S T V W X Y Z a b c d e f g h i k l m n o p q r s t u v w x y z ' + , - . :`) and `AFTER` (the same 62
   without `X`), each value copied from `leafpeek/builtin/templates/names.json`. That file has not changed since d73b861
   (`git diff --stat d73b861 HEAD -- leafpeek/builtin/templates/names.json` prints nothing), so the values are the measured
   ones. The key sets were checked against the plan's list by a script. Added `test_the_gaps_after_a_1_are_the_game_s`,
   parametrized `("1 f", [6])` and `("1,", [4])`, measured as the V and J gap test does.
2. **Design** (`docs/design.md` section 9). After the paragraph on the game's own fonts, a paragraph on name tags: names
   font in white, box 16 rows high with rounded corners, darkening to 3/8, advance + 4 wide, text 2 columns in on each side;
   the 2026-12-10 check (6,741 frames, 57 tags agreeing, none disagreeing); that it fixes every seen character's end
   spacing, which the seller centring check relies on; Q, U, j and 8 at either end and X at the end unchecked; and how to
   repeat the check (two agreeing sightings, look at the box's own edge). It holds no name.
3. **Capability** `reading/player-shops`. Read just before the change, then set with `tcw capabilities set
   reading/player-shops --field Gaps=...`: the old text kept exactly, with the plan's sentence added after "a name the game
   centres with other rounding is left unread." A script confirmed the new Gaps is the old one with only that sentence
   inserted, and that Gaps is the only field changed; Status stays Partial. `tcw` re-wrapped the YAML lines, so the diff
   looks larger than the change.

## Guard tests: pass before and after, and fail when a spacing is wrong

No letter is wrong, so these tests pass both before and after this change and could not be watched going red on the real
font. To show they guard it, a scratch script (outside the repository) copied `names.json` into the scratch folder,
changed one value, pointed `leafpeek.engine.glyphs.TEMPLATES` at the copy in a fresh process and ran the two tests; the
repository's `names.json` was never edited (`git diff --quiet leafpeek/builtin/templates/names.json` succeeded after):

- `f`'s `after` set to 0: `test_the_end_spacings_confirmed_by_the_game` failed with `{'f': 0} != {'f': -1}`.
- `1`'s `after` set to 2: it failed with `{'1': 2} != {'1': 3}`, and `test_the_gaps_after_a_1_are_the_game_s["1 f"]`
  failed with `[5] == [6]`.

## Test results (run just now)

- `.venv/bin/pytest -q tests/test_names_font.py`: 19 passed.
- `.venv/bin/pytest -q`: 1821 passed, 4 skipped in 507.04s.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- `git status --short`: only `tests/test_names_font.py`, `docs/design.md`,
  `docs/capabilities/reading/player-shops/tcw-capability.yaml` and this item's folder. `names.json`, `glyphs.py`,
  `player_shop.py` and `tests/test_player_shop.py` are untouched (spec criterion 1).

## What the plan or spec got wrong

- The plan's step 1 says to try each broken value "by hand" in `names.json` and put the file back. That was done on a
  scratch copy instead, because other agents run tests in the same working tree and a temporarily wrong font there could
  fail their runs. The result is the same.
- The plan's Verification says to run the full suite in the background; it was run in the foreground, as asked.
- Otherwise nothing: the values in `names.json` matched the spec's measured findings (`f` before 0 and after -1, `1` after
  3, `M` after 2), and "1 f" and "1," drew with gaps 6 and 4 as the spec says.

## Records changed

- Capability `leafpeek.capabilities/reading/player-shops`: Gaps gains one sentence; Status stays Partial (as declared in
  this item's `capabilities.yaml`). No taxonomy change.

## Documentation Sync

`CLAUDE.md` and `AGENTS.md` declare no documentation entries and `tcw work docs` reports none. `docs/design.md` was updated
(step 2); `docs/recordings.md` and `README.md` say nothing about the font's spacing and were left alone.

## Rejections answered

None: this is the first round. The comment of 2026-12-10T16:39:59Z (include `f` and `1`) is answered by the `f` and `1`
values in `test_the_end_spacings_confirmed_by_the_game` and by `test_the_gaps_after_a_1_are_the_game_s`.
