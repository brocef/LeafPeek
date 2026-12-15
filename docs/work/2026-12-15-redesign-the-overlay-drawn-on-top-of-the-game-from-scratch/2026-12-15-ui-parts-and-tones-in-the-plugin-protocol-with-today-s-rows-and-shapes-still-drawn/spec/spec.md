# Spec: UI parts and tones in the plugin protocol

Part 3 of the overlay redesign. It fixes the one contract the plugin-architecture item (completed 2026-12-15) points
to: the **UI parts** a plugin sends for its panel, the **tones** it names instead of colours, and the new shapes
`Outline` and `Label`. The web app, the overlay and plugin authors in any language all build on this contract.

It does not draw the new parts. The new overlay (this item's part 4) and the web app (the web item's part 1) do. Here,
today's overlay and web page go on drawing today's rows and shapes, now in the shared look's tones.

Revised after the first review round (NOT DONE); "Review round answers" at the end says where each finding went.

## Capability changes

| Capability | Change |
|---|---|
| `apps/connect` (Write a plugin in any language) | changed: a plugin sends UI parts and tones, receives what a player types in an `input` part and which page of a table they asked for, learns LeafPeek's version in `hello`, and sees why a drawing was refused |
| `apps/overlay` (Draw on top of the game) | changed: `Outline` and `Label` with tones; `Line` takes a tone; old `Box` and `Text` still drawn |
| `apps/displays` (Show plugins on my own display) | changed: the view carries UI parts and the new shapes; a display sends `input` and `page`; displays ignore what they do not know |
| `host/manage-apps` (Install and run plugins while LeafPeek runs) | changed: a plugin whose drawing is refused shows why in its problem line, where a crash shows today |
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
6. **A refused drawing is seen only in the core's log.** Today the host logs once per plugin process and nothing
   reaches the view (`leafpeek/host/plugins.py:325-328`), so a plugin author must know to look there.

## Goals

1. A plugin describes its panel with the ten parts of the parent's `foundation.md` section 6, and its drawings on the
   game with `Outline`, `Label` and `Line`, naming tones, never colours (except for game colours on shapes).
2. The fields of every part, tone and shape are written down once (`docs/plugins.md`), and checked by shared example
   files that the Python side and the web library test against.
3. The host checks everything a plugin sends and refuses a drawing it cannot check, saying why in the view. Displays
   read leniently: unknown keys ignored, an unknown part drawn as one line, an unknown shape skipped.
4. Every plugin written for today's rows and shapes runs unchanged and is still drawn, looking the same apart from
   colour.
5. A display can send what a player typed into an `input` part, and which page of a table they want; a Python plugin
   receives each with one function.
6. The Market Analyzer's page can be written in these parts alone (checked below).

## Non-goals

- **Drawing the new parts**: the overlay's cards (part 4) and the web components (web item, part 1). Today's displays
  draw a new part as the "Needs a newer LeafPeek" line until then.
- **Moving the built-in plugins** to parts and tones (part 6) and the Market Analyzer's page (web item, part 2).
- **Removing plugin pages** (plugin-architecture item, part B).
- **Canvas features**: two corner radii, dashes, line widths and measured text (part 2). Until part 2, a dashed or
  2-pixel shape is drawn solid and 1 pixel wide.
- **The overlay connecting to a server** (plugin-architecture item, part C). Its refusal of `input` and `page` from an
  overlay's token is part C's.
- **New colours.** Tones' colours, marks and strengths are the shared look's (`leafpeek.look`); this item uses them.
- **Sorting a paged table by another column.** A display does not re-sort a paged table (see "The parts").

## Design

### Where each step happens

```
plugin (any language)        host (strict)                         displays (lenient)
  kit: parts, shapes   ──►   Drawing.of: checks every field,  ──►   read(): unknown keys dropped,
  "draw" message             converts old rows and shapes,          unknown part → one line,
                             refuses the whole drawing if wrong,    unknown shape → skipped
                             and says why in the view's `problem`
  ◄── click, input, page ─   Host.send checks and forwards     ◄──  click / input / page
```

- The plugin message keeps `type: "draw"`, `shapes`, `panel` and `data`. `panel` may now hold UI parts (each with a
  `type`) beside old rows (no `type`). Protocol version stays 1.
- The **view** holds only the new forms: every `panel` entry is a part with a `type`, and every shape is an
  `outline`, `label` or `line`. So the web library and the new overlay learn one form only.
- The `hello` message to a plugin gains `leafpeek`, LeafPeek's version (`leafpeek.__version__`), so a plugin can tell
  whether its host knows a part before sending it. The Python kit keeps it as `Plugin.leafpeek_version` (`None` from an
  older host).

### Tones, strengths and marks

