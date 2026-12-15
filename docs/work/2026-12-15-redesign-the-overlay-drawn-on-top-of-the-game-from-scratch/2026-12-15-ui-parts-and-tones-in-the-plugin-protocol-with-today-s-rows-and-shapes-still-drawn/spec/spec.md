# Spec: UI parts and tones in the plugin protocol

Part 3 of the overlay redesign. It fixes the one contract the plugin-architecture item (completed 2026-12-15) points
to: the **UI parts** a plugin sends for its panel, the **tones** it names instead of colours, and the new shapes
`Outline` and `Label`. The web app, the overlay and plugin authors in any language all build on this contract.

It does not draw the new parts. The new overlay (this item's part 4) and the web app (the web item's part 1) do. Here,
today's overlay and web page go on drawing today's rows and shapes, now in the shared look's tones.

## Capability changes

| Capability | Change |
|---|---|
| `apps/connect` (Write a plugin in any language) | changed: a plugin sends UI parts and tones, and receives what a player types in an `input` part |
| `apps/overlay` (Draw on top of the game) | changed: `Outline` and `Label` with tones; `Line` takes a tone; old `Box` and `Text` still drawn |
| `apps/displays` (Show plugins on my own display) | changed: the view carries UI parts and the new shapes; a display sends `input`; displays ignore what they do not know |
| Taxonomy | new `ui-part` (a piece of a plugin's panel, as data) and `tone` (a state's meaning, which LeafPeek turns into a colour and a mark) |

## Problem

1. **A panel is only rows of text and buttons.** The plugin message's `panel` holds rows of `text` and `button`
   pieces with one colour each (`leafpeek/plugin.py:95-99`, `leafpeek/host/plugins.py:147-164`). Figures, tables,
   charts and choices have no form, so the Market Analyzer brought its own HTML page
   (`leafpeek/plugins/market_analyzer/web/index.html`), which the owner has ruled out.
