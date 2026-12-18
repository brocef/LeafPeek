# Plan: with `font_set: auto`, a browser's pictures are read with the letters of the browser's system

Built on Windows, on branch `auto-letters`. Each step's tests are written first and seen to fail. Only the affected test
files are run while the owner plays: `tests/test_browser_share.py`, `tests/test_glyphs.py` (if present), and
`tests/test_engine*.py` where it uses `pictures_from`.

1. **`system_of`** (D1). Add it to `leafpeek/tools/browser_share.py`, beside `ABOUT`. It is a pure function with no
   imports. Tests in `tests/test_browser_share.py` cover each case of criterion 1.

2. **`SharedInput.pictures_from`** (D2, D4).
   - `_follow` keeps the `about` that `latest()` returns.
   - Before `self._frames.submit(png)`, it sets `self._from = system_of(about.get("browser"))`.
   - When `self._from` differs from the last value told, or no value has been told yet, it says the D4 line through
     `_say`.
   - A `pictures_from` property returns `self._from`, which is None in `__init__`.

   Tests in `tests/test_browser_share.py`, using the real `Share` as the tests there already do:
   - None before any picture;
   - Win32, then MacIntel, then no `browser`, each read back after `next()` gives that picture;
   - the told lines are exactly three, one per change, for five pictures (Win32, Win32, MacIntel, MacIntel, none).

3. **The engine and `browser-app`** (D3). There is no code change here, as `Engine.font_set()` already calls
   `choose_set(self._font_set, self._frames.pictures_from)`. Tests:
   - an `Engine` on a `SharedInput` with `font_set="auto"` gives `windows` after a Win32 picture, and with `"crossover"`
     gives `crossover`;
   - `browser_app.host_for(...)` on a `Share` with one made Win32 picture whose job is drawn with the Windows letters (the
     status bar tests' `frame_with`, doubled and put through `browser_like`). Its values give the job with `auto`, and none
     with `crossover` set in its settings file. If a job the Windows letters read but the Mac's do not cannot be made from
     the status bar test frames, the test checks `Engine.font_set()` and the kept reading's `font_set` instead, and the
     implement round says so.

4. **Documents** (criterion 6):
   - the Chrome on Windows row in `docs/compatibility.md`;
   - the gap of `docs/capabilities/tools/browser-share/tcw-capability.yaml`;
   - design section 9's "Which set reads a picture" paragraph, and the `SharedInput` part of section 5.5 if it lists
     `pictures_from`;
   - a release note under "Changed": "Sharing the game from a browser on Windows needs no letters setting: with
     `font_set: auto` the share's pictures are read with Windows letters."

5. **Measure** (criterion 7). A scratch script, not committed, applies `system_of` to each `about.browser` in the kept
   pictures' `pictures.json`. It reads the 240 pictures with the set `choose_set("auto", …)` gives, and reports the counts
   beside the spec's. Nothing is written in the data folder.

6. **Checks.** `leafpeek check-rules leafpeek/`, `tcw validate`, and the affected test files one at a time. The full suite
   waits until the owner stops playing. Then implement round 1, push, and tell the orchestrator.
