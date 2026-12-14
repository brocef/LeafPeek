# Implement round 2: answers to review round 1's findings

Done on the Windows PC in the worktree `C:\Temp\lp-bold` (branch `bold-letters`), from 2e31c4d, with the Mac session's
crops merged in (`origin/bold-edge-crops`, ab4be1c: `tests/fixtures/bold_edge/`). The item stays at review.
Each finding was checked against the code first; each was right. Each fix came with a test written first and seen red.

## Codex's three findings (fixed in 2e31c4d, before this round)

1. On Windows the name checked against the table is the one returned: a " (+1)" inside a name is not taken as its end
   (`test_a_suffix_inside_a_name_is_not_taken_as_the_name_s_end`).
2. A space narrower than a column is never learned (`SPACES` starts at 1) or used (`_bold` falls back to the Mac's), as it
   let reading go round forever (`test_a_learned_space_of_no_width_is_never_used`).
3. Samples are written on a thread of their own, one at a time; one arriving meanwhile is dropped, so a slow disk never holds
   up the reading (`test_a_slow_disk_never_holds_up_the_reading`).

## The reviewer's findings

1. **[blocking] `_box_touches_edge` never fired on a pushed box. Confirmed.** On 14 of the owner's 15 pictures with a
   description, the row above the name ends `tint, one clear pixel, one tint pixel, what is behind`, so the measurement
   stopped 2 columns early (in the 15th the mouse's hand lies across that row). The bottom ends the same way down the left margin. Fixed: `_box_end` measures to the last tint
   pixel, looking past a single clear pixel; `EDGE` is 8, not 4, because the owner's task picture
   win-fonts-descriptions-10 shows a box the game pushed up (the mouse's hand lies on the box's top-left corner) that ends
   5 rows above the bottom, so 4 would miss it. Tests: `test_a_box_pushed_against_the_right_edge_is_seen_by_its_real_ending`
   (the Mac recording's 1277 on a 1280-wide picture; red with the old code) and
   `test_a_box_pushed_up_from_the_bottom_is_seen_though_the_game_leaves_rows_below_it` (red with the old code, and red with
   `EDGE = 4`).
   **Real geometry, from the Mac's crops** (`tests/test_bold_edge.py`, frames of auto-session-20261204-105026 pasted into
   black 1280x720 frames and read with the crossover set): 529 and 721 are pushed against the right edge, and 624 is pushed
   up against the bottom (it reaches y 716). Before this round all three gave a line, and 721 and 624 gave the wrong item
   (Mithril Maul for Sky Sneak Pants, Blue Bamboo Hat for Red Sauna Robe). 624 also showed that the bottom measured down
   the single column x-5 stops where the pointer covers it (y 418), so even the first fix of this round missed it. The
   bottom is now the lowest end of the box's colour down two columns of each margin, left (x-6, x-4) and right (right-6,
   right-4), where there is no text, and the pointer cannot cover both margins. With the fix, all three give "the box is at
   the frame's edge". 129 still gives Pure Water. 130 (the shop scrolled; the row says Unagi while the box still shows Pure
   Water) counts for nothing after 129, both in the tool and in samples. Each of these tests failed on the code before
   this round. 624 also failed after the first fix, before the margins change.
   **The 17 pictures again** (after both fixes): two boxes now count as touching the edge. They are win-fonts-descriptions-7 (it gave no row
   text before either) and win-fonts-descriptions-10 (Vintage Hoodie Jacket, which round 1 took). Its committed crop stays:
   its name was checked by eye against the description, so its label is right. `description-font --font-set windows
   --dry-run` over the 17 gives the same 20 letters (`. : C D E S a c d e g h i l m n o r s t`), with none new and none
   lost, and the space is still the Mac's 4. Without that crop the `d` would be lost.
2. **[significant] The description lags the pointer by one frame. Confirmed.** Fixed in both places: `Samples.keep` keeps
   a line only when the frame before showed the same (ink, row text). A frame without a picture breaks the chain
   (`Samples.no_picture`). The tool's `lines_of_frames` (which `from_pictures` now calls) counts a line of a source with
   several frames only when the frame before showed the same line. It reports the others as "not in the frame before too".
   A source of one frame (a report or a task capture) still counts alone. Tests:
   `test_a_line_is_kept_only_when_the_frame_before_showed_it_too` (test_samples),
   `test_in_a_recording_a_line_counts_only_when_the_frame_before_showed_it_too` and `test_a_single_picture_counts_alone`
   (test_description_font). The existing sample tests now show each picture twice.
3. **A broken sample file stopped sampling and crashed the tool. Confirmed.** `Samples._kept` now skips an unreadable
   description and logs a warning naming it, so `_keys` is always set. The description is written as `<n>.json.part` and
   renamed with `os.replace`. The tool's `kept_samples` skips, and reports as "unreadable", a sample whose description is
   cut short, whose picture is missing, or whose picture cannot be read (`ink_of` gives None). A committed crop that cannot
   be read stops the run with its name. Tests: `test_a_broken_sample_is_skipped_and_said_and_sampling_goes_on`,
   `test_a_sample_s_description_is_written_whole_or_not_at_all` and `test_broken_samples_are_skipped_and_said`.
4. **A run could silently shrink the overlay. Confirmed.** The tool prints `lost:` against the current overlay. A run that
   would lose a letter writes nothing and exits 1 unless given `--allow-fewer`; a dry run says that nothing would be
   written. Test: `test_a_run_that_would_lose_letters_writes_nothing_unless_told`.
