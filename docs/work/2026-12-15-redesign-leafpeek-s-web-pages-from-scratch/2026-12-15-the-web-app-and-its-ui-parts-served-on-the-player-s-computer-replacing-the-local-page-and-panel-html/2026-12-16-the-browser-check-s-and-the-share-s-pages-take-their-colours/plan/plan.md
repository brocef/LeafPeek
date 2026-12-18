# Plan: the browser check's and the share's pages take their colours from `look.css`

Child 4 of the web app (part 1 of the web redesign). Written 2026-12-16 at the plan stage, from this item's accepted spec
(`../spec/spec.md`) and the orchestrator's comment of 2026-12-16T20:19:18Z.

## What changed since the spec

The orchestrator accepted the spec with one addition: this child corrects the opening of `docs/look.md`, which still says
"Nothing draws with the look yet" (`docs/look.md:12`). The spec listed that under "Non-goals"; the comment moves it into
this child. Step 3 does it.

## Files this child touches

Nothing else is changed. This list is what the worktree beside child 1 must expect.

| File | Step | Shared with another item? |
|---|---|---|
| `leafpeek/tools/browser_check.py` | 1 | "Make the test suite fast" (at plan, not being built) changes its waits |
| `leafpeek/tools/browser_share.py` | 1 | no |
| `tests/test_browser_check.py` | 1, 2 | "Make the test suite fast" changes its waits |
| `tests/test_browser_share.py` | 1, 2 | "Make the test suite fast" changes its waits |
| `tests/test_look.py` (`READERS` only, `:332-333`) | 1 | child 1 changes another function; child 3 removes one `ALLOWED` entry |
| `leafpeek/tools/browser_check.html` (head only) | 2 | no |
| `leafpeek/tools/browser_share.html` (head only) | 2 | "The game's place in a browser's picture" (at request) will change its script, not its head |
| `docs/look.md` (opening paragraphs, above the generated tables) | 3 | no |
| `docs/release-notes/upcoming/2026-12-16-the-browser-check-s-and-the-share-s-pages-take-their-colours.md` (new) | 3 | no |

Each shared file is changed in a different place from the other item, so a merge is mechanical: whichever lands second
rebases.

## Step 1. The `/look.css` route on both servers

Do this first, so that when step 2 links the stylesheet, the link already works.

### Changes

`leafpeek/tools/browser_check.py`:

- Add `from leafpeek import look` to the imports, beside the other `leafpeek` imports.
- In `Check.__init__`'s `Handler.do_GET` (`:141-147`), add one branch after the `/` branch:
  `elif self.path.split("?")[0] == "/look.css":` then `self._answer(200, look.text("look.css").encode("utf-8"), "text/css")`.
  This server's `_answer` adds `; charset=utf-8` itself (`:131`), so the header is exactly `text/css; charset=utf-8`.
- The `Host` check stays the first branch, so a wrong `Host` is 403 for `/look.css` too.
- Add a short comment on the branch: the page's colours and type, read at each request so a change to the look shows
  without restarting.

`leafpeek/tools/browser_share.py`:

- Add `from leafpeek import look` to the imports, beside `from leafpeek import platform`.
- In `Share.__init__`'s `Handler.do_GET` (`:62-83`), add one branch after `elif where.path == "/":`:
  `elif where.path == "/look.css":` then
  `self._answer(200, look.text("look.css").encode("utf-8"), "text/css; charset=utf-8")`.
  This server's `_answer` uses the kind as given (`:51-53`), so the full type is passed. It is placed before the
  `/latest` branches, so it needs no `X-LeafPeek` header.
- Same short comment as above, adding that the share promises never to need a restart when LeafPeek changes (its
  docstring, `:3-6`).

`tests/test_look.py`: add `"tools/browser_check.py"` and `"tools/browser_share.py"` to `READERS` (`:332-333`), and add
"the browser check's and the share's pages, through /look.css" to the comment above it. Change nothing else in the file.

New tests in `tests/test_browser_check.py`, using its `check` fixture and an `http.client.HTTPConnection` as
`test_the_page_is_served_only_to_its_own_address` (`:49`) does:

- `test_the_look_is_served_to_its_own_address`: `GET /look.css` answers 200; `Content-Type` is exactly
  `text/css; charset=utf-8`; the body equals `look.text("look.css").encode("utf-8")` and equals the bytes of
  `leafpeek/look/look.css` with every `b"\r\n"` replaced by `b"\n"`. The same `GET` with `Host: evil.example` answers 403.
  (Criteria 1 and 2.)