2. **Colours are free hex values.** Every row and shape names its own colour (`leafpeek/overlay.py:22-27`,
   `leafpeek/host/plugins.py:48`), so green means three things in three plugins (parent's problem 2).
3. **Displays read the view as strictly as the host reads plugins.** Today's overlay parses each plugin's part of the
   view with the host's own checker, `Drawing.of` (`leafpeek/host/screen.py:266`), which raises on any key or kind it
   does not know. An overlay older than its host would fail on a new key (plugin-architecture spec, problem 4).
4. **Nothing written down that the web library can follow.** The web library will be TypeScript, imported by the
   server's Next.js app. Without exact fields and shared examples, its reading of a part and the overlay's would drift.
5. **No way to send typed text.** `Host.send` takes `click`, `turn`, `text_size` and `setting` only
   (`leafpeek/host/host.py:206-219`), so a search box cannot reach a plugin except through a plugin's own page.

## Goals

1. A plugin describes its panel with the ten parts of the parent's `foundation.md` section 6, and its drawings on the
   game with `Outline`, `Label` and `Line`, naming tones, never colours (except for game colours on shapes).
2. The fields of every part, tone and shape are written down once (`docs/plugins.md`), and checked by shared example
   files that both the Python side and the web library test against.
3. The host checks everything a plugin sends and refuses a drawing it cannot check. Displays read leniently: unknown
   keys ignored, an unknown part drawn as one line, an unknown shape skipped.
4. Every plugin written for today's rows and shapes runs unchanged and is still drawn, its colours turned into tones
   where they match.
5. A display can send what a player typed into an `input` part, and a Python plugin receives it with one function.
6. The Market Analyzer's page can be written in these parts alone (checked below).

## Non-goals

- **Drawing the new parts**: the overlay's cards (part 4) and the web components (web item, part 1). Today's displays
  draw a new part as the "Needs a newer LeafPeek" line until then.
- **Moving the built-in plugins** to parts and tones (part 6) and the Market Analyzer's page (web item, part 2).
- **Removing plugin pages** (plugin-architecture item, part B).
- **Canvas features**: two corner radii, dashes, line widths and measured text (part 2). Until part 2, a dashed or
  2-pixel shape is drawn solid and 1 pixel wide.
- **The overlay connecting to a server** (plugin-architecture item, part C). Its refusal of `input` from an overlay's
  token is part C's.
- **New colours.** Tones' colours, marks and strengths are the shared look's (`leafpeek.look`); this item uses them.

## Design

### Where each step happens

```
plugin (any language)        host (strict)                         displays (lenient)
  kit: parts, shapes   ──►   Drawing.of: checks every field,  ──►   read(): unknown keys dropped,
  "draw" message             converts old rows and shapes,          unknown part → one line,
                             refuses the whole drawing if wrong     unknown shape → skipped
  ◄── click, input ───────   Host.send checks and forwards     ◄──  click / input
```

- The plugin message keeps `type: "draw"`, `shapes`, `panel` and `data`. `panel` may now hold UI parts (each with a
  `type`) beside old rows (no `type`). Protocol version stays 1.
- The **view** holds only the new forms: every `panel` entry is a part with a `type`, and every shape is an
  `outline`, `label` or `line`. So the web library and the new overlay learn one form only.

### Tones, strengths and marks

| Field | Values | Default | Rule |
|---|---|---|---|
| `tone` | `good`, `bad`, `warning`, `unknown`, `remembered`, `info`, `neutral` | `neutral` (a notice: `info`) | colours come from `leafpeek.look.tone()` |
| `strength` | 0 to 3 | 3 | only with `good` or `bad`; 0 is drawn neutral |
| `mark` | `auto`, `down` (▼), `up` (▲), `none` | `auto` | `auto` is the tone's own mark (✓ ✕ ! ?; none for `info`, `neutral`, `remembered`) |

- A display shows the mark wherever a tone colours something, so colour is never the only signal (web criterion 8).
- `down` and `up` are for prices against the usual one: ▼ with `good`, ▲ with `bad` (`foundation.md` section 3).
- `remembered` has no symbol: its mark is an age, which only the plugin knows, so the plugin writes it ("12 s ago").

### Values

A **value** is what a table cell, a pair's right side or a stat's figure holds. It is either a string (plain text)
or an object with:

| Field | What |
|---|---|
| `text` | text |
| `number`, `decimals` | a number shown with thousands separators and 0 to 3 decimals (default 0) |
| `price`, `approx` | mesos, at least 0: short form where space is tight (744K, 1.38M), exact on hover; `approx` puts `~` before it |
| `button` | `{"text", "id"}`: a button; a click sends `id` |
| `spark` | 2 to 200 numbers, evenly spaced: a sparkline; `text` with it is its description |
| `unit`, `note` | short text after the figure; a second line under it |
| `tone`, `strength`, `mark`, `chip` | the value's tone; `chip: true` draws it filled with the tone's colour |
| `hint` | text shown on hover (a price's default hint is its exact figure) |

At most one of `text`, `number`, `price` and `button`; at least one of them or `spark`. Displays sort and right-align
by `number` and `price`. The short form is fixed by shared cases (see "Shared examples"): three significant figures with
K, M or B, so 999,999 is 1.00M and 3,999,999 is 4.00M.

### The parts

Every part is a JSON object with `type`, and may carry `tone`.

| `type` | Fields (optional ones in brackets) |
|---|---|
| `row` | `pieces`: `{"text"}` or `{"button", "id"}`; [`mono`]: monospaced; [`colour`]: only on old rows the host converted |
| `pairs` | `pairs`: `{"label", "value"}` lines, values right-aligned |
| `stat` | `label`, `value` (its `unit` and `note` show under the figure) |
| `progress` | `label`, `fraction` (0 to 1, or `null` when not known), [`text`] |
| `notice` | `text` |
| `table` | `columns` (titles, at most 12); `rows`: `{"cells", [id], [detail], [tone]}`; [`sort`]: `{"column", "descending"}`; [`empty`]: text when there are no rows |
| `section` | `title`, `parts`, [`folded`] |
| `chart` | [`title`], [`kind`]: `price` or `number`, [`unit`], `series`, [`band`], [`references`], [`ranges`], [`range`], [`end`] |
| `chips` | `choices`: `{"id", "text", [count]}`; [`chosen`]: an id |
| `input` | `id`, `button` (its text), [`placeholder`], [`value`] |

- **Table rows.** `cells` has one value per column. A row with an `id` sends a click with it when clicked. A row's
  `detail` is parts shown under it when clicked, folded again on a second click (on the web; the overlay shows no
  details). The display keeps which rows are open, by `id` where there is one.
- **Chart.** `series`: `{"name", "points": [[time, value], …], [style]: "line" or "dots", [tone]}`. `band` (a shaded
  usual range): `{"name", "points": [[time, low, high], …]}`. `references` (horizontal lines): `{"name", "value",
  [tone]}`. `ranges` (time-range choices): `{"text", "seconds"}` (`null` seconds is "All"), `range` the one chosen first
  (default 0), counted back from `end` (default: the latest time in the chart). Times are seconds since 1970. Choosing a
  range is the display's own: nothing is sent.
- **Chips.** A click on a choice sends an ordinary `click` with its `id`.
- **Input.** Its button, or Enter, sends `{"type": "input", "plugin", "id", "text"}`. The overlay never draws an input,
  since that needs the keyboard (`foundation.md` section 7).
- **Nesting.** Parts hold parts only in a `section` and in a table row's `detail`, at most 3 levels deep.

### Shapes on the game

| Shape | Fields (defaults) |
|---|---|
| `outline` | `x`, `y`, `width`, `height`, [`tone`], [`thickness`]: 1 or 2 (1), [`colour`] |
| `label` | `x`, `y`, `text`, [`tone`], [`strength`], [`mark`], [`style`]: `plain` or `chip` (`plain`), [`size`] (12), [`anchor`]: `top-left`, `top-right`, `bottom-left` or `bottom-right` (`top-left`), [`colour`], [`background`] |
| `line` | `x1`, `y1`, `x2`, `y2`, [`tone`], [`thickness`], [`colour`] |

- Places and `size` are in pixels of the game's picture, as today, since the plugin places them against what it marks.
- `colour` (and a chip's `background`) is a free hex colour, for a colour the game itself uses. A shape names a tone
  or a colour, never both. `remembered` outlines and lines are drawn dashed (from part 2).
- A `plain` label is tone-coloured text on a Canopy backing; a `chip` is filled with the tone's colour (or
  `background`) with Canopy text (or `colour`).

### Old rows and shapes

The host converts them as the parent's "How plugins move" says, so the view never holds them:

| Plugin sent | View holds |
|---|---|
| a row without `type`: `parts`, `colour` | `{"type": "row", "pieces": …, "mono": true}` with the colour's tone, or the colour kept as `colour` |
| `box` | `outline`, thickness 1, the colour's tone or the colour |
| `text` without `background` | `label`, `plain`, the colour's tone or the colour; `right: true` is anchor `top-right` |
| `text` with `background` | `label`, `chip`, both colours kept as given |
| `line` with `colour` | `line` with the colour's tone or the colour |

**The colour map**, compared without regard to capitals: `#ff5050` bad; `#ffe060` (a row's default) and `#ffffff`
(a text's default) neutral; `#00ff00` (a box's and line's default), `#40ff80`, `#60d060` good; `#60c0ff` info; `#e080ff`
remembered; `#c0c0c0` unknown. Any other colour is kept. `#ffffff` is added to the parent's list because it is
LeafPeek's own default for text, as `#ffe060` is for rows.

### The host is strict

`Drawing.of` refuses the whole drawing (the plugin's last good one stays, and the core's log says once what is wrong,
never quoting the plugin's text, as now: `leafpeek/host/plugins.py:325-328`) when:

- a part's `type`, a shape's kind, a tone, mark, style or anchor is not one of those above;
- a key is not one of its part's or shape's fields (as today for shapes, `leafpeek/host/plugins.py:184-186`);
- `strength` is given with a tone other than `good` or `bad`, or a shape has both a tone and a colour, or a typed row
  has a `colour`;
- a value is of the wrong kind (`true` is not a number), a number is not finite, a price is negative, a cell count
  differs from the column count, or parts nest deeper than 3;
- the drawing is too large.

**Limits** (today's in brackets): 5,000 entries, counting shapes, parts, pieces, cells, pairs, choices, series and
references (2,000); 50,000 letters (20,000); 10,000 chart points; 200 things that can be clicked or typed in, each
with an id of at most 500 letters; at most 30 buttons in rows (as today, `MOST_BUTTONS`: each is a window on the
overlay); text 500 letters and button text 40 (as today). Raised because a web page shows more than the overlay; the
1 MB message limit (`LONGEST`) still bounds the work.

What the host ignores is unchanged: a message type it does not know (`leafpeek/host/plugins.py:321-324`). That is the
request's "a host ignores what it does not know"; inside a `draw` message it is strict, as the plugin-architecture item
decided.

### Displays are lenient

A Python reader for displays, `read(view_plugin)`, gives each part and shape with every field filled in:

- a key it does not know is dropped; a known optional field of the wrong kind takes its default;
- a part of an unknown `type`, or a known part missing a field it needs, becomes `{"type": "notice", "tone": "unknown",
  "text": "Needs a newer LeafPeek"}`;
- an unknown tone is `neutral`, an unknown mark `auto`, an out-of-range strength 3;
- a shape of an unknown kind, or missing a field it needs, is skipped;
- it never raises, whatever JSON it is given.

The web library writes the same reader in TypeScript and passes the same shared cases.

### Clicks and typed text

- **Clicks** stay `{"type": "click", "plugin", "id"}`, from a row's button, a value's button, a table row's `id` or a
  chip. The host does not check that the id is one the plugin shows, as today.
- **`input`** is new: `Host.send` accepts `{"type": "input", "plugin", "id", "text"}` for a known plugin, an `id` of
  at most 500 letters and a `text` of at most 200 letters, and refuses anything else with `ValueError`, as for other
  messages. The host passes `{"type": "input", "id", "text"}` to the plugin under the same limit as clicks
  (`MOST_CLICKS`). A plugin that does not know `input` ignores it, as every plugin must ignore unknown messages.

### The Python kit

`leafpeek.plugin` gains `Pairs`, `Stat`, `Progress`, `Notice`, `Table`, `TableRow`, `Cell`, `Section`, `Chart`,
`Series`, `Band`, `Reference`, `TimeRange`, `Chips`, `Choice`, `Input`, `Outline`, `Label` and `TONES`. A draw
function returns them mixed with rows and shapes, in panel order, as today.

- **Values in the kit**: a `str` is text and an `int` or `float` a number; `Cell(...)` gives the rest. (`Value` is
  already the name of a value read from the game, so the kit's is `Cell`.)
- **Actions**: `Button(text, action, id=None)` (the id defaults to the text, as today); `TableRow(..., id=, action=)`;
  `Chips(choices, chosen=, action=)`, called with the chosen id; `Input(id, button, action, placeholder=, value=)`,
  called with the text. Two things with one id raise `ValueError`, as two buttons with one text do today.
- **Rows**: `Row(*pieces, colour=…)` sends an old row, as today, so it is drawn monospaced and columns padded with
  spaces still line up. `Row(*pieces, tone=…, mono=False)` sends a `row` part. Giving both `colour` and `tone` is a
  `TypeError`.
- **Shapes**: `Box` and `Text` are unchanged. `Line` takes `tone=` and `thickness=`; `Line(x1, y1, x2, y2, colour)`
  still works.
- Every class checks its fields when made (an unknown tone is a `ValueError`), as shapes do today
  (`leafpeek/overlay.py:22-27`), so a mistake shows where it is made.

### Today's displays in the meantime

The view's form changes here, so today's displays change with it, only as far as drawing what they drew before:

- **The overlay** (`leafpeek/host/screen.py`) reads each plugin through `read`, no longer `Drawing.of`. It draws `row`
  parts as it draws rows today, and every other part as the "Needs a newer LeafPeek" line. Outlines, labels and lines
  are drawn as today's boxes, texts and lines, coloured from `leafpeek.look` (a chip with the tone's fill and Canopy
  text).
- **The web page's panel** (`leafpeek/host/web/panel.html`) draws `row` parts with tones as CSS variables from the
  shared look's `look.css`, which the local web server now serves at `/look.css`; any other part is the same line.

Visible result: rows and drawings keep their places; their colours become the shared look's (no more yellow text).

### Shared examples

Four JSON files in `tests/ui_parts/`, read by the Python tests here and by the web library's tests (web item, part 1):

- `valid.json`: plugin messages and the view the host makes of each, covering every part, field, shape and conversion;
- `refused.json`: plugin messages the host refuses, one per rule above;
- `display.json`: view entries and what a lenient reader gives, including unknown keys, types, tones and shapes;
- `formats.json`: numbers and prices with their short and exact text.

No JSON Schema: none of LeafPeek's dependencies reads one, and the example files are a contract both sides run.

### The Market Analyzer's page, in parts

Checked against today's page (`web/index.html`) and the approved mockup (web item's `spec/mockups/market.html`):

| On the page | As parts |
|---|---|
| Search box and button | `input` (`id` "search") |
| "Did you mean" buttons; "Nothing scanned is called …" | a `row` of buttons; a `notice` |
| Category chips with counts | `chips`, a click sending the category's id |
| Item list: name with "Equip · cape", 7-day line, usual price (`~` when few), change, listed, sold | `table`: text with `note`; `spark`; `price` with `approx`; text "↑ 4%" (neutral: change is not a deal); two `number`s |
| Choosing an item shows its detail | the row's `id`; the plugin sends a `section` for that item |
| Usual range, last sale, average of last 3, a clean one | `stat` parts, or `pairs` |
| History chart: median line, usual range shaded, listings below and above the range, sales, the usual price as a line, Week / 3 days / 24 h | `chart`: three `dots` series (`good`, `bad`, `neutral`) and a `line` series; `band`; `references`; `ranges` |
| Listings: seller and age, "your shop", price, "▼ −29%" deal chip by strength, where | `table`: text with `note`; text with `info` tone; `price`; text with `chip`, `good` 1 to 3, `mark` `down`; text |
| Newest listings | a second `table` |
| "Last shop scanned 53 s ago" | a `notice` with `info`, or a `row` |

Each needs nothing beyond this spec. The search's results are sent only after an `input`, as the web item's part 2
says, so the drawing stays small.

## Decisions

1. **The host converts old rows and shapes; the view holds only the new forms.** Then the web library and the new
   overlay each know one form, and old rows can be dropped at the 1.0 freeze by changing the host alone.
2. **The host stays strict inside a drawing; displays are lenient.** As the plugin-architecture item decided: the host
   is the newest side, and a refused drawing tells the author at once. This replaces the parent plan's "an unknown
   type is dropped with one log line": it is refused with one log line, never a crash.
3. **No defaults filled in by the host.** It passes what was given, after checking; displays apply the defaults. A
   filled-in view would be several times larger for tables, and lenient displays need the defaults anyway.
4. **Values are shared by cells, pairs and stats**, so prices, chips and tones work the same everywhere.
5. **Formatting is the display's** (short prices, separators, local time), from `number` and `price`, so the web can
   show the exact figure on hover and sort by it. The shared `formats.json` keeps Python and TypeScript the same.
6. **Old colours keep their look on white backings.** A `text` with a `background` keeps both colours: a tone's colour
   on white could be unreadable (Pollen on white).
7. **`Row(colour=…)` still sends an old row**, so every Python plugin's padded columns stay monospaced; a `tone`
   asks for a part drawn in the interface font.
8. **Chart ranges are chosen in the display**, with no message: the points are already there, as on today's page.
9. **New parts show "Needs a newer LeafPeek" on today's displays** until parts 4 and the web app draw them: no drawing
   code is written twice, and that line is already the contract's rule for a part a display does not know.
10. **Shared example files, not a JSON Schema**: no new dependency, and both sides run the same cases.

## Acceptance criteria

1. Every case in `tests/ui_parts/valid.json` passes: the Python kit, where it can make the message, makes exactly the
   message given, and `Drawing.of(message).to_json()` gives exactly the view given. Every part type, shape, tone,
   mark, value field and conversion row above appears in at least one case.
2. Every case in `refused.json` raises `Wrong`, its text quoting none of the case's strings; a plugin sending one keeps
   its last good drawing, and the core's log has one line for it.
3. `read` gives exactly the expected output for every case in `display.json`, and raises nothing for any of 1,000
   random JSON values (nested lists, objects, numbers, strings, `null`), generated with a fixed seed.
4. The Kill Counter from today's `docs/plugins.md`, unchanged, run by a host: its view has `row` parts with `mono:
   true` and tone `neutral`; a row sent with `#ff5050` has tone `bad`; one sent with `#123456` keeps `colour:
   "#123456"`; its box is an `outline`; clicking Reset still clears its count (parent's criterion 8).
5. Every Python name in the request is importable from `leafpeek.plugin`; making one with an unknown tone, a strength
   on `warning`, or two things with one id raises `ValueError`; `Row("a", colour="#ff5050", tone="bad")` raises
   `TypeError`.
6. `Host.send({"type": "input", "plugin": "p", "id": "search", "text": "Opal"})` reaches plugin `p` as `{"type":
   "input", "id": "search", "text": "Opal"}`, and the kit calls that input's action with `"Opal"`. An unknown plugin, a
   non-text `id` or `text`, or a text of 201 letters raises `ValueError`.
7. Today's overlay, given a test view holding an old row, a `stat` part, an unknown part type, an unknown key in a row
   and an unknown shape kind: draws the row as today, two "Needs a newer LeafPeek" lines, and no shape for the unknown
   kind, without error. A `bad` row is drawn in `leafpeek.look`'s bad colour.
8. The local web server serves `/look.css`, equal to `leafpeek/look/look.css`; `panel.html` holds no `#` followed by
   six hex digits.
9. `formats.json`'s cases pass with the Python formatter.
10. `docs/plugins.md` lists every part, value field, tone and shape above, and shows the Kill Counter both ways;
    `docs/displays.md` describes the view's parts, the reading rules and `input`; the parent's `foundation.md` section 6
    points to `docs/plugins.md` for the fields.
11. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.

## Risks

- **Two readers, Python and TypeScript.** They can drift. The shared example files are the guard; a field added
  without a case in them is a review finding.
- **A plugin newer than its host is refused whole.** A plugin using a part that a later LeafPeek adds draws nothing on
  an older one, with a log line. Accepted (the plugin-architecture item's choice); the log says which part.
- **Between this item and part 4**, a plugin author who adopts parts sees "Needs a newer LeafPeek" on the overlay.
  The release note says so; the orchestrator should not cut a version between this item and part 4.
- **Larger drawings.** Charts and tables raise what a drawing may hold. A drawing is sent several times a second, and
  the view is read every 200 ms by the web page. The 1 MB message limit bounds it; plugins should send large parts
  only on request (as the Market Analyzer's search does).
- **The overlay's buttons.** Values, table rows and chips add things to click. The 30-button limit covers rows only;
  part 4 must keep the overlay's button windows to 30 in all (it shows 8 table rows and no details).
- **The shared look must be merged first**: tones' colours come from `leafpeek.look`. This item is blocked by it.

## Questions for the owner

None. Every open question above was decided with its reason.
