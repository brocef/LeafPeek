# Implement round 2

The work is on branch `web-app-child3`, in the worktree `.claude/worktrees/web-app-child3`, on top of `ceb3008c`; the fixes are commit `b618cdc6`. Merging it is
left to whoever moves the item on. It answers the rejection in `review/round-1.md`: findings 1 to 8 under "Accepted, to fix in
implement round 2", and the decisions on the open questions.

Each test was written first and seen to fail. Where a new test passed at once, that is said below.

## What was done, step by step

### Finding 1: a plugin page kept the last plugin's state

- `App.tsx` keys `PluginPage` by the plugin's name.
- New test in `plugin-page.test.tsx`, "moving to another plugin": two plugins with the same input id, a folded section and an
  own page. After typing, unfolding and the frame's `ready` on the first, the second shows an empty field, a folded section
  and a new frame, which is given nothing until it says `ready`. Typing there sends the second plugin's name.

### Finding 2: the worst-case view, and slower polling

- `tests/plugins/every_part/main.py`, with `many_rows` on:
  - a table of five columns and 216 rows; every cell a price range at the widest numbers, with every field that holds no
    text; the first 187 rows have ids of 102 letters, mostly Hangul;
  - a chart whose band has 3,975 points, three widest numbers each;
  - 65,000 letters of Hangul as the plugin's data.
- Counts: 1,494 panel entries, 19,889 letters, 3,990 chart points, 198 ids, 193,920 bytes of data. The line the plugin writes
  is 946,438 bytes, under the host's 1,000,000.
- The two large parts are made once (`functools.cache`), since the plugin draws on every step.
- Tests in `tests/test_web_page.py`: the C28 test now includes the data and checks the line is at most 97% of `LONGEST`; the
  fake-host test checks the view, as `/view` answers it, is at least 900,000 bytes.
- `PollingConnection` waits 1,000 ms instead of 200 after a view whose text is over 300,000 bytes of UTF-8 (`LARGE_VIEW`,
  `AFTER_LARGE`). New test in `connection.test.ts`: 300,000 bytes waits 200 ms; 300,001 waits 1 second, also for the same
  text again; Hangul is counted in bytes, not letters; a small view goes back to 200 ms.

### Findings 3 to 5: Settings

- **`-0`**: `check()` gives 0 for -0, since JSON sends -0 as 0 and "Saved" waited for a -0 that never came. Tests in
  `allowed.test.ts` (`-0`, `-0.0`, `-0e5`) and `settings.test.tsx` (Saved once the view holds 0).
- **A focused field missing an outside change**: a field notes a value that changed while it had focus and nothing was typed,
  and shows it when left. Typing clears the note, so a value just sent is not replaced by the old one when the field is left
  before the view holds it. Two tests; the second (a sent value kept) passed before the fix too, and guards the fix.
- **Built-in names**: `Settings` reads `view.declarations[owner]` only when `Object.hasOwn` says it is there. Test: a plugin
  named `constructor` in a view with no declarations draws its form.

### Findings 6 to 8: the server and the build test

- **`_plain`** (`web_page.py`) refuses a listed path with a colon, and one whose real place, links followed, is outside the app
  folder. Test: a listed `a:b.js` and a listed link to a file outside are 404; `/` still answers. Each half was broken in
  turn and the test went red.
- **`_own_page`** answers 404 when the page cannot be read. Test: a page path that is gone, and one that is a folder.
- **`tests/test_built_app.py`** leaves `.DS_Store` and `Thumbs.db` out of the outputs, the size and the package check
  (`IGNORED`, `built()`). Test: those files added to a copy's build; it is still current.

### Documents

- `docs/design.md`: 12.5 says how often `PollingConnection` asks; the review history has this decision, with the timing.
- The spec's "The test plugin with every part" and "Risks", and the plan's step 9: the 300,000-byte rule, the data, and five
  columns instead of two.
- The app was rebuilt with `npm run build:app`.

## Measured

- **The view** (a fake host with only `every_part`, `many_rows` on, served as `/view` builds it): 955,207 bytes.
- **jsdom** (Node, `vitest`; the plugin page; median of 10 runs, 3 runs of that):
  - first draw: 134 to 164 ms;
  - a new view with one change (parse, `readView`, redraw): 28 to 30 ms;
  - a new view with every row id changed, so every row is drawn anew: 59 to 62 ms (slowest single run 98 ms).
- **Headless Chromium 159** (the `chrome-headless-shell` already in Playwright's cache, driven over the DevTools protocol by a
  scratch Node script with a scratch profile; the Playwright library is not installed here, and nothing was installed; the
  app's library bundled by Vite into a scratch page; times include style and layout, not paint or the fetch):
  - first draw: 50 to 54 ms;
  - one change: 10.6 to 12.9 ms;
  - every row id changed: 18.3 to 19.0 ms (slowest 27.8 ms).
  - `JSON.parse` took about 1.4 ms and `readView` about 1 ms.
- Both are under the spec's 100 ms. The slower polling applies anyway, as decided.
- Machine: Apple M5 Max.

## Checked just now

On `b618cdc6`:

- `.venv/bin/pytest -q`: 4353 passed, 112 skipped (12 min 26 s), exit 0.
- `npm test` at the root: exit 0. The library's tests: 395 passed. The local app's: 6 passed. Type checks and the import
  check passed.
- `npm run check:next`: exit 0; `/` prerendered as static content.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong, and decisions this round made

- **The spec's byte count for Hangul.** It said three bytes each; the view's JSON writes every letter outside ASCII as
  `\uXXXX`, six bytes for Hangul.
- **900,000 bytes needs more than the panel.** With every panel limit filled, ids as long as the letters allow and widest
  numbers, the drawing was 563,040 bytes. The parts item's 992,352 included 2,000 shapes. The plugin's data stands in for the
  shapes, since 2,000 shapes would cover the game during QA. The spec now says so.
- **"Ids at their longest"** means as long as the 20,000 letters allow with about 200 ids: 102 letters, not the 500 one id
  may have.
- **Five columns, not two**: more cells per row give more bytes per entry. The spec's list now says five.
- **Numbers at their widest** are price ranges and band values near 1e-300 (23 or 24 characters). Times stay real, so the
  chart's time axis is drawn as usual.
- **Slower polling counts bytes of UTF-8**, as the decision says; the length of the text is enough unless it lies between
  100,000 and 300,000 characters.
- **The headless Chromium timing** drove the cached browser directly, as the Playwright library is not in this repository.
- **Values named like built-in names** (`values[setting.name]` in `Form`): left as they are. A missing value there reads a
  function, which shows as an empty field, not a crash.

## Records changed

None: no capability or taxonomy record describes what changed.

## Rejections answered

- `review/round-1.md` (rejected): findings 1 to 8, and the decision on the worst-case view and slower
  polling. The decision on "Saved" after a failed write is left to its own item, as that round says.
