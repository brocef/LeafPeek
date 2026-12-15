# Plan: UI parts and tones in the plugin protocol

Spec: `../spec/spec.md`. Five steps; `.venv/bin/pytest` passes after each. Blocked by the shared look (its
`leafpeek.look` gives the tones' colours and `look.css`); start once that item is merged into `main`.

The view's form changes in step 3 only, together with every display that reads it, so no step leaves a display
reading a form it does not know.

## Step 1. The kit's parts and tones

- **Creates:** `leafpeek/ui_parts.py`: `TONES`, `MARKS`, the value class `Cell`, the parts (`Pairs`, `Stat`,
  `Progress`, `Notice`, `Table`, `TableRow`, `Section`, `Chart`, `Series`, `Band`, `Reference`, `TimeRange`, `Chips`,
  `Choice`, `Input`), the shapes `Outline` and `Label`, and a kit `Line` with `tone` and `thickness` (same positional
  fields as `leafpeek.overlay.Line`; with neither tone nor colour it sends `#00ff00`, as today). Each is a frozen
  dataclass that checks its fields when made and has `message()`, its JSON as the spec's tables give it, leaving out
  fields at their defaults.
- **Changes:** `leafpeek/plugin.py`:
  - exports the new names; `Line` becomes the kit's `Line`;
  - `Button` gains `id=None` (the text when not given);
  - `Row` gains `tone=None` and `mono=False`; with neither `tone` nor `mono` it sends today's untyped row; `colour`
    and `tone` together raise `TypeError`;
  - `Plugin.drawing()` sends parts in `panel` and the new shapes in `shapes` (adding `outline` and `label` to
    `SHAPES`), and collects every id (buttons, table rows, chips, inputs) into its actions, raising `ValueError` on a
    repeated one;
  - `Plugin.receive` handles `input`: the action of the input with that id, called with the text; an unknown id is
    ignored.
- **Creates:** `tests/test_ui_parts_kit.py`: each class's message; field checks (unknown tone, strength on
  `warning`, `bool` as a number, tone with colour); repeated ids; `Row` both ways; `input` reaching its action; a
  click on a chip and a table row reaching theirs.
- **Done when:** spec criterion 5 holds and the full suite passes (the host does not yet accept the new forms; no
  plugin in the repository sends them).

## Step 2. The display reader and formats

- **Creates:** `leafpeek/host/ui_parts.py` with `read(plugin_view) -> dict` (the spec's "Displays are lenient": every
  field filled in, the unknown-part line, unknown shapes skipped, never raising), `short_price`, `exact_price` and
  `number_text`.
- **Creates:** `tests/ui_parts/display.json` and `tests/ui_parts/formats.json` (cases as the spec's "Shared examples"
  says), and `tests/test_ui_parts_display.py`, which runs both files and the 1,000 random JSON values with a fixed
  seed.
- **Done when:** spec criteria 3 and 9 pass. Nothing uses `read` yet.

## Step 3. The host checks and converts; today's displays follow

This is the riskiest step: the view's form changes. Its tests are written first, from steps 1 and 2.

- **Changes:** `leafpeek/host/ui_parts.py` gains `check_panel`, `check_shape` and the colour map, raising `Wrong`
  (moved to this module and imported back into `leafpeek/host/plugins.py`, so its name stays importable there).
- **Changes:** `leafpeek/host/plugins.py`:
  - `Drawing` keeps `shapes` and `panel` as checked JSON (tuples of dicts), converted from old forms;
    `Drawing.to_json()` returns them as they are;
  - the limits become the spec's (`MOST_DRAWN` 5,000, `MOST_LETTERS` 50,000, `MOST_POINTS` 10,000, `MOST_IDS` 200;
    `MOST_BUTTONS` 30 counted in rows only);
  - `Plugin.input(id, text)` sends `input`, under `MOST_CLICKS` as `click` does.
- **Changes:** `leafpeek/host/host.py`: `Host.send` accepts `input` (spec, "Clicks and typed text") and
  `_handle_messages` passes it to the plugin.
- **Changes:** `leafpeek/host/screen.py`: each plugin is read with `read`, not `Drawing.of`; `_panel` draws `row`
  parts as rows (pieces as `Part`s) and any other part as the "Needs a newer LeafPeek" line; outlines, labels and lines
  become `leafpeek.overlay` boxes, texts and lines, coloured with `leafpeek.look.tone()` (a free `colour` as given); the
  sort of panels with buttons first reads `pieces`.
- **Changes:** `leafpeek/host/web/panel.html` (rows from `pieces`, colour `var(--<tone>)` or the free colour, other
  parts the unknown line, a `<link>` to `/look.css`); `leafpeek/host/web_page.py` serves `/look.css` from
  `leafpeek/look/look.css`.
