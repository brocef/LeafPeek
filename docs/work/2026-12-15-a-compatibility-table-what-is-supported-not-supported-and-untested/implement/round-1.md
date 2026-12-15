# Implement round 1

## What was done
1. **docs/compatibility.md** (new): a one-line legend and these tables:
   - Systems: 9 rows.
   - How pictures arrive: 10 rows.
   - Window size against UI Size Ideal and Default: 9 rows.
   - Displays: 5 rows.
   - Readers by picture source (Mac, Windows, Chrome on a Mac with the interface doubled, and at normal size): 12 rows.

   It also has "Worth testing next" and "Keeping this current". Across all cells there are 41 supported, 24 not supported and
   25 untested marks, each row with at least one evidence link. The evidence comes from:
   - docs/design.md (5.1, 5.3, 5.3a, 6.2, 18), docs/findings-m0.md (questions 2 to 4), and the server epic's
     `spec/browser-capture-findings.md`;
   - the capability records' gaps;
   - the tests `test_sizes_recording.py`, `test_status_bar_recordings.py`, `test_status_bar.py`, `test_browser_recordings.py`,
     `test_mac_capture_pixels.py`, `test_win_dpi.py` and `platform_contract`;
   - the Windows and browser work items.

   Cases that code handles but nothing shows working with the game (Windows scaling other than 100%, the game in a window on
   Windows, 800 × 600) are marked untested.
2. **Links checked** with a one-off script: all 39 relative links in docs/compatibility.md and all 47 in README.md resolve.
3. **AGENTS.md "Working here"**: one line saying that a change to what LeafPeek works with updates docs/compatibility.md in
   the same change.
4. **README.md** (after the lead's "README committed", bcaaf2f):
   - "Systems and screen size" is rewritten as a short summary that agrees with the table and ends with a link to it. Its
     text was approved by the lead.
   - A "Documentation" entry links the table.

   What changed in substance:
   - "Windows 10 version 2004 or newer" becomes Windows 11 supported and Windows 10 untested.
   - UI Size Ideal "any window size" becomes 1024 × 768 to 2560 × 1440.
   - New lines name what is not supported and the browser's limits.
5. `tcw validate`: 0 errors, 0 warnings, 0 unresolved (run just now).

## Tests
No code or tests changed, so `.venv/bin/pytest` was not run (plan, Verification).

## What the plan or spec got wrong
- The plan's step 4 put the README link at the end of the paragraph that opens "Status and limitations". The owner then asked
  for "Systems and screen size" to be rewritten as well, and the lead chose to keep only that subsection's closing link. So the
  README change became a rewrite of the subsection plus the Documentation entry.
- During the spec stage, `tcw work advance` moved the item to plan although spec/spec.md had not been written yet: the folder
  was missing, so the write failed. The spec was written straight after; the gate did not check for the file.

## Records changed
None. `capabilities.yaml` declares no capability or taxonomy change; the document only gathers what the records already say.

## Rejections answered
None (first round).
