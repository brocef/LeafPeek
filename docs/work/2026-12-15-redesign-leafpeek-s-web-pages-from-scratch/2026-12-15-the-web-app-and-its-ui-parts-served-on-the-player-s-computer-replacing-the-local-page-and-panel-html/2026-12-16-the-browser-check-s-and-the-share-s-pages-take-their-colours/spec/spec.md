# Spec: the browser check's and the share's pages take their colours from `look.css`

Work item: child 4 of "The web app and its UI parts, served on the player's computer" (part 1 of the web redesign).
Written 2026-12-16 at the spec stage.

The parent's spec (`../spec/spec.md`) is the contract and is accepted: its section "The browser check's and the share's
pages", its criterion 7, its criterion 17 for the two HTML files, and criterion 34 for what this child adds. The parent's
plan, "Step 4", names the files. This spec makes those exact for this child and reopens nothing the parent settled. Claims
not checked in the code are marked **(assumption)**.

## Capability changes

None. `tools/browser-check` and `tools/browser-share` (`docs/capabilities/tools/browser-check/`, `…/browser-share/`) say
what a player can do with the two tools: check what a browser's screen sharing gives, and keep the game shared. Both stay
true word for word. Only the pages' colours, type and corners change, which no capability record describes. No taxonomy term
is added or changed. `capabilities.yaml` declares empty lists.

A player still sees the change, so the release notes get an entry (see "Documents").

## Problem

The two developer tools serve a page each, and both pages have hand-written colours and a plain system font, unlike the rest
of LeafPeek:

- `leafpeek/tools/browser_check.html:5` sets the page to `background: #12171c; color: #dde` and `font: 15px system-ui`;
  `:9` sets the table's first column to `#9ab`; `:10` sets the result box to `#1c232a`. (The parent's Problem 6 cites `:5,10`;
  `:9` is the third.)
- `leafpeek/tools/browser_share.html:5` sets the same background, text colour and font.
- Their buttons have no style at all (`browser_check.html:6`, `browser_share.html:6` set only font, padding and margin), so
  each browser draws its own light grey buttons on the dark page.

Neither server can serve the shared look today:

- `leafpeek/tools/browser_check.py:141-147`: `do_GET` answers 403 for a wrong `Host`, the page for `/` (with or without a
  query, since the page is opened with `?seconds=`), and 404 for anything else.
- `leafpeek/tools/browser_share.py:62-83`: `do_GET` answers 403 for a wrong `Host`, the page for `/`, 404 for anything but
  `/latest`, and `/latest` only with the `X-LeafPeek: reader` header.

The shared look is `leafpeek/look/look.css`, CSS variables written from `look.json` by `python -m leafpeek.look.build`.
`leafpeek.look.text("look.css")` (`leafpeek/look/__init__.py:153-157`) reads it from wherever LeafPeek is installed, and
`leafpeek/host/web_page.py:92-93` already serves it for the local page the same way.

## Goals

1. Both pages take every colour, their type and their corners from `look.css`, so they look like the rest of LeafPeek and
   follow a change to `look.json` with no edit of their own.
2. Each server answers `/look.css` with the packaged `look.css`, behind the `Host` check it already has.
3. The pages' layout, words and script do not change.

## Non-goals

- **Any change to what the pages do or say.** Their script, their text, their buttons and their order stay as they are.
  The share page's sharing size (the item "The game's place in a browser's picture", at request, changes
  `browser_share.html`'s script) is not touched here.
- **Spacing from the look.** The parent asks for colours, type and corners. Margins and padding stay the pixel values the
  pages have today, so the layout does not move.
- **The mark as the tab's icon** (`/mark.svg`). The parent gives `/mark.svg` to the web app only (its criterion 6); these
  pages keep no favicon.
- **Other pages with hand-written colours.** The repository-wide sweep (below) finds three more, each owned elsewhere.
- **`docs/look.md`'s opening**, which still says "Nothing draws with the look yet" (`docs/look.md:12`). That has been stale
  since the overlay began drawing with the look; it is reported to the orchestrator, not fixed here.
- **A Content-Security-Policy beyond today's.** Both servers send only `frame-ancestors 'none'`
  (`browser_check.py:134`, `browser_share.py:54`), which allows a stylesheet from the same address. It stays as it is.

### The sweep

Every file Git tracks ending in `.html`, `.css`, `.js` or `.svg`, outside `docs/work/`, was searched with criterion 17's
pattern (below). Besides the two pages here, it finds:

