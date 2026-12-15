# Plan: UI parts and tones in the plugin protocol

Spec: `../spec/spec.md`. Five steps; `.venv/bin/pytest` passes after each. Blocked by the shared look (its
`leafpeek.look` gives the tones' colours and `look.css`); start once that item is merged into `main`.

The view's form changes in step 3 only, together with every display and test that reads it, so no step leaves a
display reading a form it does not know.

Revised after review round 1: the spec's "Review round answers" lists what changed.

## Step 1. The kit's parts and tones

- **Creates:** `leafpeek/ui_parts.py`: `TONES`, `MARKS`, `TIME_FORMS`, `BIGGEST` (2^53 − 1), the value class `Cell`
  (with `price_range` and `time`/`time_form`), the parts (`Pairs`, `Stat`, `Progress`, `Notice`, `Table` with
  `title` and paging, `TableRow`, `Section`, `Chart` with `empty` and `clip`, `Series` with `mark`, `Band`,
  `Reference`, `TimeRange`, `Chips`, `Choice`, `Input`), the shapes `Outline` and `Label`, and a kit `Line` with
  `tone` and `thickness` (same positional fields as `leafpeek.overlay.Line`; with neither tone nor colour it sends
  `#00ff00`, as today). Each is a frozen dataclass that checks its fields when made (numbers within `BIGGEST`, `bool`
  not a number) and has `message()`, its JSON as the spec's tables give it, leaving out fields at their defaults.
- **Changes:** `leafpeek/plugin.py`:
  - exports the new names; `Line` becomes the kit's `Line`;
  - `Button` gains `id=None` (the text when not given);
  - `Row` gains `tone=None`, `mark=None` and `mono=False`; with none of them it sends today's untyped row; `colour`
    and `tone` together raise `TypeError`;
  - `Plugin.drawing()` sends parts in `panel` and the new shapes in `shapes` (adding `outline` and `label` to
    `SHAPES`), and collects every id (buttons, table rows, chips, inputs, paged tables) into its actions, raising
    `ValueError` on a repeated one;
  - `Plugin.receive` handles `input` (the input's action, called with the text) and `page` (the table's `page`,
    called with the offset); an unknown id is ignored. `hello`'s `leafpeek` becomes `Plugin.leafpeek_version`
    (`None` when absent).
- **Creates:** `tests/test_ui_parts_kit.py`: each class's message; field checks (unknown tone, strength on
  `warning`, `bool` as a number, 2^53 as a number, tone with colour, a price range with low above high); repeated ids;
  `Row` both ways; `input` and `page` reaching their actions; a click on a chip and a table row reaching theirs;
  `leafpeek_version` from `hello`, and `None` from an older `hello`.
- **Done when:** spec criterion 5 holds and the full suite passes (the host does not yet accept the new forms; no
  plugin in the repository sends them).

## Step 2. The display reader and formats

- **Creates:** `leafpeek/host/ui_parts.py` with `read(plugin_view) -> dict` (the spec's "Displays are lenient": every
  field filled in, numbers outside "Numbers" treated as missing, the unknown-part line, unknown shapes skipped, never
  raising, also for `10**400`), `short_price`, `exact_price`, `price_range_text`, `number_text`, `age_text` and
  `clock_text`. Rounding works on the exact figure (`decimal.Decimal` with `ROUND_HALF_UP` on the absolute value),
  never `round` or float formatting; separators are always `,` and `.`, whatever the computer's locale.
