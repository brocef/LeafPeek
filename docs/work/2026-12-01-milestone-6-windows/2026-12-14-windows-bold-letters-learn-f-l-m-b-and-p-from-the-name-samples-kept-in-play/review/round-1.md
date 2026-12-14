---
verdict: accepted
judges: 1
---

# Review round 1

The reviewers were Codex for the Mac session, read-only, and the Mac session itself. Neither wrote the change. The Mac
session also looked at the six new lines: they show names only, white on black.

## Checks

- Whole Mac suite on 727f9cb: 2835 passed, 46 skipped, 0 failed. The crossover bold14.json is byte-for-byte unchanged.
- Whole Windows suite on 727f9cb: 2615 passed, 249 skipped, 0 failed. The fix below changes only one test file, whose 12
  tests pass.

## Criteria

1. **Met.** A dry run with no source gives 25 letters, none lost, and takes all 12 committed lines.
2. **Met.** Exactly five glyphs were added and removed from the left-out list. Codex checked each shape against its ink in
   several lines (F in Firewood and Fragment, L in Leather and Lollipop, M in Meba and Fragment, b in Meba and Arbion, p in
   Cape and Lollipop) and found no merged pairs.
3. **Met after the fix below.** Each crop holds two values. With the crossover set none reads.
4. **Met.** Both suites pass, and the crossover set's SHA-256 test passes.
5. **Left to qa.** It needs the game, and is judged from the owner's use.

## Fixed during review (Codex, P2)

`test_with_the_windows_letters_each_crop_reads_as_its_name_or_not_at_all` decided from the overlay's own letters which
crops must read, so a run that lost letters still passed (Codex showed it with the base font restored: Leather and Meba
stopped reading, and the test passed).

- The test now names the crops that read, `READ` (Earring Crit. Damage Scroll: Chaos, Leather, Lollipop, Meba), and
  asserts them whatever the overlay holds. Every other crop must read as nothing.
- A new test, `test_every_letter_learned_so_far_is_in_the_overlay`, checks the overlay holds exactly `LEARNED`, the 25
  letters, with none of them in the left-out list.
- Both tests fail with main's overlay, checked in a scratch copy, and pass on the branch.

## Autonomous decisions

- The item waits at qa for the owner. It is the bold-letters feature again, with more letters, so its check is the same
  check from the owner's use.