| File | Why it is not this child's |
|---|---|
| `leafpeek/look/look.css`, `leafpeek/look/mark.svg` | the look's own files, written from `look.json` |
| `docs/brand/leafpeek-icon.svg` | the owner's icon, a picture |
| `leafpeek/plugins/market_analyzer/web/index.html` (17 colours) | the Market Analyzer's own page, which part 2 of the web redesign replaces with UI parts |

The hand-written colours in Python files are covered by `tests/test_look.py`'s `ALLOWED` list (`:293-301`): the local
page `web_page.py` goes in child 3, the settings window in the overlay's part 5.

## Design

### The pages

Each page gains one line, `<link rel="stylesheet" href="/look.css">`, placed before its `<style>` element, exactly as
`leafpeek/host/web/panel.html:6` does. Its `<style>` element then names colours, type and corners only as `var(--…)` names
that `look.css` defines. The choices, following `panel.html:8-13` where it already chose:

| What | From the look |
|---|---|
| Page background | `--canopy` |
| Page text | `--vellum` |
| Body type | the `body` step: `--type-body-weight`, `--type-body-size`, `--type-body-line`, face `--face` |
| `h1` | the `display` step (`--type-display-…`), face `--face` |
| `h2` (the check's "Result") | the `title` step (`--type-title-…`), face `--face` |
| Table's first column (the check) | `--lichen` |
| The result box `pre` (the check) | background `--understory`; corners `--leaf`; type the `mono` step, face `--mono` |
| Buttons | background `--understory`, text `--vellum`, border `--border` wide in `--bark`, corners `--leaf-btn`; type the `label` step; on hover the border `--lantern` |
| A button with keyboard focus (`:focus-visible`) | an outline `--focus-width` wide in `--lantern`, `--focus-offset` away |

Margins, padding, `max-width`, `border-collapse`, `vertical-align`, `white-space` and the `[hidden]` rule keep today's
values. Only the `<style>` element and the new `<link>` line change; everything below `</style>` is untouched.

Why these: they are the look's surface, text and quiet-label colours, the same ones `panel.html` uses, so the three pages a
developer opens look alike. The focus outline follows the parent's criterion 31 for the web app; a styled button would
otherwise rely on each browser's own ring.

### The `/look.css` route

Both servers gain one branch in `do_GET`, after the `Host` check and alongside `/`:

- The path without its query is exactly `/look.css`. Any other spelling (`/look.css/`, `/LOOK.CSS`, `/x/look.css`) keeps
  today's 404.
- The answer is 200 with `Content-Type: text/css; charset=utf-8`, and the body is `look.text("look.css")` encoded as
  UTF-8, read **at each request**. The share runs for a long time and its docstring promises that changing LeafPeek never
  needs it restarted (`browser_share.py:3-6`); reading at each request keeps that true for the look.
- The module imports the look as `from leafpeek import look` and calls `look.text`, as `web_page.py:10,93` does. A test
  can then replace `leafpeek.look.text` to see that the file is read at each request.
- The other headers are each server's usual ones (`_answer`): `Cache-Control: no-store`, the `frame-ancestors`
  policy, and on the share `X-Share`.
- On the share, `/look.css` needs no `X-LeafPeek` header: that header guards the pictures (`browser_share.py:33,70`), and a
  stylesheet link cannot send it.
- A wrong `Host` header is 403 for `/look.css` too, since the `Host` check comes first in both `do_GET`s.
- `POST` is not changed: a `POST` to `/look.css` gets what any `POST` to a path other than `/picture` or `/done` gets today.

Line endings: `look.text` reads the file as text, so a checkout whose Git writes `\r\n` (Windows, with `core.autocrlf`)
still serves `\n` endings. The tests therefore compare the body with `look.text("look.css").encode("utf-8")`, and with the
file's bytes after `\r\n` is made `\n`, never with the raw bytes alone. This matches the parent's choice of no
`.gitattributes` (its Decision 15).

### Tests

In the tools' own test files, so that no two children edit one test function (parent's plan, note 8):

- `tests/test_browser_check.py` and `tests/test_browser_share.py`: `/look.css` is served as described; a wrong `Host` is
  403; it is read at each request; the page links it; the page names no colour (criteria 1 to 6).