- `test_the_look_is_read_at_each_request(check, monkeypatch)`: after the server has started,
  `monkeypatch.setattr(leafpeek.look, "text", lambda name: "/* changed */")`, then `GET /look.css` answers
  `b"/* changed */"`. (Criterion 3.)

New tests in `tests/test_browser_share.py`, using its `ask` helper and `share` fixture, with the same two names and the same
checks. The first one sends no `X-LeafPeek` header (`ask` sends none unless asked). (Criteria 1 to 3.)

The path to `look.css` in the tests is `Path(look.__file__).with_name("look.css")`, so it is the same file `look.text`
reads, in the repository or in a worktree.

### Done when

- `.venv/bin/pytest tests/test_browser_check.py tests/test_browser_share.py tests/test_look.py` passes, including
  `test_only_the_ui_parts_and_the_canvases_read_the_look_yet` with the two new readers.
- Every test in the two tools' files that existed before this step passes with no edit (criterion 8, second half).

## Step 2. The two pages use the look

### Changes

`leafpeek/tools/browser_check.html`: add the line `<link rel="stylesheet" href="/look.css">` after `<title>` and before
`<style>`, and replace the `<style>` element's rules with these (same order, one rule per line as today):

```css
  body { font: var(--type-body-weight) var(--type-body-size)/var(--type-body-line) var(--face); letter-spacing: var(--type-body-tracking); background: var(--canopy); color: var(--vellum); margin: 32px; max-width: 900px; }
  h1 { font: var(--type-display-weight) var(--type-display-size)/var(--type-display-line) var(--face); letter-spacing: var(--type-display-tracking); }
  h2 { font: var(--type-title-weight) var(--type-title-size)/var(--type-title-line) var(--face); letter-spacing: var(--type-title-tracking); }
  button { font: var(--type-label-weight) var(--type-label-size)/var(--type-label-line) var(--face); letter-spacing: var(--type-label-tracking); color: var(--vellum); background: var(--understory); border: var(--border) solid var(--bark); border-radius: var(--leaf-btn); padding: 8px 16px; margin-right: 8px; cursor: pointer; }
  button:hover { border-color: var(--lantern); }
  button:focus-visible { outline: var(--focus-width) solid var(--lantern); outline-offset: var(--focus-offset); }
  table { border-collapse: collapse; margin-top: 16px; }
  td { padding: 3px 14px 3px 0; vertical-align: top; }
  td:first-child { color: var(--lichen); }
  pre { font: var(--type-mono-weight) var(--type-mono-size)/var(--type-mono-line) var(--mono); letter-spacing: var(--type-mono-tracking); background: var(--understory); border-radius: var(--leaf); padding: 12px; white-space: pre-wrap; }
  [hidden] { display: none; }
```

`leafpeek/tools/browser_share.html`: the same `<link>` line in the same place, and its `<style>` rules become the `body`,
`h1`, `button`, `button:hover`, `button:focus-visible` and `[hidden]` rules above, word for word (the share's page has no
`h2`, table or `pre`).

Notes on the rules:

- They follow the spec's table "The pages" row by row. The only additions are `letter-spacing` from each type step's
  `tracking` value, so `h1` gets the display step's slight tightening (`-0.02em`), and `cursor: pointer` on buttons, as
  `leafpeek/host/web/panel.html:12` has. Both name only the look's variables, so criteria 5 and 6 still hold.
- Every variable named above was checked on 2026-12-16 to be defined in `leafpeek/look/look.css`'s `:root`.
- Margins, padding, `max-width`, `border-collapse`, `vertical-align`, `white-space` and `[hidden]` keep today's values.
- Nothing after `</style>` changes in either file: not the words, not the buttons, not the script.

New tests, one pair in each of `tests/test_browser_check.py` and `tests/test_browser_share.py`, each reading its own module's
`PAGE` file as text:

- `test_the_page_links_the_look`: the line `<link rel="stylesheet" href="/look.css">` appears exactly once, and before
  `<style>`. (Criterion 4.)
- `test_the_page_has_no_colour_of_its_own`: no match of
  `#(?:[0-9A-Fa-f]{8}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{4}|[0-9A-Fa-f]{3})\b` in the whole file, and none of `rgb(`, `rgba(`,
  `hsl(`, `hsla(` with case ignored; and every `var(--name)` in the file names a variable defined in `look.css`'s
  `:root` (a line matching `^\s*--name:`, read from `look.text("look.css")`). (Criteria 5 and 6.)

The hex pattern was run against both pages' scripts on 2026-12-16 and finds nothing there, so the test can check the whole
file rather than only its `<style>`.

### Done when

