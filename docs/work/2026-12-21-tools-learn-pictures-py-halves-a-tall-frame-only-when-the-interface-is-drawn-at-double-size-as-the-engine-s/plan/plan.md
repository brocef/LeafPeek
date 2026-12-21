# Plan: tools/learn_pictures.py halves a tall frame only when the interface is drawn at double size

## Steps

1. **Tests first.** Add to `tests/test_learn_pictures.py` a parametrized test of `frames()` alone. It writes made frames
   (from `tests/test_status_bar.py`'s `frame_with`) as PNG files into a temporary recording folder (`tmp_path/rec/frames/`),
   loads the tool as the other tests do (`test_curly_apostrophe.learn_pictures`), and calls `frames(str(folder))`, which
   `data.recording_path` takes as given. Cases:
   - 1280 x 1600, status bar at normal size: unchanged (criterion 1).
   - 1280 x 800 repeated to 2560 x 1600: equal to `pixels[::2, ::2]` and 1280 x 800 (criterion 2).
   - 1366 x 768: unchanged (criterion 3).
   Each case also asserts `_scale` gives what the case expects, so the made picture is the one it claims to be.
   Done when: the normal-size case fails on the current code, and the other two pass (criterion 4). Never run `main()`.
2. **The fix.** In `tools/learn_pictures.py`, import `_scale` from `leafpeek.engine.analysis` and replace the
   `pixels.shape[0] >= 1440` test in `frames()` with `_scale(pixels) == 2`. Done when: all of step 1's cases pass, and
   `tests/test_learn_pictures.py`, `tests/test_curly_apostrophe.py`, `tests/test_shop_shortened.py` and `tests/test_own_tree.py`
   (the tests that load this tool) pass.
3. **Checks.** `leafpeek check-rules leafpeek/` exits 0 and `tcw validate` passes.

## Documentation Sync

- `docs/items.md` [Item-Pictures]: does not fire. How item pictures are learned and stored is unchanged; the page never
  describes the tool's halving.
- `docs/release-notes/upcoming/` [User-Visible]: does not fire; a developer tool only.
- `docs/compatibility.md` [Compatibility]: does not fire; what the readers work with is unchanged.
- The other entries (README, examples, plugins, displays, design, CONTRIBUTING, AGENTS, recordings, game-data): do not fire.

## Verification

- The tool is not run on a real recording: it would rewrite `leafpeek/tables/pictures.json`. Its halving is checked through
  `frames()` alone, with made pictures.
