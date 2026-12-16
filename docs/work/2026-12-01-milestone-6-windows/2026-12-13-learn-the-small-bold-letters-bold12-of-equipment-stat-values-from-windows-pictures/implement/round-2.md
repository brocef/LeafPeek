# Implement, round 2: the eight findings of review round 1

On the Windows PC, 2026-12-16. Each finding of review round 1, and what was done.

1. **The debug folder.** `description_font.is_value_samples` knows a samples folder by a `.json` there holding `texts` and
   `key`; any other folder is a folder of pictures. Tested with a debug-style `.json` beside a frame. The command over the
   owner's real debug folder (100 pictures) now reads them: 31 of their lines are reported, none unreadable, and nothing new is
   learned from them.
2. **Capability records.** item-descriptions' Gaps (stats read where the bold12 letters are learned: 18 so far, 3 of the 19
   descriptions), and description-font's Gaps and description.md (`--letters bold12`, its sources, a clashing sample named).
3. **The verdict on a scrolled item.** The three descriptions that read in full on Windows (Bone Helm, Green Hawkeye, Dark
   Pilfer) are clean: no (+N), their slots all left. A new test runs `verdict.judge` on each as read and gets `Clean`. None of
   the committed descriptions is a scrolled one that reads in full, so docs/compatibility.md now marks "Market Analyzer's
   verdict on a scrolled item" Untested on Windows, with that note; the Market Analyzer's Gaps and the spec say the same (the
   spec's "Partial" is replaced by the marks used). "Equipment stats in descriptions" stays Supported, with its note.
4. **The loop.** The bold12 samples have their own try block and failure flag, and their error names their own folder.
   Tested: a failure to keep them is said once, and the name samples are still kept every frame.
5. **A total that is not base + change.** The build never read a changed line's total, so this case could not happen as the
   spec says. `ValueLine` now carries `total`, read with the letters known so far (None when they do not read it as one
   number), and `value_labels` gives no candidate when it is not base + change, saying "total 48 is not base + change
   (50 -1)". Tested, with a run in which such a line is reported and the other lines still write their letters. The survey's
   run is unchanged by it: the same 18 letters, and no line reports a total mismatch.
6. **`ValueSamples.no_picture`** is removed.
7. **The pointer's hand.** The claim is dropped from `value_boxes`' docstring and the spec. `_ink_touches_edge` stays, as
   rule D asks for it, with a docstring saying it is not expected to fire. A kept sample is now named by its path
   (`sample <data folder>\samples\bold12\12 (STR)`), so a clash message names the files of the samples involved, and the
   command then says to delete a named sample's `.png` and `.json`; when a clash names no line ("no spacing of the letters
   gives every gap seen"), it says to run again without the samples folder. Tested with a sample whose "+49" is kept as "+94".
8. **Duplication.**
   - `descriptions`: `_stat_tops` (the stat lines' tops), `_parts` (a line's inks and label) and `_base_and_change` are
     shared by `_line`, `_equipment` and `value_lines`. `_line` gives the same answers as before.
   - `samples`: a base class `_Kept` holds the folder, the keys kept, the one writing thread, the error logged once,
     `wait`, and writing one sample under the next number. `Samples` (bold14) and `ValueSamples` (bold12) keep only what
     differs; bold14's files, messages and tests are unchanged.
   - The spec says why `value_labels`' choice of build is stricter than `verdict.item`: it cannot narrow by a Type that may
     not read, so every kind of the name counts, and two builds of different stats give no label.

docs/recordings.md also says that a clashing sample is named by its path.

**Tests:** `tests/test_windows_bold12.py` has 30 (5 new). test_description_font.py, test_windows_bold.py and test_samples.py
are unchanged and pass.

**Checks:** `leafpeek check-rules leafpeek/` passes; `tcw validate` passes; the full Windows suite: 3875 passed, 301 skipped in 756.36s (0:12:36).