| Field | Values | Default | Rule |
|---|---|---|---|
| `tone` | `good`, `bad`, `warning`, `unknown`, `remembered`, `info`, `neutral` | `neutral` (a notice: `info`) | colours come from `leafpeek.look.tone()` |
| `strength` | 0 to 3 | 3 | only with `good` or `bad`; 0 is drawn neutral |
| `mark` | `auto`, `down` (▼), `up` (▲), `none` | `auto` | `auto` is the tone's own mark (✓ ✕ ! ?; none for `info`, `neutral`, `remembered`) |

- `mark` is a field of every value, `row`, chart `series` and `label`: everything a tone colours that has text or
  points. A new display (part 4, the web app) shows the mark wherever a tone colours something, so colour is never
  the only signal (web criterion 8).
- `outline` and `line` have no mark: they are drawn around or along something in the game's picture, where a symbol
  has no place. A plugin that needs a signal beyond colour there puts a `label` beside it. `remembered` outlines and
  lines are also drawn dashed (from part 2).
- `down` and `up` are for prices against the usual one: ▼ with `good`, ▲ with `bad` (`foundation.md` section 3).
- `remembered` has no symbol: its signal is an age, which a `time` value with the `age` form shows (see "Values").
- **Today's displays draw no marks.** Until part 4 and the web app, today's overlay and `panel.html` draw a row or
  label in its tone's colour and nothing more, as they draw colours today. Converted old rows and labels carry
  `mark: "none"`, so when the new displays arrive they too show old plugins without marks, exactly as before.

### Numbers