- **Creates:** `tests/ui_parts/display.json` and `tests/ui_parts/formats.json` (cases as the spec's "Shared examples"
  says: the number bounds in `display.json`; 999,499, 999,500, 999,999, 1,225,000, 1,235,000 and 3,999,999, a price
  range, ages at each unit's edges, and a clock in UTC in `formats.json`), and `tests/test_ui_parts_display.py`, which
  runs both files and the 1,000 random JSON values with a fixed seed (whole numbers up to `10**400` among them).
- **Done when:** spec criteria 3 and 9 pass. Nothing uses `read` yet.

## Step 3. The host checks and converts; today's displays follow

This is the riskiest step: the view's form changes. Its tests are written first, from steps 1 and 2.

- **First, measure the limits.** Before the limits are written into `leafpeek/host/plugins.py`, a throwaway script
  (not committed) builds one drawing at every proposed limit at once (2,000 shapes, 5,000 panel entries, 10,000
  points, 50,000 letters, 200 ids), checks it with the new `Drawing.of`, and records the view's size as JSON and the
  time to check it. Put the figures in a comment on this item. If the view is over 1 MB (`LONGEST`) or checking takes
  over 50 ms on the owner's Mac, lower the limits until neither holds, and update the spec's "Limits" and
  `docs/plugins.md` to match.
- **Changes:** `leafpeek/host/ui_parts.py` gains `check_panel`, `check_shape` and the colour map, raising `Wrong`
  (moved to this module and imported back into `leafpeek/host/plugins.py`, so its name stays importable there). Every
  `Wrong` names its place by position and LeafPeek's own field names ("panel 2, table, row 14, cell 3: …"), never an
  unknown key or text the plugin sent. Converted rows and labels get `mark: "none"`. Numbers in parts are checked
  against `BIGGEST`; `FARTHEST` stays for shape numbers only.
- **Changes:** `leafpeek/host/plugins.py`:
  - `Drawing` keeps `shapes` and `panel` as checked JSON (tuples of dicts), converted from old forms;
    `Drawing.to_json()` returns them as they are;
  - the limits become the spec's, as measured (implement found the first proposal over 1 MB and lowered it: 1,500 panel
    entries, 20,000 letters and 4,000 points; see the spec's "Limits"): `MOST_DRAWN` 2,000 for shapes only, a new
    `MOST_PANEL` 1,500 for panel entries, `MOST_LETTERS` 20,000, `MOST_POINTS` 4,000 (series points, band triples and
    spark numbers), `MOST_IDS`
    200; `MOST_BUTTONS` 30 counted in row buttons only; `LONGEST_BUTTON` 40 for row, value and input buttons and
    choices;
  - `hello` gains `"leafpeek": leafpeek.__version__`;
  - a refused drawing sets the process's `refused` reason ("<title>'s drawing was refused: <place>: <what> (LeafPeek
    <version>)"), cleared when a drawing is accepted; the log line is written when a plugin goes from accepted (or
    started) to refused, replacing today's once-per-process `told`;
  - the plugin's `problem` in the view is its crash problem when there is one, otherwise `refused`; the `STEADY`
    clearing of a crash's problem does not clear `refused`;
  - `Plugin.input(id, text)` and `Plugin.page(id, offset)` send `input` and `page`, under `MOST_CLICKS` as `click`
    does.
- **Changes:** `leafpeek/host/host.py`: `Host.send` accepts `input` and `page` (spec, "Clicks, typed text and pages"),
  refuses a lone surrogate in the `id` of `click`, `input` and `page` and in `input`'s `text` (the same check as
  `_text`), and `_handle_messages` passes both to the plugin. `view()` gives each plugin's `problem` as above.
- **Changes:** `leafpeek/host/screen.py`: each plugin is read with `read`, not `Drawing.of`; `_panel` draws `row`
  parts as rows (pieces as `Part`s, no marks) and any other part as the "Needs a newer LeafPeek" line; outlines,
  labels and lines become `leafpeek.overlay` boxes, texts and lines, coloured with `leafpeek.look.tone()` (a free
  `colour` as given); the sort of panels with buttons first reads `pieces`.
- **Changes:** `leafpeek/host/web/panel.html` (rows from `pieces`, colour `var(--<tone>)` or the free colour, other
  parts the unknown line, a `<link rel="stylesheet" href="/look.css">`, and the `problem` line's colour from the shared
  look); `leafpeek/host/web_page.py` serves `/look.css` from `leafpeek/look/look.css`.
- **Changes:** `leafpeek/host/process.py` (the `G` message, lines 161-171): when the page handed out is `PANEL`, its
  `/look.css` link is replaced by a `<style>` holding `look.css`'s contents, since the program it goes to cannot fetch
  `/look.css`. A plugin's own page is handed out unchanged.
