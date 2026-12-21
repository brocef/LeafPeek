# Implement round 1

The work is on branch `halved-agree`, in the worktree `.claude/worktrees/halved-agree`. It answers no rejection: this is the
first round.

## What was done

1. **The test first** (`tests/test_status_bar.py`). A test reader `Kept` keeps the shape and bytes of the pixels it is given
   (a reading's value must be hashable, so not the array itself). The new test
   `test_an_exact_double_gives_the_interface_as_the_readers_saw_it_where_the_map_is_not_doubled` reads
   `doubled_over_a_map("level-42")` with the status bar and `Kept` over the map, and checks criterion 1 (a), (b) and (c).

   Run on the unchanged engine (`f5c179a7`), `pytest -q -p no:cacheprovider -n 0 tests/test_status_bar.py -k "exact_double_gives
   or readers_saw"`:

   ```
   tests/test_status_bar.py:436: AssertionError
   FAILED tests/test_status_bar.py::test_an_exact_double_gives_the_interface_as_the_readers_saw_it_where_the_map_is_not_doubled
   1 failed, 1 passed, 181 deselected in 1.99s
   ```

   Line 436 is the last assertion, (c): `interface()` gave averaged pixels where the reader had every other one. (a) and (b)
   held.

2. **The fix** (`leafpeek/engine/analysis.py`).
   - `ReadArea` has `exact: bool = False`, with a comment.
   - `_analyse` keeps `exact = scale == 2` right after `_scale`, before the near-copy path can set `scale`, and passes it to each
     `ReadArea`.
   - `interface()` gives `np.ascontiguousarray(pixels[area.down::2, area.across::2])` when `area.exact`, `_halved` otherwise at
     scale 2, and `pixels` at scale 1. Its docstring no longer says averaging equals sampling.
   - The readers' own picture (`pixels[::scale, ::scale]`), `_doubled` and `_halved` are unchanged in the diff (criterion 4).

   The same two tests then: `2 passed, 181 deselected in 0.19s`.

3. **Every named test file passes**, run just now, `pytest -q -p no:cacheprovider` on the plan's 23 files:
   `2204 passed, 33 skipped in 101.76s`; then `pytest -q -p no:cacheprovider -n 0 -m timing` on the same files: `5 passed`.
   The 33 skips are all in `tests/test_player_shop_browser.py` and depend on the system: 22 "shared from Windows", 10 "recorded
   on a Mac", 1 "a share from Chrome on Windows".

   Tests per file: test_status_bar 183, test_learning 86, test_chrome_like 22, test_scroll_price_hover 6, test_gain_messages 412,
   test_build_templates 25, test_descriptions 100, test_descriptions_browser 329, test_player_shop_browser 360, test_inventory
   233, test_browser_recordings 24, test_mac_capture_pixels 10, test_font_sets 28, test_windows_bold12 38, test_windows_bold 22,
   test_description_font 63, test_equipment_numbers 101, test_minimap_font 22, test_bold_edge 12, test_curly_apostrophe 40,
   test_samples 15, test_host 87, test_extension 24 (2,242 in all).

4. **Documentation Sync.**
   - `docs/design.md` section 6.2: the paragraph on how the frame is halved now says that an exact double takes every other
     pixel, near copies average, and that learning, the descriptions' name and value lines and the minimap font get the
     readers' own picture through `analysis.interface`. "Learning items reads the same averaged picture" now ends with "there",
     as it is about near copies.
   - Not fired, for the plan's reasons: `docs/items.md`, `docs/compatibility.md`, release notes, README, examples,
     `docs/plugins.md`, `docs/displays.md`, CONTRIBUTING, AGENTS, `docs/recordings.md`, `docs/game-data.md`.

5. **Checks**, run just now: `leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0. `tcw validate`: 0 errors,
   0 warnings, 0 unresolved. `git diff --stat origin/main...HEAD -- leafpeek/platform pyproject.toml package.json
   web/library/package.json`: empty.

## What the plan or spec got wrong

- The plan's first list of test files missed `test_minimap_font.py`, `test_bold_edge.py`, `test_curly_apostrophe.py`,
  `test_samples.py` and `test_windows_bold.py`; they were added to the plan before it was committed. Nothing else: the design
  was built as specified.

## Records changed

None. `capabilities.yaml` declares no capability or taxonomy change.
