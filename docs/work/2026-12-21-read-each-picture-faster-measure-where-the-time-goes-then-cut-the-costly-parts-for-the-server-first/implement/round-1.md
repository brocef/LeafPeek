# Implement round 1: `Font.texts` with bit masks (plan steps 1 to 8)

The first implement round; there is no earlier rejection to answer. Branch `faster-reading`, worktree
`.claude/worktrees/faster-reading`. Commits e4f50b28 (tests), 9c59839d (the change), 38e22b60 (design document).

**This round stops at plan step 8.** The paired timings of criteria 3 and 4 (step 9) are **not run**: another worker was building
on this Mac. The timing script is written and waits for the orchestrator to confirm the Mac is quiet.

## What was done, by plan step

1. **The reference test** (`tests/test_glyphs.py`). `reference_texts` is a plain copy of the search at 27328a2f.
   `same_as_before` calls both and compares lists, or the kind of error raised.
   - Every written-out rare case of the spec has its own test, with today's answer written in. All passed against today's code.
   - The seeded test draws 200 texts in each of 10 fonts: `names` with a space and without `I` (gain messages), `names`
     letters and digits, `names` without `I` (status bar), `bold12` and `bold14` (descriptions), in both font sets. That makes 2,000 texts.
   - Each text is read without a limit, at a limit of 0, 1, 2 or none, and with one pixel flipped. Half the texts are read with `start`.
   - Between 195 and 200 of each font's 200 texts read back; the test asks for at least half, so the cases go deep into the search.
   - Run time: 1.9 s in one process.
2. **The change** (`leafpeek/engine/glyphs.py`, `Font.texts` only):
   - The ink and each letter become integers, column by column.
   - Letter bits are cached by the letter's shape and bytes (`_letter_bits`). Order, `before` and `after` are read from
     `self.glyphs` on every call.
   - Letters of another height than the ink run `_texts_with_arrays`, which is today's search unchanged.
   - `draw`, `read` and `lit_from` do not change.
   - The optional index by first ink column was not built (plan step 2).
3. **The deliberate breaks** each turned tests red, then were undone (`git diff` empty after each):
   - **Cutoff on `rest` instead of `after`:** 15 tests failed. These included both earlier `texts` tests, overlapping letters,
     letters added and removed, dead places, and all 10 seeded fonts.
   - **Cutoff without its floor at 0:** 1 failed, `test_texts_a_letter_that_ends_before_its_own_last_column_is_still_read`.
   - **Cache keyed by the character alone**, tried in two forms:
     - In the module-wide cache, 16 failed, including both same-key tests.
     - In a cache kept on each font, exactly the two same-key tests failed: `test_texts_sees_a_letter_replaced_under_the_same_character`
       and `test_texts_sees_a_letter_changed_in_place`.
4. **Same lists (criterion 1).** Both comparisons used main's `Font.texts`, loaded from the export at 27328a2f as a module of
   its own.
   - **Pictures:** the 10 sets, 627 pictures. **4,303 calls compared, 0 different.**
   - **Tests:** 75 test files, with 2 workers. **206,836 calls compared, 0 different; 5,584 passed, 89 skipped.** 14 timing
     tests are left out when workers run, as always.
   - **The test files chosen.** The rule is the plan's: every test file whose name or imports touch `glyphs`, `gain_messages`,
     `shop`, `player_shop`, `inventory`, `descriptions`, `minimap` or `status_bar`. The files: test_bold_edge, test_browser_check,
     test_browser_cooldown, test_browser_gains, test_browser_names, test_browser_share, test_build_templates, test_chrome_like,
     test_clips, test_colours, test_cooldown, test_curly_apostrophe, test_cutting, test_debugger, test_description_font,
     test_descriptions_browser, test_descriptions, test_engine, test_equipment_numbers, test_events_command, test_extension,
     test_font_sets, test_gain_checks, test_gain_digits, test_gain_lit_letters, test_gain_messages, test_gain_second_try,
     test_gains_names, test_gains, test_game_tables, test_glyphs, test_host_process, test_host_settings, test_host,
     test_inventory, test_items, test_learn_pictures, test_learning, test_letter_groups, test_logs, test_market_deals,
     test_market_own_price, test_market_own_rows, test_market_scroll_overlay, test_minimap_browser, test_minimap_font,
     test_minimap, test_names_font, test_overlay_layout, test_player_shop_browser, test_player_shop_capital_i, test_player_shop,
     test_pointer_hand, test_progression_tracker, test_reading_privacy, test_readings_file, test_remembered_on_real_pictures,
     test_samples, test_scroll_price_hover, test_scroll_verdict, test_shop_capital_i, test_shop_covers, test_shop_recording,
     test_shop_row_covered, test_shop_selected_row, test_shop_shortened, test_shop, test_start_set, test_state,
     test_status_bar_recordings, test_status_bar, test_tier_icons, test_windows_bold, test_windows_bold12, test_windows_fonts.
5. **Same readings (criterion 2).** The 10 sets were read once with main's export and once with the branch, each in its own process.
   `glyphs.clear_caches()` ran before each picture. The readings were saved and compared as dictionaries.
   **627 pictures compared, 0 differ.** They hold 12,540 readings, 9,249 of them with a value.
