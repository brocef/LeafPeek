# Plan: Player-shop reader: sellers whose names hold letters the font lacks, or that with_capital_i refuses

Three steps; the tests pass after each. Only `leafpeek/builtin/player_shop.py`, `tests/test_player_shop.py` and two
capability records change. Tests never write a seller's name or a title from a recording; names drawn by the tests
themselves ("Vl", "Keeer") are fine.

## Steps

1. **Read a seller's name that `with_capital_i` refuses.** In `leafpeek/builtin/player_shop.py`, `_only` (line 209):
   for centred text, return `with_capital_i(raw)` when it is not None, otherwise `raw`; for other text keep returning
   `with_capital_i(raw)`. Update `_only`'s docstring, the `SELLER` comment (lines 71-76) and the module docstring
   (lines 10-15) to say the seller's name is kept as the font reads it, each letter that could be I or l as l, when
   `with_capital_i` cannot decide: the reading is fixed by the pixels, so the same name always reads the same, and only names
   whose pixels are the same share a reading (corrected after plan review 1; sellers are compared exactly).
   In `tests/test_player_shop.py` add:
   - `test_a_seller_with_capital_i_cannot_decide_is_read_as_the_font_reads_it`, parametrized over "Vl", "Ell", "Al9":
     `player_shop._seller(_seller_window(name)) == name`; and `player_shop._seller(_seller_window("VlP")) == "VIP"`
     (spec criteria 1, 2);
   - `test_the_same_undecidable_seller_drawn_twice_reads_the_same`: "Vl" drawn in two separate windows gives the same
     reading both times (spec criterion 9, added after plan review 1);
   - `test_a_title_or_row_name_with_capital_i_cannot_decide_stays_unread`: with
     `ink = font().draw("Vl", width=40, start=2)`, `player_shop._only(ink, ~ink) is None` (criterion 3).

   Done when `.venv/bin/pytest -q tests/test_player_shop.py` passes, and the first new test fails with step 1's change
   to `_only` undone.

2. **Count sellers matching no single text, apart from the centring refusals.** In `player_shop.py`:
   - `_Refusals`: replace `count` with two counts, `centring` and `unmatched`; `add(self, unmatched: bool = False)`
     adds 1 to one of them; `write_due` writes when either is non-zero and resets both. The line, keeping the
     once-a-minute rule, is
     `log.info("player shop: %d seller name(s) left unread (%d not centred as the game centres them or holding a space, %d matching no single text in the names font)", total, centring, unmatched)`.
     Update the class docstring to name both counts.
   - `_only`: when `centred` and `_text` gives None, call `_refusals.add(unmatched=True)` before returning None. The
     `start` check stays as it is (the seller has no `start`). The existing centring and space call becomes
     `_refusals.add()`.
   - Module docstring (line 15): "Sellers refused only by these two checks, and sellers whose ink matches no single
     text in the names font, are counted in the log, apart."
   In `tests/test_player_shop.py`:
   - add `test_a_seller_matching_no_text_is_counted_apart`: build the window of spec criterion 4 (`_seller_window("Keeer")`,
     box refilled with `np.array(player_shop.SELLER_BLUE, np.uint8)[:, None]`, white at box rows 4-6, columns 41-43);
     put in a fresh `_Refusals()` with `logged` set to the patched clock's time; assert `_seller(window) is None`,
     `unmatched == 1`, `centring == 0` (criterion 4);
   - add `test_both_counts_are_logged_in_one_line`: patched clock (as in the existing refusal test), fresh
     `_Refusals()` with `logged` set to the clock's time; call `_seller` on `_seller_window("Keeer", 1)` and on the
     unmatched window above; move the clock on 61 seconds and call `player_shop._refusals.write_due()`; assert exactly
     one line was logged, containing "2 seller name(s) left unread (1 not centred" and "1 matching no
     single text in the names font", and not "Keeer" (criterion 5);
   - the two existing refusal tests keep their assertions; check they still pass (their "1 " and "3 " still appear as
     the line's first number).

   Done when `.venv/bin/pytest -q tests/test_player_shop.py` passes, including its tests on the owner's recordings
   (they run here, where the recordings are).

3. **Documentation Sync block** (below), then the full checks.

## Documentation Sync

- `CLAUDE.md` and `AGENTS.md` declare no documentation entries, and `tcw work docs` reports none.
- `docs/capabilities/reading/player-shops/description.md`: after "logged at most once a minute, with no name", say that
  the same line counts, apart, seller names whose ink matches no single text in the names font; and that a seller's name
  in which a capital I cannot be told from l (such as "Vl") is read with l. Its `tcw-capability.yaml` Gaps: after "A
  capital I looks like a lowercase l, so words are taken to begin with a capital.", add "A seller's name where that
  cannot decide (a capital followed only by l's) is read with l's; the same name always reads the same." and
  change "A name or title with a letter the shared font does not match there is left unread" to say that for the seller
  this is counted in the log (criterion 7).
- `docs/capabilities/plugins/market-analyzer/tcw-capability.yaml` Gaps: add "A shop whose seller's name the reader
  cannot read (a character the names font lacks, or covered) is not recorded; none was seen in 1,404 recorded frames of
  shop windows, and the reader's log counts the names it could not match." (criterion 7).
- `docs/design.md`: it says nothing about how the seller's I and l are read or which refusals are logged; no change.
- `README.md`, `docs/recordings.md`: nothing about this; no change.

## Verification

- `.venv/bin/pytest` (in the background; several minutes), `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate`
  pass (criterion 8). `git diff --stat` touches only the files named above and this item's folder.
- Rerun `/private/tmp/claude-501/s/838861347434/scratchpad/unreadable-sellers/measure.py` from the repository with
  `.venv/bin/python` (if the scratch folder has been cleared, rewrite it from the spec's Measurement section: it reads
  frames in place and prints counts only). It must print `read: 1404 frames` and no other reason (criterion 6). The
  script copies the reader's checks, so it needs no change for step 1 (it reports `capital_i` only if one is seen).
- Not checkable by tests: whether such a seller exists in the game. The QA plan covers it if the owner finds one.