- **Creates:** `tests/ui_parts/valid.json`, `tests/ui_parts/refused.json` (each case with one marker string, and the
  number bounds and a lone surrogate among the cases), `tests/test_ui_parts_host.py` (both files; the marker absent
  from every error and `problem`; a refused plugin's `problem` naming the place and version, cleared by a good drawing;
  one log line per change to refused; the Kill Counter run unchanged by a host, criterion 4; `input` and `page` through
  `Host.send`, criterion 6; `/look.css` and no hex in `panel.html`, criterion 8).
- **Changes:** `tests/test_host_process.py`: the `G` answer for a plugin without its own page holds `look.css`'s text
  and no `/look.css` link (criterion 8).
- **Changes:** tests that build or read the old view form, each named:
  - `tests/test_host.py:34`, the `plugin` helper: builds the view entry from a plugin message through `Drawing.of`,
    so it holds `row` parts and new shapes; `buttons` at `tests/test_host.py:137` reads `pieces`;
  - `tests/test_host_settings.py:52` (`rows`) and `tests/test_development.py:1050` (`panel`): read `pieces`;
  - `tests/test_overlay.py:96-100`: the round trip through `Drawing.of(drawing.to_json())` becomes a check that a
    text with a backing converts to a `chip` label with both colours kept and `mark: "none"`, and that `read` gives
    what the overlay draws;
  - `tests/test_plugins.py:232`: the round trip becomes a check of the converted view (a `row` with `mono`, `mark:
    "none"` and tone `neutral` for `#ffe060`; a `label` for the text); the limit tests at lines 219-238 and the `row`
    helper at line 91 (reading `drawing.panel`) follow the new limits;
  - any other test the suite shows reading `colour` or `parts` from a view. Tests of what a plugin *sends* do not
    change.
- **Creates:** in `tests/test_host.py`, criterion 7's test view for today's overlay.
- **Done when:** spec criteria 1, 2, 4, 6, 7 and 8 pass, with the full suite.

## Step 4. A plugin with parts, end to end

- **Creates:** `tests/plugins/parts_example/` (a `plugin.yaml` and `main.py`): the Kill Counter written with parts, as
  `docs/plugins.md` will show it (a `stat`, a `row` with a toned button, a `notice`, an `outline`, and a small paged
  `table` of the last kills).
- **Changes:** `tests/test_ui_parts_host.py`: a host runs it; its view holds the parts `valid.json` predicts, and an
  `input`, a `page` and a click reach it.
- **Done when:** that test passes. This is the example the QA plan's third scenario uses.

## Step 5. Documentation Sync

- **`docs/plugins.md` [Public-Plugin-API]:** "Writing one": parts and tones, with the Kill Counter both ways (today's
  version kept as the "rows" way); a new "UI parts" section with the spec's tables (tones, marks, numbers, values,
  parts, paging, shapes), the limits table (with the measured figures), and "a letter is one Unicode code point, as
  Python's `len` counts; in JavaScript count `[...text].length`, not `.length`"; "In another language": the `draw`
  message's `panel` entries and shapes, `hello`'s `leafpeek`, the `input` and `page` messages from the host, and the
  host refusing a drawing it cannot check, with the reason in the plugin's problem line.
- **`docs/displays.md` [Public-Display-API]:** "The view and the messages": the view's `panel` is parts and its shapes
  are `outline`, `label` and `line`; the reading rules (ignore unknown keys, the unknown-part line, skip unknown
  shapes, numbers outside ±(2^53 − 1) missing); `input` and `page` in the table; a plugin's `problem` also holding a
  refused drawing's reason; `/look.css` on the local web page; `tests/ui_parts/display.json` and `formats.json` as the
  cases a display reader must pass.
- **`docs/design.md` [Design-Decision]:** 12.5, after "A plugin's panel is UI parts": the host converts old rows and
  shapes, is strict inside a drawing, shows a refusal's reason by position, and takes `input` and `page`; tables are
  paged by the plugin; the exact fields are in `docs/plugins.md`. 12.8: `Outline` and `Label` with tones beside `Box`
  and `Text`.
- **Parent's `spec/foundation.md` section 6:** the table's `chips` and `table` rows say a chip's or row's click sends its
  id and a paged table sends `page`; a line under it points to `docs/plugins.md` for the fields.