Every number anywhere in a panel part (values, sparks, chart points and times, fractions, counts, offsets, totals,
column numbers) must be finite and between −9,007,199,254,740,991 and 9,007,199,254,740,991 (±(2^53 − 1)), the
largest whole numbers that JavaScript and Python's floats hold exactly. Fields with a narrower range (`strength`,
`decimals`, `fraction`) keep it. `true` and `false` are never numbers. The host refuses a drawing with a number outside
the range; the lenient reader treats such a number as missing and never raises, even for a whole number too large for
a float (`10**400` in Python's JSON).

Shapes keep today's rule instead: their positions and sizes are at most `FARTHEST` (20,000) pixels from 0. `FARTHEST`
applies to shape numbers only, never to a part's.

### Values

A **value** is what a table cell, a pair's right side or a stat's figure holds. It is either a string (plain text)
or an object with:

| Field | What |
|---|---|
| `text` | text |
| `number`, `decimals` | a number shown with thousands separators and 0 to 3 decimals (default 0) |
| `price`, `approx` | mesos, at least 0: short form where space is tight (744K, 1.38M), exact on hover; `approx` puts `~` before it |
| `price_range` | `[low, high]` mesos, 0 ≤ low ≤ high: "744K – 1.38M" in the short form, exact on hover; `approx` applies |
| `time`, `time_form` | a moment as UTC seconds since 1970; `time_form` `clock` (default: date and time in the player's time zone) or `age` ("53 s ago", kept current by the display); hover shows the other form |
| `button` | `{"text", "id"}`: a button; a click sends `id` |
| `spark` | 2 to 200 numbers, evenly spaced: a sparkline; `text` with it is its description |
| `unit`, `note` | short text after the figure; a second line under it |
| `tone`, `strength`, `mark`, `chip` | the value's tone; `chip: true` draws it filled with the tone's colour |
| `hint` | text shown on hover (a price's default hint is its exact figure) |

At most one of `text`, `number`, `price`, `price_range`, `time` and `button`; at least one of them or `spark`. Displays
sort and right-align by `number`, `price` (a range by its low end) and `time`; text sorts after them.

**Formats** are fixed by `formats.json` (see "Shared examples"), in English (United States) style: `,` between
thousands and `.` before decimals. The short price form has three significant figures with K, M or B. Rounding is half
away from zero, worked on the exact decimal figure rather than on a binary float, so Python's `round` (which rounds
halves to even) and JavaScript's `toFixed` cannot be used as they are. A price with a fraction is first rounded to
whole mesos. Cases: 999,499 is 999K; 999,500 is 1.00M; 999,999 is 1.00M; 1,225,000 is 1.23M; 1,235,000 is 1.24M;
3,999,999 is 4.00M. An age is whole seconds under a minute ("53 s ago"), then minutes, hours and days, each rounded
down. A clock in `formats.json` is given with its time zone (UTC in the cases), so the cases do not depend on the
computer's.

### The parts

Every part is a JSON object with `type`, and may carry `tone`.

| `type` | Fields (optional ones in brackets) |
|---|---|
| `row` | `pieces`: `{"text"}` or `{"button", "id"}`; [`mono`]: monospaced; [`mark`]; [`colour`]: only on old rows the host converted |
| `pairs` | `pairs`: `{"label", "value"}` lines, values right-aligned |
| `stat` | `label`, `value` (its `unit` and `note` show under the figure) |
| `progress` | `label`, `fraction` (0 to 1, or `null` when not known), [`text`] |
| `notice` | `text` |
| `table` | [`title`]; `columns` (titles, at most 12); `rows`: `{"cells", [id], [detail], [tone]}`; [`sort`]: `{"column", "descending"}`; [`empty`]: text when there are no rows; [`id`, `total`, `offset`]: paging |
| `section` | `title`, `parts`, [`folded`] |
| `chart` | [`title`], [`kind`]: `price` or `number`, [`unit`], `series`, [`band`], [`references`], [`ranges`], [`range`], [`end`], [`empty`], [`clip`] |
| `chips` | `choices`: `{"id", "text", [count]}`; [`chosen`]: an id |
| `input` | `id`, `button` (its text), [`placeholder`], [`value`] |

- **Table rows.** `cells` has one value per column. A row with an `id` sends a click with it when clicked. A row's
  `detail` is parts shown under it when clicked, folded again on a second click (on the web; the overlay shows no
  details). The display keeps which rows are open, by `id` where there is one.
- **Table titles.** `title` is shown above the table. A table may also sit in a `section`, which the web draws as a
  card with the section's title; `title` is for a table that needs a heading of its own without a card.
- **Paged tables.** The plugin pages a table; the view holds only the page shown, so it stays small. A paged table has
  an `id`, `total` (rows in all, at least the rows sent) and `offset` (where the page starts, 0 or more, with
  `offset` plus the rows sent at most `total`). A display shows a pager ("51–100 of 1,240", earlier, later), and asking
  for another page sends `{"type": "page", "plugin", "id", "offset"}` with the wanted offset; the plugin answers with
  a new drawing. A display does not re-sort a paged table, since it holds only part of it: the plugin sends it sorted
  and `sort` marks the column. An unpaged table is sorted by the display, as before. How many rows a page holds is the
  plugin's choice (the web item's "pages of 50" becomes the Market Analyzer's choice of 50).
- **Chart.** `series`: `{"name", "points": [[time, value], …], [style]: "line" or "dots", [tone], [mark]}`; the
  series' mark shows in the legend and, for `dots`, as each dot's shape, so series differ by more than colour. `band`
  (a shaded usual range): `{"name", "points": [[time, low, high], …]}`. `references` (horizontal lines): `{"name",
  "value", [tone]}`. `ranges` (time-range choices): `{"text", "seconds"}` (`null` seconds is "All"), `range` the one
  chosen first (default 0), counted back from `end` (default: the latest time in the chart). Times are UTC seconds
  since 1970. Choosing a range is the display's own: nothing is sent.
- **Chart, empty and outliers.** `empty` is the text shown when the chosen range holds no points (the display's
  default: "Nothing in this range"). `clip`: `{[low], [high]}` limits the value axis; a point outside it is drawn on
  the edge with ▲ or ▼, and hover shows its true value. So one mistyped listing at a hundred times the price does not
  flatten every other point; the plugin knows the usual range and sets `clip` from it.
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
  or a colour, never both.
- A `plain` label is tone-coloured text on a Canopy backing; a `chip` is filled with the tone's colour (or
  `background`) with Canopy text (or `colour`).

### Old rows and shapes

The host converts them as the parent's "How plugins move" says, so the view never holds them:

| Plugin sent | View holds |
|---|---|
| a row without `type`: `parts`, `colour` | `{"type": "row", "pieces": …, "mono": true, "mark": "none"}` with the colour's tone, or the colour kept as `colour` |
| `box` | `outline`, thickness 1, the colour's tone or the colour |
| `text` without `background` | `label`, `plain`, `mark: "none"`, the colour's tone or the colour; `right: true` is anchor `top-right` |
| `text` with `background` | `label`, `chip`, `mark: "none"`, both colours kept as given |
| `line` with `colour` | `line` with the colour's tone or the colour |

Every converted row and label carries `mark: "none"`, whether its colour became a tone or was kept, so an old drawing
gains no symbol on any display: it looks the same apart from colour.

**The colour map**, compared without regard to capitals: `#ff5050` bad; `#ffe060` (a row's default) and `#ffffff`
(a text's default) neutral; `#00ff00` (a box's and line's default), `#40ff80`, `#60d060` good; `#60c0ff` info; `#e080ff`
remembered; `#c0c0c0` unknown. Any other colour is kept. `#ffffff` is added to the parent's list because it is
LeafPeek's own default for text, as `#ffe060` is for rows.

### The host is strict

`Drawing.of` refuses the whole drawing (the plugin's last good one stays) when:

- a part's `type`, a shape's kind, a tone, mark, style, anchor or time form is not one of those above;
- a key is not one of its part's or shape's fields (as today for shapes, `leafpeek/host/plugins.py:184-186`);
- `strength` is given with a tone other than `good` or `bad`, or a shape has both a tone and a colour, or a typed row
  has a `colour`;
- a value is of the wrong kind (`true` is not a number), a number is outside "Numbers" above, a price is negative, a
  price range's low end is above its high end, a cell count differs from the column count, a paged table's `total`,
  `offset` and `id` are not all there or do not fit its rows, or parts nest deeper than 3;
- a text has half a letter in it (a lone UTF-16 surrogate, which `_text` already refuses,
  `leafpeek/host/plugins.py:191-200`);
- the drawing is beyond a limit below.

**Refusals are shown.** The host puts the reason in that plugin's `problem` in the view, which today's overlay shows in
its toolbar (`leafpeek/host/screen.py:269`) and `panel.html` above the panel, for any plugin. The reason names the
place by position and LeafPeek's own field names, never by the plugin's text or an unknown key it sent, since that
may be text read from the game: for example "Kill Counter's drawing was refused: panel 2, table, row 14, cell 3: a
price below 0 (LeafPeek 0.2.0)". The version tells an author whose plugin is newer than the host why. The reason stays
until a drawing is accepted; a crash's problem, when there is one, is shown instead. The core's log gets one line,
with the same reason, each time a plugin goes from an accepted drawing (or its start) to a refused one, so a plugin
that keeps sending the same mistake does not fill it.

**Limits** (today's in brackets):

| Limit | Value | What counts |
|---|---|---|
| shapes | 2,000 (2,000, `MOST_DRAWN`) | shapes only |
| panel entries | 1,500 (rows and pieces within 2,000, shared with shapes) | parts at every depth, pieces, table rows, cells, pairs, choices, series, bands, references and ranges; not old rows (changed after review, implement round 2) |
| shapes and old rows | 2,000 together (the same) | shapes, and the pieces of old rows (an old row with no pieces counts as one), so every old drawing today's limits take is still taken (goal 4) |
| chart points | 4,000 (none) | each series point, each band triple and each spark number: all are points drawn, at about the same cost |
| letters | 20,000 (20,000) | every text in the drawing, shapes and panel together |
| ids | 200, each at most 500 letters (none) | everything that can be clicked, typed in or paged: row buttons, value buttons, table rows with an `id`, choices, inputs and paged tables |
| buttons in rows | 30 (30, `MOST_BUTTONS`) | button pieces of `row` parts only: each is a window on today's overlay |
| one text | 500 letters (500) | every text but those below |
| button text | 40 letters (40) | the text of a row's button, a value's `button`, an `input`'s `button` and a choice: each drawn as a button |

The new limits are set from a measurement made first in implement (plan step 3): a drawing at every limit at once,
its view's size and the time to check it. If the view at the limits is more than the 1 MB message limit (`LONGEST`)
or checking it takes more than 50 ms, the limits are lowered before they are fixed, and the spec and
`docs/plugins.md` say the measured figures.

**Measured at implement** (Apple M5 Max; the worst case of the final check answers). The limits first proposed here
(5,000 panel entries, 10,000 points, 50,000 letters) gave a message of 2,046,770 bytes and a view of 2,046,840, checked
in about 30 ms: over 1 MB, so they were lowered to those in the table, which give a message of 992,282 bytes and a view
of 992,352, checked in about 16 ms. Today's old forms at these limits give a view of 734,123 bytes, checked in 9.5 ms.
The figures are in this item's comment of 2026-12-15T20:34Z.

A **letter** is one Unicode code point, as Python's `len` counts. JavaScript's `.length` counts UTF-16 units, so the
web library counts code points (`[...text].length`); `docs/plugins.md` says so.

What the host ignores is unchanged: a message type it does not know (`leafpeek/host/plugins.py:321-324`). That is the
request's "a host ignores what it does not know"; inside a `draw` message it is strict, as the plugin-architecture item
decided.

### Displays are lenient

A Python reader for displays, `read(view_plugin)`, gives each part and shape with every field filled in:

- a key it does not know is dropped; a known optional field of the wrong kind, or a number outside "Numbers", takes
  its default;
- a part of an unknown `type`, or a known part missing a field it needs (or holding one it cannot read), becomes
  `{"type": "notice", "tone": "unknown", "text": "Needs a newer LeafPeek"}`;
- a value it cannot read becomes empty text; a chart point or spark number it cannot read is dropped (a spark with
  fewer than 2 left is left out);
- an unknown tone is `neutral`, an unknown mark `auto`, an out-of-range strength 3;
- a shape of an unknown kind, or missing a field it needs, is skipped;
- it never raises, whatever JSON it is given.

The web library writes the same reader in TypeScript and passes the same `display.json` and `formats.json`.

### Clicks, typed text and pages

- **Clicks** stay `{"type": "click", "plugin", "id"}`, from a row's button, a value's button, a table row's `id` or a
  chip. The host does not check that the id is one the plugin shows, as today.
- **`input`** is new: `Host.send` accepts `{"type": "input", "plugin", "id", "text"}` for a known plugin, an `id` of
  at most 500 letters and a `text` of at most 200 letters.
- **`page`** is new: `Host.send` accepts `{"type": "page", "plugin", "id", "offset"}` for a known plugin, an `id` of at
  most 500 letters and a whole-number `offset` from 0 to 2^53 − 1.
- For `click`, `input` and `page`, an `id` or `text` with half a letter in it is refused, with the same check as
  `_text`: it could not be written to the plugin as UTF-8. Anything else is refused with `ValueError`, as for other
  messages.
- The host passes `{"type": "input", "id", "text"}` and `{"type": "page", "id", "offset"}` to the plugin under the same
  limit as clicks (`MOST_CLICKS`). A plugin that does not know them ignores them, as every plugin must ignore unknown
  messages.

### The view's readers

The view's form changes, so everything that reads it changes in this item:

- **The overlay** (`leafpeek/host/screen.py:266`): reads each plugin with `read` (see below).
- **`panel.html`** (`leafpeek/host/web/panel.html`), on the local web page.
- **`panel.html` handed to other programs**: the `G` message of the core's process (`leafpeek/host/process.py:161-171`)
  hands a plugin's page, `panel.html` for a plugin without its own, to a program that shows it elsewhere, where
  `/look.css` cannot be fetched. When `panel.html` is handed out this way, its `<link>` to `/look.css` is replaced by a
  `<style>` holding `look.css`'s contents.
- **Tests that build or read the view**: `tests/test_host.py:34` (the `plugin` helper builds a view from today's
  `Drawing`), `tests/test_host_settings.py:52` and `tests/test_development.py:1050` (read `row["parts"]`), and the
  round-trip tests `tests/test_overlay.py:96-100` and `tests/test_plugins.py:232`, which check that
  `Drawing.of(drawing.to_json())` gives the drawing back. That no longer holds, since the view is not a plugin message;
  they are rewritten to check the conversion and that `read` gives what the overlay draws.

### The Python kit

`leafpeek.plugin` gains `Pairs`, `Stat`, `Progress`, `Notice`, `Table`, `TableRow`, `Cell`, `Section`, `Chart`,
`Series`, `Band`, `Reference`, `TimeRange`, `Chips`, `Choice`, `Input`, `Outline`, `Label` and `TONES`. A draw
function returns them mixed with rows and shapes, in panel order, as today.

- **Values in the kit**: a `str` is text and an `int` or `float` a number; `Cell(...)` gives the rest. (`Value` is
  already the name of a value read from the game, so the kit's is `Cell`.)
- **Actions**: `Button(text, action, id=None)` (the id defaults to the text, as today); `TableRow(..., id=, action=)`;
  `Chips(choices, chosen=, action=)`, called with the chosen id; `Input(id, button, action, placeholder=, value=)`,
  called with the text; `Table(..., id=, total=, offset=, page=)`, `page` called with the wanted offset. Two things with
  one id raise `ValueError`, as two buttons with one text do today.
- **Rows**: `Row(*pieces, colour=…)` sends an old row, as today, so it is drawn monospaced and columns padded with
  spaces still line up. `Row(*pieces, tone=…, mark=…, mono=False)` sends a `row` part. Giving both `colour` and `tone`
  is a `TypeError`.
- **Shapes**: `Box` and `Text` are unchanged. `Line` takes `tone=` and `thickness=`; `Line(x1, y1, x2, y2, colour)`
  still works.
- **Version**: `Plugin.leafpeek_version`, from `hello`.
- Every class checks its fields when made (an unknown tone or a number outside "Numbers" is a `ValueError`), as shapes
  do today (`leafpeek/overlay.py:22-27`), so a mistake shows where it is made.

### Today's displays in the meantime

The view's form changes here, so today's displays change with it, only as far as drawing what they drew before:

- **The overlay** (`leafpeek/host/screen.py`) reads each plugin through `read`, no longer `Drawing.of`. It draws `row`
  parts as it draws rows today, and every other part as the "Needs a newer LeafPeek" line. Outlines, labels and lines
  are drawn as today's boxes, texts and lines, coloured from `leafpeek.look` (a chip with the tone's fill and Canopy
  text). It draws no marks (see "Tones, strengths and marks").
- **The web page's panel** (`leafpeek/host/web/panel.html`) draws `row` parts with tones as CSS variables from the
  shared look's `look.css`, which the local web server now serves at `/look.css`; any other part is the same line.
  No marks.

Visible result: rows and drawings keep their places; their colours become the shared look's (no more yellow text).

### Shared examples

Four JSON files in `tests/ui_parts/`:

- for the **host** (the Python tests here; the server's host, if it is ever written in another language):
  - `valid.json`: plugin messages and the view the host makes of each, covering every part, field, shape and
    conversion;
  - `refused.json`: plugin messages the host refuses, at least one per rule above, including the number bounds
    (2^53 − 1 accepted, 2^53 refused, `10**400` refused) and a lone surrogate in an id;
- for **every display reader**, the Python `read` here and the web library's TypeScript (web item, part 1):
  - `display.json`: view entries and what a lenient reader gives, including unknown keys, types, tones and shapes,
    and the number bounds (2^53 − 1 kept, 2^53 and `1e400` treated as missing);
  - `formats.json`: numbers, prices, price ranges, ages and clocks with their text, in English (United States) style,
    including the half-way cases above.

No JSON Schema: none of LeafPeek's dependencies reads one, and the example files are a contract both sides run.

### The Market Analyzer's page, in parts

Checked against today's page (`web/index.html`) and the approved mockup (web item's `spec/mockups/market.html`):

| On the page | As parts |
|---|---|
| Search box and button | `input` (`id` "search") |
| "Did you mean" buttons; "Nothing scanned is called …" | a `row` of buttons; a `notice` |
| Category chips with counts | `chips`, a click sending the category's id |
| Item list: name with "Equip · cape", 7-day line, usual price (`~` when few), change, listed, sold | a paged `table` (50 a page): text with `note`; `spark`; `price` with `approx`; text "↑ 4%" (neutral: change is not a deal); two `number`s |
| Choosing an item shows its detail | the row's `id`; the plugin sends a `section` for that item |
| Usual range, last sale, average of last 3, a clean one | `stat` parts (the usual range a `price_range`), or `pairs` |
| History chart: median line, usual range shaded, listings below and above the range, sales, the usual price as a line, Week / 3 days / 24 h | `chart`: three `dots` series (`good` with mark `down`, `bad` with `up`, `neutral` with none: they differ by shape as well as colour) and a `line` series; `band`; `references`; `ranges`; `empty` "No sales or listings in this range"; `clip` from the usual range widened, so a mistyped listing does not flatten the rest |
| Current listings, cheapest first: when, seller and age, "your shop", stock, price ("↓ from 900K"), "▼ −29%" deal chip by strength, where | a `table` with `title`: `time` with `age`; text with `note`; text with `info` tone; Stock a `number` with `unit` ("3" with "× 100", sorting by bundles); `price` with `note`; text with `chip`, `good` 1 to 3, `mark` `down`; text |
| Newest listings: when, item, each, stock or SOLD, seller | a second `table` with `title`, paged by the plugin: `time` with `age`; text; `price`; Stock as above, or for a sold row `{"text": "SOLD", "tone": "info", "chip": true}` (the word itself is the signal, not only its colour); text |
| "Last shop scanned 53 s ago" | a `stat` or `pairs` value with `time` and `age`, or a `notice` |

Each needs nothing beyond this spec. The search's results are sent only after an `input`, as the web item's part 2
says, and long lists a page at a time, so the drawing stays small.

## Decisions

1. **The host converts old rows and shapes; the view holds only the new forms.** Then the web library and the new
   overlay each know one form, and old rows can be dropped at the 1.0 freeze by changing the host alone.
2. **The host stays strict inside a drawing; displays are lenient.** As the plugin-architecture item decided: the host
   is the newest side, and a refused drawing tells the author at once. This replaces the parent plan's "an unknown
   type is dropped with one log line": it is refused with one log line and the reason in the view, never a crash.
3. **No defaults filled in by the host.** It passes what was given, after checking; displays apply the defaults. A
   filled-in view would be several times larger for tables, and lenient displays need the defaults anyway.
4. **Values are shared by cells, pairs and stats**, so prices, times, chips and tones work the same everywhere.
5. **Formatting is the display's** (short prices, separators, local time, ages), from `number`, `price` and `time`, so
   the web can show the exact figure on hover and sort by it. The shared `formats.json` keeps Python and TypeScript
   the same; its cases are in English (United States) style so they have one right answer.
6. **Old colours keep their look on white backings.** A `text` with a `background` keeps both colours: a tone's colour
   on white could be unreadable (Pollen on white).
7. **`Row(colour=…)` still sends an old row**, so every Python plugin's padded columns stay monospaced; a `tone`
   asks for a part drawn in the interface font.
8. **Chart ranges are chosen in the display**, with no message: the points are already there, as on today's page.
9. **New parts show "Needs a newer LeafPeek" on today's displays** until parts 4 and the web app draw them: no drawing
   code is written twice, and that line is already the contract's rule for a part a display does not know.
10. **Shared example files, not a JSON Schema**: no new dependency, and both sides run the same cases.
11. **Converted old drawings carry `mark: "none"`** (owner's orchestrator, review round 1), so they look the same
    apart from colour on every display, old and new.
12. **Numbers in parts are bounded to ±(2^53 − 1)** (review round 1): beyond that JavaScript and Python disagree on
    the figure, so the two readers would show different numbers.
13. **Tables are paged by the plugin** (review round 1): the view holds only the page shown, so a 1,000-row list does
    not travel several times a second. This replaces the web spec's "shows every row (in pages of 50)".
14. **A refusal's reason is in the view**, by position (review round 1): the author sees it on the overlay or the web
    page, with no need to open the core's log, and no text from the game is repeated.

## Acceptance criteria

1. Every case in `tests/ui_parts/valid.json` passes: the Python kit, where it can make the message, makes exactly the
   message given, and `Drawing.of(message).to_json()` gives exactly the view given. Every part type, shape, tone,
   mark, value field and conversion row above appears in at least one case, and every converted row and label has
   `mark: "none"`.
2. Every case in `refused.json` raises `Wrong`. Each case places one distinctive marker string (for example
   `"MARKER-7"`) among its texts and keys, and the test checks that neither the error's text nor the view's `problem`
   contains that marker; it does not compare the error against every string in the case. A plugin sending one keeps
   its last good drawing, its view's `problem` names the place by position and LeafPeek's version, and the core's log
   has one line for it.
3. `read` gives exactly the expected output for every case in `display.json`, and raises nothing for any of 1,000
   random JSON values (nested lists, objects, numbers including whole numbers up to `10**400`, strings, `null`),
   generated with a fixed seed.
4. The Kill Counter from today's `docs/plugins.md`, unchanged, run by a host: its view has `row` parts with `mono:
   true`, `mark: "none"` and tone `neutral`; a row sent with `#ff5050` has tone `bad`; one sent with `#123456` keeps
   `colour: "#123456"`; its box is an `outline`; clicking Reset still clears its count (parent's criterion 8).
5. Every Python name in the request is importable from `leafpeek.plugin`; making one with an unknown tone, a strength
   on `warning`, a number of 2^53, or two things with one id raises `ValueError`; `Row("a", colour="#ff5050",
   tone="bad")` raises `TypeError`. A plugin's `leafpeek_version` is the host's version after `hello`.
6. `Host.send({"type": "input", "plugin": "p", "id": "search", "text": "Opal"})` reaches plugin `p` as `{"type":
   "input", "id": "search", "text": "Opal"}`, and the kit calls that input's action with `"Opal"`; `{"type": "page",
   "plugin": "p", "id": "items", "offset": 50}` reaches it likewise and the kit calls the table's `page` with 50. An
   unknown plugin, a non-text `id` or `text`, a text of 201 letters, a lone surrogate in an `id` or `text` (also for
   `click`), or an `offset` that is negative, not whole, `true` or 2^53 raises `ValueError`.
7. Today's overlay, given a test view holding an old row, a `stat` part, an unknown part type, an unknown key in a row
   and an unknown shape kind: draws the row as today, two "Needs a newer LeafPeek" lines, and no shape for the unknown
   kind, without error. A `bad` row is drawn in `leafpeek.look`'s bad colour, with no mark.
8. The local web server serves `/look.css`, equal to `leafpeek/look/look.css`; `panel.html` holds no `#` followed by
   six hex digits; and the `G` message's answer for a plugin without its own page holds `look.css`'s contents and no
   link to `/look.css`.
9. `formats.json`'s cases pass with the Python formatter, including 999,499, 999,500, 1,225,000 and 1,235,000.
10. `docs/plugins.md` lists every part, value field, tone, shape and limit above, says a letter is a Unicode code
    point, and shows the Kill Counter both ways; `docs/displays.md` describes the view's parts, the reading rules,
    `input`, `page` and `problem` for a refused drawing; the parent's `foundation.md` section 6 points to
    `docs/plugins.md` for the fields.
11. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.

## Risks

- **Two readers, Python and TypeScript.** They can drift. The shared example files are the guard; a field added
  without a case in them is a review finding. Counting letters (code points against UTF-16 units) and rounding
  halves are the two places they most easily differ, and both have cases.
- **A refusal is reported by position, not by quoting.** "panel 2, table, row 14, cell 3" is less direct than the
  text itself, but text in a drawing may be read from the game (other players' names), so it is never repeated.
- **A plugin newer than its host is refused whole.** A plugin using a part that a later LeafPeek adds draws nothing on
  an older one; its problem line says why and which LeafPeek it is, and `hello`'s `leafpeek` lets the plugin avoid it.
- **Between this item and part 4**, a plugin author who adopts parts sees "Needs a newer LeafPeek" on the overlay, and
  no marks on toned rows. The release note says so; the orchestrator should not cut a version between this item and
  part 4.
- **Larger drawings.** Charts and tables raise what a drawing may hold. A drawing is sent several times a second, and
  the view is read every 200 ms by the web page. The limits are measured before they are fixed (plan step 3), paging
  keeps long lists out of the view, and plugins should send large parts only on request.
- **The overlay's buttons.** Values, table rows, chips and pagers add things to click. The 30-button limit covers rows
  only; part 4 must keep the overlay's button windows to 30 in all (it shows 8 table rows and no details).
- **The shared look must be merged first**: tones' colours come from `leafpeek.look`. This item is blocked by it.
- **Separate changes, not made here:**
  - a refused drawing keeps the plugin's last good shapes on the game, which may by then mark the wrong place;
    whether to clear them is a change of its own;
  - a newer overlay connected to an older host reads old rows as unknown parts and shows "Needs a newer LeafPeek",
    when it is the host that is older; noted on the plugin-architecture item's part C (the overlay), which is where an
    overlay first meets a host of another version.

## Questions for the owner

None. Every open question above was decided with its reason.

## Review round answers

Round 1 (NOT DONE). Every finding accepted.

| # | Finding | Answer | Where |
|---|---|---|---|
| 1 | Converted old drawings would gain marks, so they would not look the same | Converted rows and labels carry `mark: "none"`; `row` gains `mark`; today's displays draw no marks before part 4 | "Tones, strengths and marks", "Old rows and shapes", decision 11, criteria 1, 4, 7 |
| 2 | Numbers unbounded; Python and TypeScript disagree past 2^53 | Every number in parts within ±(2^53 − 1); the host refuses, the reader treats as missing; boundary cases in `refused.json` and `display.json`; `10**400` in the random test | "Numbers", decision 12, criteria 2, 3, 5 |
| 3 | Readers of the view left out | `process.py`'s `G` message (`look.css` put inside the page), and the five tests named | "The view's readers", criterion 8, plan step 3 |
| 4 | Limits unclear | Shapes stay 2,000; panel entries 5,000 on their own; spark numbers and band triples count as points; button text covers row, value and input buttons and choices; `FARTHEST` for shapes only; measured first | "Limits", "Numbers", plan step 3 |
| 5 | Typed text could hold half a letter | `_text`'s check on `input`'s `text` and on the ids of `click`, `input` and `page` | "Clicks, typed text and pages", criterion 6 |
| 6 | Refusals seen only in the log; QA scenario 4 held for no plugin | Reason by position in the plugin's `problem`, with LeafPeek's version; `hello` gains `leafpeek`; QA scenario 4 rewritten | "The host is strict", decision 14, criteria 2, 5 |
| 7 | Criterion 2 could not be checked as written | One marker value per case, checked; Risks says "by position" | criterion 2, Risks |
| 8 | Shared files underspecified | `formats.json` in English (United States) style; half-way cases; a letter is a code point (in `docs/plugins.md`); which files are for the host and which for every reader | "Values", "Limits", "Shared examples", criteria 9, 10 |
| Gap | Chart series told apart by colour alone | `series` gains `mark` (legend and dot shape) | "The parts", Market Analyzer table |
| Gap | No empty chart, outliers flatten it | `empty` and `clip` on `chart` | "The parts" |
| Gap | No usual price range | `price_range` value | "Values" |
| Gap | Tables had no heading | `title` on `table` (or a `section`, drawn as a card on the web) | "The parts" |
| Gap | No time or age | `time` value with `clock` or `age` | "Values", `formats.json` |
| Gap | Stock and SOLD not mapped | Stock a `number` with a unit; SOLD an `info` chip with its word | Market Analyzer table |
| Conflict | Web spec's "pages of 50" against a small view | Plugin-paged tables (`id`, `total`, `offset`) and a `page` message; comments on the web-app and Market Analyzer web items | "The parts", decision 13 |
| Separate | Last good shapes kept on a refusal; newer overlay with older host | Named in Risks; one-line comment on part C (the overlay) | Risks |
| Separate | View size at the new limits never measured | A plan step in implement, before the limits are fixed | "Limits", plan step 3 |

## Final check answers, 2026-12-15

The last review round (after 3d82b77) found four small gaps. They are settled here and take precedence over earlier text.

- **What the limit measurement uses.** The worst case: every letter limit filled with characters outside the basic range
  (which `json.dumps` writes as 12-byte escapes), and every id at its longest. Ids count toward the letters (20,000, as measured). Both the
  plugin's message and the view are measured. A plugin message that is too long or is not JSON is refused like any other,
  and the plugin's `problem` says "the drawing was too long" or "the drawing was not readable", with LeafPeek's version.
- **Rounding numbers with a fraction.** Rounding works on the shortest decimal form of the number, as JSON writes it
  (`Decimal(repr(x))` in Python; the number's own text in JavaScript), half away from zero. `formats.json` gains 2.675 at 2
  decimals → 2.68, prices 1.5 → 2 and 2.5 → 3, and −2.5 → −3.
- **Reversed ranges.** A chart's `clip` or a `band` triple whose low is above its high is refused by the host; the lenient
  reader treats it as missing.
- **Redrawing.** After an `input` or a `page`, the kit sends a new drawing, as it does after a `click`.
- **Also named:** `tests/test_debugger.py:329-345` (reads shapes; `box` becomes an outline) and `tests/test_host_process.py:72`
  and `:245` (read `row["parts"]`) are rewritten with the other readers. A refusal's reason stays until a drawing is
  accepted or the plugin is started again.
