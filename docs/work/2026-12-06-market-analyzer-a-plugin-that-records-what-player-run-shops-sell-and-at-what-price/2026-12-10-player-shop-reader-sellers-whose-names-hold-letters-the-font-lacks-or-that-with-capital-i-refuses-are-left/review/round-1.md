---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by the orchestrator. The change is two small edits in one reader, and no reading in any recording changes,
so a separate reviewer was not spawned.

- `with_capital_i` returns None only in one case: a word that is a capital followed only by l's, other than "All"
  (gain_messages.py:74-87). So the seller now read as the font reads it is exactly that case. Nothing else that was
  refused before is let through.
- That raw reading is used only for a centred seller. Titles and rows still read None.
- `_Refusals` keeps two counts, `centring` and `unmatched`, under its lock, and writes both in one line. It holds no
  name.
- The spec's wrong reason is corrected: the store, `Visits.ended` and prices compare sellers exactly, and the reading
  is fixed by the pixels. The new test shows the same undecidable seller drawn twice reads the same.
- sha256 of every player-shop reading over all recordings, old against new: 1,393 shop windows, 0 differ.
- tests/test_player_shop.py, test_market_analyzer.py and test_market_deals.py pass. The implementer's full suite, with
  only this item in the tree: 1828 passed, 4 skipped. check-rules exit 0; `tcw validate` clean.

Findings: none.