- **Release note [User-Visible]:** `docs/release-notes/upcoming/2026-12-15-ui-parts-and-tones-in-the-plugin-protocol-with-today-s-rows-and-shapes-still-drawn.md`:
  `## Changed` (panel and drawing colours follow LeafPeek's new colours; no yellow text; a plugin whose drawing is
  refused says why on the overlay and the web page); `## For plugin authors` (UI parts, tones, `Outline` and `Label`,
  typed text, paged tables, LeafPeek's version in `hello`; old rows and shapes still work; new parts show "Needs a
  newer LeafPeek", and toned rows show no marks, until the new overlay and web app draw them).
- **Taxonomy:** `tcw taxonomy add ui-part` ("A piece of a plugin's panel, sent as data: a row, pairs, a stat, a
  progress bar, a notice, a table, a section, a chart, chips or an input. The overlay and the web app draw it.") and
  `tcw taxonomy add tone` ("A meaning a plugin names instead of a colour, such as good, bad or remembered; LeafPeek
  gives it a colour and a mark from the shared look."), each relating to the other and to `look`.
- **Capabilities:** `apps/connect`, `apps/overlay`, `apps/displays` and `host/manage-apps`: their descriptions gain
  one sentence each, as the spec's "Capability changes" table says; statuses and gaps unchanged.
- **Not fired:** `README.md` (all three: no command, exported `leafpeek` name or player feature changes;
  `leafpeek.plugin` is the kit, not the package's exports), `examples/` and `examples/web_page.py` (it uses neither
  `panel` nor shapes; it still runs), `CONTRIBUTING.md`, `AGENTS.md`, `docs/recordings.md`, `docs/game-data.md`,
  `docs/items.md`, `docs/compatibility.md` (no system, picture source or limit on a system changes).
- **Done when:** `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass (criteria 10
  and 11).

## Verification

What the tests cannot check, for the owner's QA (the QA plan comment):

- That today's overlay and web page look as before apart from the colours, with the built-in plugins and the
  unchanged Kill Counter, on the real game.
- That `panel.html`'s colours come through in a browser (the tests read the file; no browser runs in them).
- That a refused drawing's reason is readable on the overlay's toolbar and the web page.
- That the web library's TypeScript reader passes `display.json` and `formats.json`: checked by the web item's part 1.

## Spec criteria covered

| Criterion | Step |
|---|---|
| 1 valid cases | 3 (kit side in 1) |
| 2 refused cases, refusal shown | 3 |
| 3 display reader | 2 |
| 4 Kill Counter unchanged | 3 |
| 5 kit names and checks, version | 1 |
| 6 `input` and `page` | 1 (kit), 3 (host) |
| 7 today's overlay | 3 |
| 8 `/look.css`, no hex in `panel.html`, the `G` message | 3 |
| 9 formats | 2 |
| 10 documents | 5 |
| 11 checks pass | every step; 5 |

## Coordination

- Done at this revision: comments on the web-app item and the Market Analyzer web item (tables paged by the plugin,
  replacing "pages of 50"), and on the plugin-architecture item's part C (a newer overlay with an older host).
- Tell the web item's part 1 (by a comment, at implement) that `tests/ui_parts/display.json`, `formats.json` and
  `docs/plugins.md` hold the contract its TypeScript reader must pass, and that letters are code points.
- Tell part 4 (by a comment, at implement) that the overlay's button windows must stay at 30 in all, pagers included,
  that `read` is the reader to draw from, and that it draws marks.

## Final check additions, 2026-12-15

These follow the spec's "Final check answers" and belong to the steps named.

- Step 1: the kit calls `_send_drawing()` after `input` and `page`, as after `click`. Rounding uses `Decimal(repr(x))` with
  `ROUND_HALF_UP`; add the fractional cases to `formats.json`. Reversed `clip` and `band` go in `refused.json` and
  `display.json`.
- Step 3: the measurement uses the worst case the spec names, measures the plugin's message and the view, and counts ids as
  letters. A message that is too long or not JSON sets the plugin's `problem`. Rewrite `tests/test_debugger.py:329-345` and
  `tests/test_host_process.py:72` and `:245` with the other readers.
