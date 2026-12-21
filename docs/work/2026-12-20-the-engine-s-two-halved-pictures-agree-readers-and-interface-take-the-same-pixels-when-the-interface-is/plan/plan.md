# Plan: the readers and `interface()` take the same pixels when the interface is doubled

## Steps

1. **The test first** (`tests/test_status_bar.py`). Add a test reader `Kept`, which keeps the shape and bytes of the pixels it
   is given, and `test_an_exact_double_gives_the_interface_as_the_readers_saw_it_where_the_map_is_not_doubled` (spec criterion
   1). Import `Reader` and `Reading` from `leafpeek.extend`.
   Done when: the new test fails on the unchanged engine at its last assertion (criterion 1 (c)), and every other test in the
   file passes.

2. **The fix** (`leafpeek/engine/analysis.py`).
   - `ReadArea` gets `exact: bool = False`, last, with a comment: at scale 2, the readers were given every other pixel because the
     interface's pixels were exact copies; otherwise each 2 × 2 block was averaged.
   - `_analyse` keeps `exact = scale == 2` right after `_scale`, before the near-copy path can set `scale`, and passes it to each
     `ReadArea`.
   - `interface()` gives `np.ascontiguousarray(pixels[area.down::2, area.across::2])` when `area.exact`, `_halved` otherwise at
     scale 2, and `pixels` at scale 1. Its docstring names both pictures.
   Done when: the new test passes, and `git diff` shows line 174 (`pixels[::scale, ::scale]`) and `_doubled`/`_halved`
   unchanged.

3. **Every test file that uses `interface()` or doubled pictures passes** (spec criterion 3), with
   `pytest -q -p no:cacheprovider` on: `tests/test_status_bar.py`, `tests/test_learning.py`, `tests/test_chrome_like.py`,
   `tests/test_scroll_price_hover.py`, `tests/test_gain_messages.py`, `tests/test_build_templates.py`,
   `tests/test_descriptions.py`, `tests/test_descriptions_browser.py`, `tests/test_player_shop_browser.py`,
   `tests/test_inventory.py`, `tests/test_browser_recordings.py`, `tests/test_mac_capture_pixels.py`, `tests/test_font_sets.py`,
   `tests/test_windows_bold12.py`, `tests/test_windows_bold.py`, `tests/test_description_font.py`, `tests/test_equipment_numbers.py`,
   `tests/test_minimap_font.py`, `tests/test_bold_edge.py`, `tests/test_curly_apostrophe.py`, `tests/test_samples.py`,
   `tests/test_host.py`, `tests/test_extension.py`.
   Done when: all pass; counts go in `implement/round-1.md`.

4. **Documentation Sync** (one block, at the end).
   - `docs/design.md` [Design-Decision] **fires**: section 6.2, "Near copies from a browser", says that learning "reads the same
     averaged picture". Change it to say that whatever uses the engine's halved picture after reading (learning, the
     descriptions' name and value lines, the minimap font) gets the readers' own picture: averaged blocks for near copies, every
     other pixel for exact copies.
   - `docs/items.md` [Item-Pictures]: does not fire. How pictures are learned, stored or recognised is unchanged, and the
     pictures learned on all 1,103 recorded frames with an inventory, shop or description are identical (spec, Measurements).
   - `docs/compatibility.md` [Compatibility]: does not fire; no system, size or setting changes what is read.
   - `docs/release-notes/upcoming/` [User-Visible]: does not fire; no player-visible result changed on any recorded frame, and
     `ReadArea`'s new field is not part of the plugin interface (`areas_for_plugins`).
   - README, examples, `docs/plugins.md`, `docs/displays.md`, CONTRIBUTING, AGENTS, `docs/recordings.md`, `docs/game-data.md`:
     no trigger fires; no exported name, command, plugin interface, workflow or table changes.

5. **Checks and commit.** `leafpeek check-rules leafpeek/` exits 0; `tcw validate` reports no errors; the diff-stat over
   `leafpeek/platform`, `pyproject.toml`, `package.json` and `web/library/package.json` is empty (criteria 5 and 6). Write
   `implement/round-1.md`, then commit.

## Verification

- What the tests cannot check: that no output changes on frames outside the tests. The spec's measurement covers it on every
  tall recorded frame in the data folder (1,866 exact doubles, 0 changed results); nothing more is run for it.
- No step needs the game, the owner, `leafpeek/platform/`, a dependency, or a command that rewrites LeafPeek's own files.
