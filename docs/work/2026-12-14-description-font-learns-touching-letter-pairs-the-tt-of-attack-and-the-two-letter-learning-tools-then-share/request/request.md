# description-font learns touching letter pairs, and the two letter-learning tools then share one grouping helper

Follows `leafpeek.work/2026-12-13-letter-learning-tools-share-one-grouping-helper-description-font-s-words-and-groupings-are-modified-copies`,
which decided (2026-12-14) to leave the two copies of `_words` and `_groupings` in `leafpeek/tools/minimap_font.py` and
`leafpeek/tools/description_font.py` side by side, with a comment above each that lists how they differ (W1, W2, G1, G2 and
the shape `_groupings` returns). It found that merging them now would share only about 15 lines, behind switches for four
deliberate differences.

## What

1. `leafpeek description-font` learns two letters that touch as one entry, the way `leafpeek minimap-font` does: the "tt"
   of "Attack" in the bold item names is the known case. Today the capability record `tools/description-font` says
   "Letters that touch (tt in Attack) are set aside".
2. Once it does, most of the differences between the two copies go away (G1, touching pairs, and G2, a new letter with a
   known pair's ink, become shared rules), and the two copies become one helper that both tools use.

## Conditions any merge must keep (from Codex's review of the earlier plan, 2026-12-14)

- **Read `known` lazily.** Both `_groupings` today are generators that look in `known` (the letters already learned) each
  time they test a grouping. A wrapper that takes a copy of `known` when it is called would give different results to a
  caller that changes `known` while the generator is still running. No caller does that today, but the merged helper must
  keep reading `known` as it goes, not take a copy up front.
- **Record exceptions by type and message.** Any test that compares results before and after the merge records a
  `SystemExit`, `Clash` or other exception as its type and its message, not only "raised".
- **Generate any expected-results file inside the guarded test harness, and keep it small.** Write it from inside the
  tests (where `tests/conftest.py` guards writes), not from a separate script outside it. Keep it to function-level cases,
  and record groupings as placements (letter, first column, one past the last) plus counts, not as full ink pictures: the
  earlier plan's file would have been over 1 MB.