- `tests/test_look.py`: `READERS` (`:332-333`) gains `"tools/browser_check.py"` and `"tools/browser_share.py"`. Child 1
  changes another function of the same file (the check that `look.build`'s output is current) and child 3 removes one
  `ALLOWED` entry; each is a separate hunk.

The search pattern for a hex colour is the parent's criterion 17's, with a word boundary (parent's plan, note 8):
`#(?:[0-9A-Fa-f]{8}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{4}|[0-9A-Fa-f]{3})\b`. Today it finds `#12171c`, `#dde`, `#9ab` and
`#1c232a` in `browser_check.html`, and `#12171c` and `#dde` in `browser_share.html` (run on 2026-12-16), and nothing in
either file's script.

### Documents

- `docs/release-notes/upcoming/2026-12-16-the-browser-check-s-and-the-share-s-pages-take-their-colours.md`, under
  `## Changed`: the browser check's and the share's pages now have LeafPeek's own colours and type. [User-Visible] fires
  because a player who runs these tools sees it.
- Not fired, each checked: `docs/displays.md` (these pages are not displays of the view; the parent's plan says so),
  `docs/compatibility.md` (no system, browser, way of sharing or reader limit changes), `README.md` (no command or option
  changes), `docs/design.md` (no decision changes; the parent's), `CONTRIBUTING.md` and `AGENTS.md` (no change to how
  anyone works), `docs/look.md` (its tables are written by `look.build`; see Non-goals for its stale opening).

## Acceptance criteria

Each is checked as written. "Both servers" means `Check` in `leafpeek/tools/browser_check.py` and `Share` in
`leafpeek/tools/browser_share.py`, each started on port 0 as their tests do today. Parent criteria in brackets.

1. **Served** [7]. On both servers, `GET /look.css` with the server's own `Host` answers 200, its `Content-Type` is
   exactly `text/css; charset=utf-8`, and its body equals `look.text("look.css").encode("utf-8")`, which equals
   `leafpeek/look/look.css`'s bytes with every `\r\n` made `\n`. On the share this holds with no `X-LeafPeek` header.
2. **Guarded** [7]. On both servers, `GET /look.css` with `Host: evil.example` answers 403.
3. **Read at each request.** On both servers, with `leafpeek.look.text` replaced (in a test) after the server started by a
   function giving a different text for `"look.css"`, the next `GET /look.css` answers that text.
4. **Linked** [7]. Each of `browser_check.html` and `browser_share.html` contains the line
   `<link rel="stylesheet" href="/look.css">` exactly once, before its `<style>`.
5. **No colour of its own** [17]. Neither HTML file contains a match of the pattern in "Tests", nor `rgb(`, `rgba(`,
   `hsl(` or `hsla(` (case ignored).
6. **Only the look's names.** Every `var(--name)` in either HTML file names a variable that `leafpeek/look/look.css`
   defines (a line `--name:` inside its `:root`).
7. **The look applied.** Each `<style>` element follows the table in "The pages": each row's element uses the named
   variables. The reviewer checks this by reading the two `<style>` elements against the table.
8. **Nothing else changed.** `git diff` of each HTML file changes only lines inside its `<style>` element and adds the
   `<link>` line; nothing after `</style>` changes. Every test in `tests/test_browser_check.py` and
   `tests/test_browser_share.py` that exists today passes with no edit, so `/`, `/latest`, `/picture`, `/done` and the
   refusals behave as before.
9. **The look's readers** [34]. `tests/test_look.py`'s `READERS` contains `tools/browser_check.py` and
   `tools/browser_share.py`, and `test_only_the_ui_parts_and_the_canvases_read_the_look_yet` passes.
10. **Checks** [34]. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` pass, and
    the release-notes file named in "Documents" exists.

## Risks

- **Line endings on Windows.** Handled by serving `look.text`'s text and comparing as criterion 1 says. Whether the
  Windows PC's checkout uses `\r\n` is an **assumption** either way; criterion 1 holds in both cases, and the QA plan runs
  the tests there.
- **A page opened while the server is stopping** may get the page but not its stylesheet. It then shows in the browser's
  default colours, still readable and working. Nothing to do.
- **Overlapping work on the same files.** The item "Make the test suite fast" (at plan) changes waits in
  `tests/test_browser_share.py`, `tests/test_browser_check.py` and `browser_check.py` (its plan, lines 188-197). This child
  adds new test functions and one branch of `do_GET`, so a merge is mechanical; whichever lands second rebases. The item
  "The game's place in a browser's picture" (at request) will change `browser_share.html`'s script, which this child does
  not touch.
- **Importing the look in the share.** `import leafpeek.look` checks `look.json` when it loads (`look/__init__.py:160`), so
  a broken `look.json` would stop `leafpeek browser-share` from starting. Today the share does not load the look at all
  (checked 2026-12-16: importing `leafpeek.tools.browser_share` leaves `leafpeek.look` unloaded), while the check already
  does through its imports. `look.json` is checked by `tests/test_look.py`, and `leafpeek run` and the check already
  depend on it the same way. Accepted.
