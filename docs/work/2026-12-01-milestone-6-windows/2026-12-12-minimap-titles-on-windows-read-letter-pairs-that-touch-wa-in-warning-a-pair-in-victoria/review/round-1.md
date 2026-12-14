---
verdict: accepted
judges: 1
---

# Review round 1

The code at fc4ab50 (implement round 1, plus fixes made during this review). The author did not review it. Three reviewers
read it, none of them the implementer:

- a tcw:reviewer on the Windows PC;
- Codex, read-only, for the Mac session;
- the Mac session's adversarial code reviewer.

## Checks run on fc4ab50

- Windows whole suite: 2389 passed, 249 skipped, 1 failed. The failure is
  `test_processes::test_a_detached_program_outlives_the_group_of_the_program_that_started_it`. It is a Windows bug filed as
  its own item (2026-12-13-windows-a-detached-program-dies-...); it fails on main too and is unrelated to this change.
- Mac whole suite (lp-mac): 2610 passed, 46 skipped, 0 failed.
- `test_minimap.py`, `test_minimap_font.py`, `test_windows_fonts.py`: 94 passed, 48 skipped.
- `leafpeek check-rules leafpeek/`: exit 0.

## Criteria

1. **Met.**
   - `readings` adds `len(c) - 1` None gaps per entry (minimap.py:194-200), so later gaps never shift.
   - `fitting` accepts None only where the text has no space.
   - Letters are compared through `alike` on both sides. The `len(c) == 1` filter was removed after review: once fix 1
     below holds, no pair can be a group's head.
   - Tests: "W arning Street" puts the space inside the pair; it fails if `fitting` accepts a space at a None gap.
     `test_a_pair_s_letters_are_compared_through_alike` fails without the reading side's mapping.
2. **Met.** A pair reads only as itself and separate letters only as themselves, checked by a drawn test. It is a lasting
   check: it passed before this change too.
3. **Met.**
   - `_words` allows one piece fewer per word.
   - Pairs are tried only when no plain grouping fits. A pair must be one piece, unlike any known letter, and wider than
     each of its known letters. Each of the three rules has a test on `_groupings` that fails without it.
   - Nothing fitting, even with a pair, still stops the run and writes nothing; Codex checked this with a write spy.
4. **Met, as amended.**
   - The overlay adds only "Vi" and "Wa", and Codex's replay gives them pixel for pixel.
   - The Perion Street Corner fixture reads whole on Windows.
   - The Warning Street fixture's street line reads, while "The Swamp of Despair I" waits for T and h, as the amendment
     says.
5. **Met.** The shared `minimap.json` is unchanged, and the Mac's whole suite passes.

Capabilities: `reading/more-panels` describes the pairs, and that The Swamp of Despair is not read.

## Fixed during review

- **The Mac's adversarial reviewer (significant).** The known-ink rule worked one way only. "Warning Street" followed by a
  title named "West" whose first piece is the Wa ink gave W the pair's ink, so W and Wa became alike and Warning Street
  stopped reading. Fixed: `_groupings` refuses a new single letter with a held pair's ink. The new test,
  `test_a_letter_and_a_pair_never_share_ink_whatever_the_order`, covers both orders; the pair-first case fails without the
  fix.
- **Windows tcw:reviewer.** No test pinned the one-piece rule. Added `test_a_pair_must_be_one_piece_of_ink`, which fails
  without the rule.
- **Codex (P2).** The space test put the space after the pair, not inside it. Fixed, as above.
- **Codex.** The stop tests passed before the change. They are labelled as lasting checks, and each guard also has a test
  on `_groupings` directly.

## Accepted, not fixed

- Pairs are tried only when no plain grouping fits. A word with a touching pair beside an unknown letter drawn in two
  pieces might let a wrong plain grouping be the only fit. This is suspected, not shown, and the two-inks stop is the
  backstop.
- `_run`'s report names titles that only contain the pair's letters, and only the first source per text. It affects
  printing only.
- Spec Risks: a single letter learned later with a pair's ink. Now refused by the fix above.