6. **Checks (criterion 6):**
   - `tests/test_glyphs.py`: 25 passed.
   - The step 4 files passed, in the run above.
   - `check-rules leafpeek/`: "No forbidden names found.", exit code 0.
   - `tcw validate`: 0 errors, 0 warnings.
   - `git diff --stat 27328a2f -- leafpeek tests` shows only `leafpeek/engine/glyphs.py` (73 lines) and `tests/test_glyphs.py`.
7. **Documentation Sync.**
   - `docs/design.md` 6.4 gains the dated sentence the plan names.
   - No other entry fires: only speed changes, so there is no release note.
   - `capabilities.yaml` stays empty.
8. **Stopped here.** The timing script is ready, not run. The orchestrator must first confirm the Mac is quiet: no other agent's
   build or tests, and no browser share reading.

## The scripts, outside the repository

They are in `/private/tmp/claude-501/s/188118116391/scratchpad/faster-reading/`. Main is exported in `main-27328a2f/`.

- `main_texts.py`: loads main's search.
- `c1_pictures.py` and `c1_plugin.py`: criterion 1, on pictures and in tests.
- `c2_readings.py`: criterion 2.
- `timing_pairs.py` and `timing_run.py`: criteria 3 and 4, as fixed by the spec.
  - 5 pairs, each run in a fresh process; main first in odd pairs.
  - Warm-up on the first 5 pictures; no cache cleared; unpacking done before any timing.
  - It reports `uptime` before and after, every run's mean, every ratio, and pass or fail.
  - Each run checks that `leafpeek` came from the tree it was meant to time.
- Every script prints which `leafpeek` it read.

## Test results (run just now)

- `.venv/bin/pytest tests/test_glyphs.py`: 25 passed.
- The 75 files with the comparison plugin: 5,584 passed, 89 skipped, 0 different.

## What the plan or spec got wrong

- **The picture call count.** The spec counts 3,730 `texts` calls on the 10 sets; this round compared 4,303. The new run
  started with empty caches. The spec's count came after timing runs had already filled the descriptions' cache of 256 answers,
  so fewer lines were asked again. Either way, 0 differ.
- **The number of test files.** The spec says "35 test files" but did not record which. The plan's rule picks 75. They were
  all run.
- **`texts` has more fonts than the spec names.** The spec names `names`, `bold12` and `bold14`. The readers in fact search
  with five fonts made from them: gain messages' `names` with a space and without `I`, the status bar's letters and digits, the
  same without `I`, and the bold fonts with a space. The seeded test covers all five in both sets.
- **Two-character letters.** The `windows` bold fonts have letters of two characters ("ve", "tt", "+4"). The test draws texts
  letter by letter, not with `Font.draw`, which splits a text into single characters.
- **A wider fallback.** Besides letters of another height, the search with arrays also runs when the ink is not a 2-D bool array,
  or when a letter's ink is not 2-D bool. No reader passes such ink today. It keeps today's answers and errors for any such input,
  so nothing raises earlier.
- **A limit on the letter cache.** The cache of letter bits is emptied at 10,000 entries, so tests that make many fonts cannot
  grow it without end.

## Records changed

- None in the taxonomy or the capabilities: `capabilities.yaml` stays empty, as the spec says.
- `docs/design.md` 6.4 gains one dated sentence.

## Step 9: the paired timings (criteria 3 and 4), run by the orchestrator, 2026-12-21

Run with `timing_pairs.py 5` in the scratch folder, on branch f1af61ad against the export of main at 27328a2f, once no other worker ran on the Mac. LeafPeek's `browser-app` kept reading the share from the Windows PC throughout (the owner was playing), as it must stay running. Every value, as printed:

```
uptime before: 9:58  up 1 day, 23:47, 3 users, load averages: 2.18 3.25 3.66

== criterion 3: browser, player shop (2560); pass if every pair's ratio below 0.85
pair 1 (main first): main 60.34 ms, branch 47.64 ms, ratio 0.790
pair 2 (branch first): main 60.56 ms, branch 48.05 ms, ratio 0.794
pair 3 (main first): main 60.33 ms, branch 48.08 ms, ratio 0.797
pair 4 (branch first): main 60.70 ms, branch 48.14 ms, ratio 0.793
pair 5 (main first): main 60.48 ms, branch 48.47 ms, ratio 0.801
worst ratio 0.801: PASS

== criterion 4: Mac, ordinary play (1366); pass if median ratio at most 1.03
pair 1 (main first): main 7.83 ms, branch 5.85 ms, ratio 0.747
pair 2 (branch first): main 8.01 ms, branch 5.88 ms, ratio 0.734
pair 3 (main first): main 7.88 ms, branch 5.86 ms, ratio 0.744
pair 4 (branch first): main 7.95 ms, branch 5.83 ms, ratio 0.734
pair 5 (main first): main 7.94 ms, branch 5.85 ms, ratio 0.736
median ratio 0.736: PASS

uptime after: 10:00  up 1 day, 23:49, 3 users, load averages: 2.50 3.09 3.56
criteria: 3 PASS, 4 PASS
```

- **Criterion 3 passes:** every pair 20 to 21% faster on browser shop pictures (worst ratio 0.801, the rule asks below 0.85).
- **Criterion 4 passes:** ordinary play 26% faster (median ratio 0.736, the rule allows at most 1.03).