5. **`Font.parse` gave float64 for empty rows. Confirmed.** It now always gives bool. test_glyphs, test_font_sets,
   test_windows_fonts and test_descriptions pass unchanged. `_bold` no longer rebuilds the space; it adds the Mac's only
   when the set has none or one narrower than a column. The tool's `font` is `Font.parse`, and `HEIGHT` is gone in favour
   of `descriptions.NAME_HEIGHT`. Test: `test_an_empty_row_is_parsed_as_bool`. The existing space tests in
   test_windows_bold still pass.
6. **Wording. Confirmed.** Design section 9 now says that a pair across groups, or a space no word gap settles, can only
   add or drop a space, and, since names are checked against the table, only into another table name. It also states the
   edge margin, the two-frames rule and `--allow-fewer`. The plan's step 5 records, as an accepted deviation, that
   `name_line` runs on every unread frame on the engine's thread (measured here at 1.5 to 7 ms a frame).

Minor findings, all fixed:
- `_row_text` takes each window's size from its area (`_window`: the area's size over its scale), not 400x512 and 376x461.
- The tool says "space: 4 columns (the Mac's: no word gap settles it)" when the space was not learned (`learn` and
  `spacing` take a `notes` list for it).
- When lines were taken but no letter had two names, the tool says so, not "no line was taken". Test:
  `test_the_report_says_when_the_space_is_the_mac_s_and_when_no_letter_had_two_names`.
- `_line_left` has a test: `test_a_description_beside_another_whose_dot_is_covered_gives_nothing`. The panel already says
  "covered" in that case. The test checks `name_line`'s own check with the readings of the frame without the other
  description, and goes red when that check is removed.
- `Samples.keep` keeps nothing from a browser's pictures (`test_pictures_from_a_browser_are_not_kept`).

Not done, as agreed: sharing `_words`/`_groupings` with minimap_font, and the "predicted" marker (filed separately).

**Tests seen red.** Every test above was run before its fix and failed. The checks added after a first fix were seen red
in a scratch copy with that one check taken out: `no_picture`, `_line_left`, the tool's two-frames rule, the browser check
and `EDGE = 4`.

## Test results (Windows)

- Touched tests and neighbours (test_bold_edge, test_glyphs, test_font_sets, test_windows_fonts, test_descriptions,
  test_description_font, test_samples, test_windows_bold, test_engine, test_host, test_learning, test_player_shop,
  test_shop, test_inventory): 351 passed, 89 skipped.
- Whole suite on Windows: 2433 passed, 249 skipped, 1 failed: `test_processes::test_a_detached_program_outlives_the_group_of_the_program_that_started_it`,
  the known failure that another branch fixes.
- `leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0. `tcw validate`: 0 errors. `git diff --check`:
  clean.

## After Codex's re-review of b4dfee0

Codex accepted findings 1, 2 and 4 to 6. It rejected finding 3 on one point: the tool could still crash on bad input. Fixed
test first; each test failed on b4dfee0's code.

1. **A sample whose names are not texts** (for example `"candidates": [[]]`, a text in place of the list, an empty list, or a
   `text` that is not a text) passed the check and raised TypeError later. `kept_samples` now accepts only what
   `leafpeek.engine.samples` writes (a non-empty list of texts, and a text), and skips and names anything else as unreadable
   (`test_a_sample_whose_names_are_not_texts_is_skipped_and_said`).
2. **A recording frame that cannot be decoded** went to `analyse` as None. It is now skipped and named ("the picture cannot
   be read"), and it breaks the two-frame chain
   (`test_a_frame_that_cannot_be_read_is_skipped_said_and_breaks_the_chain`).
3. **A capture failure between two frames** now breaks the chain too. `after_failure` reads the recording's
   `recording.jsonl` and marks each frame that follows a `capture_failure` event
   (`test_a_capture_failure_between_two_frames_breaks_the_chain`). A recording without events that can be read keeps the
   frames' order alone.

The dry run over the 17 pictures is unchanged: 20 letters, none new, none lost.

## Autonomous decisions

1. **`EDGE` is 8, not 4.** The reviewer asked for at least 4. The pushed box in win-fonts-descriptions-10 ends 5 rows above
   the bottom, so 4 would not catch it. 8 leaves a margin. The cost is that a box which really does end within 8 pixels of
   the edge, unpushed, is not used.
2. **The gap the measurement looks past is a single pixel**, as the reviewer suggested. The mouse's hand lay across the
   row above the name in the pushed box of win-fonts-descriptions-10. Bridging the hand would have needed a gap of about
   10 pixels. The bottom check catches that box, and a box pushed only to the left has the hand above it, not across that
   row. The bottom is measured down both margins instead (the coordinator's request after frame 624), so no single column
   the pointer covers decides it.
3. **Win-fonts-descriptions-10's committed crop is kept**, though its picture is now refused: its name was checked by eye,
   and the refusal guards against a wrong label, which it does not have.
4. **A source with several frames** needs the frame before (in the order of the frame files). A source of one frame
   counts alone, whether it is a report, a task capture or a `NAME:N-N` range.
5. **A dry run that would lose letters** exits 0 and says that nothing would be written. A real run exits 1. The shared
   set is not checked for lost letters, since it is never written.
6. **`learn` and `spacing` take an optional `notes` list** for the report, rather than a changed return value that every
   caller and test unpacks.