- `.venv/bin/pytest tests/test_browser_check.py tests/test_browser_share.py` passes, old tests unedited.
- `git diff -- leafpeek/tools/browser_check.html leafpeek/tools/browser_share.html` shows changes only between `<title>`
  and `</style>`. (Criterion 8, first half; the implementer pastes the line ranges into the review round.)
- Criterion 7 is checked by the reviewer, reading the two `<style>` elements against the spec's table. No test is written
  for it: a test that matched these exact rule texts would only repeat the file.

## Step 3. Documents (Documentation Sync)

### Changes

`docs/look.md`, the opening above the generated tables (the tables, between the `<!-- The tables below …` and
`<!-- End of the generated tables. -->` lines, are not touched, so `python -m leafpeek.look.build` does not need to run):

- Replace line 12, "Nothing draws with the look yet. The redesigned overlay and web pages start using it in their later
  parts.", with a sentence saying what draws with it today: the overlay on the game (its layout, cards and tones, and the
  canvases' fonts), the plugins' panels on the local web page (`panel.html`, through `/look.css`), and the browser check's
  and the share's pages (through `/look.css`); the rest of the web pages take it up in the later parts of the web
  redesign.
- Lines 6 and 7 say the overlay and the web pages "will read" the look. Change "will read" to "reads" in both, since a
  corrected line 12 under them would otherwise contradict them. This is the same correction, kept to those two words.

`docs/release-notes/upcoming/2026-12-16-the-browser-check-s-and-the-share-s-pages-take-their-colours.md` (new), with no `#`
title:

```markdown
## Changed

- The pages that `leafpeek browser-check` and `leafpeek browser-share` open now have LeafPeek's own colours and type, like
  the overlay and the plugins' panels. Their buttons are styled to match and show a clear outline when chosen with the
  keyboard. What the pages say and do is unchanged.
```

The documentation entries, each evaluated:

| Entry | Fires? | Why |
|---|---|---|
| `docs/release-notes/upcoming/` [User-Visible] | yes | A player who runs either tool sees the new look. File above. |
| `README.md` [Public-API], [Public-CLI-API], [Public-Engine-API] | no | No feature, command, option or exported name changes. |
| `examples/`, `examples/web_page.py` | no | Nothing they use changes. |
| `docs/plugins.md` [Public-Plugin-API] | no | Nothing about plugins changes. |
| `docs/displays.md` [Public-Display-API] | no | These pages are not displays of the view (parent plan, "Documentation Sync"). |
| `docs/design.md` [Design-Decision] | no | No decision changes; the parent's spec holds them. |
| `CONTRIBUTING.md`, `AGENTS.md` | no | How people and agents work does not change. |
| `docs/recordings.md`, `docs/game-data.md`, `docs/items.md` | no | Not touched. |
| `docs/compatibility.md` [Compatibility] | no | No system, browser, way of sharing or reader limit changes. |

`capabilities.yaml` already declares empty lists (spec, "Capability changes"); no capability or taxonomy record changes.

### Done when

- `.venv/bin/pytest` (the whole suite) passes.
- `.venv/bin/leafpeek check-rules leafpeek/` exits 0.
- `tcw validate` passes.
- The release-notes file exists. (Criterion 10.)

## Verification

What the tests cannot check, and who checks it:

- **The pages look right in a browser** (the colours applied, the button's look, the focus outline, nothing moved): the
  owner, in the QA plan's steps 1 to 4 (comment of 2026-12-16T20:18:54Z). The implementer may also open each page once in
  the dedicated Claude Chrome (a `Check` or `Share` on port 0, no game needed for the page itself) and look; that is a
  check by eye, not a test.
- **Windows and its line endings**: QA step 5 runs the two tools' tests and `tests/test_look.py` on the Windows PC. The
  tests compare the served text with the file's bytes after `\r\n` becomes `\n`, so they hold either way.
- **Criterion 7** (each row of the spec's table applied): the reviewer, by reading.

## Self-review against the spec

- Criteria 1, 2, 3: step 1's tests. 4, 5, 6: step 2's tests. 7: step 2, by the reviewer. 8: step 1 (old tests unedited)
  and step 2 (the diff). 9: step 1 (`READERS`). 10: step 3. The orchestrator's addition (`docs/look.md:12`): step 3.
- Every step traces back to the spec: step 1 to "The `/look.css` route" and "Tests", step 2 to "The pages" and "Tests",
  step 3 to "Documents" and the orchestrator's comment.
- The tests pass after each step: step 1 adds the readers to `READERS` in the same step that adds the imports, and adds the
  route before any page links it; step 2 changes only the pages and their tests; step 3 only documents.
- No blockers: the parent's plan says this child fits beside any sibling, and nothing here depends on another item.
