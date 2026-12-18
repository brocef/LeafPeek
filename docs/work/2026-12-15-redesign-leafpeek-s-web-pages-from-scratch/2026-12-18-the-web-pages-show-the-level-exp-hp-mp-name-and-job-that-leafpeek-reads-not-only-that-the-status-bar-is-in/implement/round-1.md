# Implement round 1

The work is on branch `worktree-agent-a000ffd2e6bd4dbf1`, in the worktree `.claude/worktrees/agent-a000ffd2e6bd4dbf1`, in
commit 6090eb29. Merging it into main is left to whoever moves the item on. It answers no rejection, because this is the first
round. The four build instructions of the comment of 2026-12-18T14:35:05Z are followed.

## What was done, by plan step

1. **The engine.** `StateView.picture_time` is the newest picture's time. It is set after the values and after `reading`, and is
   `None` when `reading` says `no_picture`.
2. **The host.** `view()` has `values`, made by `_status_bar_values`. It reads `picture_time` before the snapshot. Its comments
   say why, and that the ages need an input that uses the monotonic clock (instruction 4).
3. **The library.** `readView` reads `values`, and `ViewValue` is exported.
4. **The card.** `StatusBar.tsx` is new, and `Overview` draws it first.
5. **The built app.** Built again after the last edit under `web/` (instruction 3).
6. **Documents and records.** Those the plan lists. README says to read `picture_time` before `snapshot()` (instruction 1).
   `docs/compatibility.md` and the examples need no change.

Criterion 15's test with a higher level has the case of instruction 2: the old character has both names, the new one only the
folded one.

## Tests

| Command | Result |
|---|---|
| `pytest` on test_host, test_web_page, test_built_app, test_web_library, test_host_process, test_host_settings, test_engine and test_reading_status | 281 passed |
| after the last style change and build: `pytest` on test_web_page, test_built_app, test_web_library and test_web_answers | 115 passed |
| `npm test` | 410 passed (404 in the library, 6 in the local app); types and imports checked |
| `npm run check:next` | passed; run before the one-line style change, which changes no export |
| `leafpeek check-rules leafpeek/` | exit 0 |
| `tcw validate` | 0 errors |

The whole Python suite was not run here: it is to be run on main after the merge.

**Seen failing.** The Python tests were seen to fail before the code was written. The web tests were first run with the code in
place. Then each of these was put in place of the right rule, one at a time, and at least one test failed each time:

- *Python:* a value is current when it is `visible`; every value is current while pictures arrive; a value is current only
  under a second old; the snapshot is read before `picture_time`; an age can be below 0; `picture_time` is `None` after any
  failure; `picture_time` is never `None` again.
- *Web:* an old value looks current; age 0 looks old; a line of two values takes the younger age, or ignores a current one;
  `character_name` is always preferred; the folded name is always preferred; a missing key is read as empty; the card is drawn
  without values; an age that makes no sense is accepted; the card comes after the plugins.

The test of an age below 0 passed at first without its rule, because its value was only half a second ahead. It is now 2.5
seconds ahead.

## The page, looked at

The built page was opened in Playwright's headless Chromium with made-up views and an invented name, on a free port.

- **All current, 1280 wide:** six lines in the normal colour, first on the page.
- **One old:** HP is violet with "last known 12 s ago" under it; the other lines are normal.
- **None read:** each line says "? Not read" in grey.
- **All old with a folded name, 900 wide:** all violet; the name's note takes two lines and fits.
- **One old, 760 wide:** fits.
- **500 wide:** the card's values are cut off. Every card on the page is cut off or squeezed at that width.
- **A view without `values`:** no such card, and the rest of the page as before.
- **Light and dark:** the same picture with either system setting, since the look has only a dark theme.

## What the plan or spec got wrong

- The spec said the card needs no new style. A value with a note was not at the right edge. One line in `styles.css` corrects it,
  for every `pairs` part with a note, so plugins' panels too. The spec and the plan now say so.
- The plan did not name `tests/test_engine.py`, which lists the state's public names. It does now.
- The plan has the implementer look at the page in the Claude Chrome profile from a development run. The headless browser was
  used instead, because the owner's own session was running.

## Left as it is

The page at 500 pixels wide was like this before. Phones, tablets and a light theme are outside the redesign (its main spec,
non-goals).

## Records

`tools/plugins-web-page` and `apps/displays` are changed, as `capabilities.yaml` declares. No taxonomy term changed.