- **Creates:** `tests/ui_parts/valid.json`, `tests/ui_parts/refused.json`, `tests/test_ui_parts_host.py` (both files;
  the Kill Counter run unchanged by a host, criterion 4; `input` through `Host.send`, criterion 6; `/look.css` and no
  hex in `panel.html`, criterion 8).
- **Changes:** tests that read the old view form: `tests/test_plugins.py` (the `panel` helper at line 92, the limit
  tests at lines 219-238), `tests/test_host.py` (`row["parts"]` at line 138), and any other test the suite shows
  reading `colour` or `parts` from a view. Tests of what a plugin *sends* do not change.
- **Creates:** in `tests/test_host.py`, criterion 7's test view for today's overlay.
- **Done when:** spec criteria 1, 2, 4, 6, 7 and 8 pass, with the full suite.

## Step 4. A plugin with parts, end to end

- **Creates:** `tests/plugins/parts_example/` (a `plugin.yaml` and `main.py`): the Kill Counter written with parts, as
  `docs/plugins.md` will show it (a `stat`, a `row` with a toned button, a `notice`, an `outline`).
- **Changes:** `tests/test_ui_parts_host.py`: a host runs it; its view holds the parts `valid.json` predicts, and an
  `input` and a click reach it.
- **Done when:** that test passes. This is the example the QA plan's third scenario uses.

## Step 5. Documentation Sync

- **`docs/plugins.md` [Public-Plugin-API]:** "Writing one": parts and tones, with the Kill Counter both ways (today's
  version kept as the "rows" way); a new "UI parts" section with the spec's tables (tones, values, parts, shapes) and
  limits; "In another language": the `draw` message's `panel` entries and shapes, the `input` message from the host,
  and the host refusing a drawing it cannot check.
- **`docs/displays.md` [Public-Display-API]:** "The view and the messages": the view's `panel` is parts and its shapes
  are `outline`, `label` and `line`; the reading rules (ignore unknown keys, the unknown-part line, skip unknown shapes);
  the `input` message in the table; `/look.css` on the local web page.
- **`docs/design.md` [Design-Decision]:** 12.5, after "A plugin's panel is UI parts": the host converts old rows and
  shapes, is strict inside a drawing, and takes `input`; the exact fields are in `docs/plugins.md`. 12.8: `Outline` and
  `Label` with tones beside `Box` and `Text`.
- **Parent's `spec/foundation.md` section 6:** the table's `chips` and `table` rows say a chip's or row's click sends its
  id; a line under it points to `docs/plugins.md` for the fields.
- **Release note [User-Visible]:** `docs/release-notes/upcoming/2026-12-15-ui-parts-and-tones-in-the-plugin-protocol-with-today-s-rows-and-shapes-still-drawn.md`:
  `## Changed` (panel and drawing colours follow LeafPeek's new colours; no yellow text); `## For plugin authors` (UI
  parts, tones, `Outline` and `Label`, typed text; old rows and shapes still work; new parts show "Needs a newer
  LeafPeek" until the new overlay and web app draw them).
- **Taxonomy:** `tcw taxonomy add ui-part` ("A piece of a plugin's panel, sent as data: a row, pairs, a stat, a
  progress bar, a notice, a table, a section, a chart, chips or an input. The overlay and the web app draw it.") and
  `tcw taxonomy add tone` ("A meaning a plugin names instead of a colour, such as good, bad or remembered; LeafPeek
  gives it a colour and a mark from the shared look."), each relating to the other and to `look`.
- **Capabilities:** `apps/connect`, `apps/overlay` and `apps/displays`: their descriptions gain one sentence each, as
  the spec's "Capability changes" table says; statuses and gaps unchanged.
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
- That the web library's TypeScript reader passes the same shared files: checked by the web item's part 1, which reads
  `tests/ui_parts/`.

## Spec criteria covered

| Criterion | Step |
|---|---|
| 1 valid cases | 3 (kit side in 1) |
| 2 refused cases | 3 |
| 3 display reader | 2 |
| 4 Kill Counter unchanged | 3 |
| 5 kit names and checks | 1 |
| 6 `input` | 1 (kit), 3 (host) |
| 7 today's overlay | 3 |
| 8 `/look.css`, no hex in `panel.html` | 3 |
| 9 formats | 2 |
| 10 documents | 5 |
| 11 checks pass | every step; 5 |

## Coordination

- Tell the web item's part 1 (by a comment, at implement) that `tests/ui_parts/` and `docs/plugins.md` hold the
  contract its TypeScript reader must pass.
- Tell part 4 (by a comment, at implement) that the overlay's button windows must stay at 30 in all, and that `read` is the
  reader to draw from.
