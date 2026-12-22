# Spec: the tone of a whole part, on the overlay and on the web

## In short

- **The request is right about the five parts, but it misses three more.** On the overlay, the tone of a `stat`, a `progress` and a
  table row is lost too, although the web page draws them.
- **The rule the request points to on the overlay does not work.** The overlay's rule for a stat is written, but never takes effect
  (see "Problem").
- **No plugin uses any of these tones**: not one that ships, not one on another branch, not the approved mockups. The only planned
  user of these parts, the Market Analyzer's page, does not ask for a toned whole part.
- **Recommendation: build it, in two halves.** The three lost tones are a defect: the first example in `docs/plugins.md` shows it.
  The five other tones are small, and `docs/plugins.md` already promises them. They are not urgent.
- **The picture** of every part and tone was made with trial code, outside the repository; the path is in the report on this stage.

## Since this was written

- 2026-12-22: the owner decided to build the five whole parts, with the words "info" and "remembered".
- The three lost tones (a stat, a progress bar, a table row on the overlay) are on main, by an item of their own. "Problem" describes
  the code before that, and criteria 2 to 4 are met there.
- Main now also keeps a wide table inside its card, so the remark in brackets in criterion 9 no longer holds: a toned table's columns
  are narrowed like any other's.

## Capability changes

| Capability | Change |
|---|---|
| `apps/connect` (Write a plugin in any language) | changed: a tone named on any part is drawn, by a mark or a word as well as by colour |

`apps/overlay` and `tools/plugins-web-page` stay as they are: their records say nothing of a whole part's tone.
No term changes in the taxonomy.

## Problem

`docs/plugins.md` says that every part may have a `tone`, and that the overlay draws each part "with its tone's colour and mark".
Both are untrue for most parts. What each display does today:

| Part | Overlay | Web page |
|---|---|---|
| `row`, `notice` | drawn | drawn |
| `stat` | **lost** | drawn |
| `progress` | **lost** | drawn |
| a table's row | **lost** | drawn |
| `pairs`, `section`, `table`, `chart` | **lost** | **lost** |
| `chips` | the part is never drawn there | drawn |
| `input` | the part is never drawn there | **lost** |

This was checked by running the overlay's layout on each part with and without a tone, and by reading the web components.

Why each is lost on the overlay (`leafpeek/host/overlay_layout.py`):

- **Stat** (line 638): it asks for the value's tone, and falls back to the stat's own only if the value has none. But the reader
  fills in `neutral` for a value without a tone (`leafpeek/host/ui_parts.py`, line 670), so the stat's own tone is never used.
- **Progress** (lines 665 to 683): the label is always Vellum and the bar always Lantern.
- **Table rows** (lines 716 and 743 to 763): `row["tone"]` is never read.
- **Pairs, section, table and chart** (lines 599 to 615, and 707): the tone is read at line 587 and not used.

On the web, `Pairs.tsx`, `Section.tsx`, `Table.tsx` (for the whole table), `Chart.tsx` (for the whole chart) and `Input.tsx` never
read `part.tone`.

No test notices: `tests/test_overlay_layout.py` and the web library's part tests, as they are today, also pass with the trial code in
place, which draws all of these tones.

## Goals

1. Every tone that a plugin may name on a part is visible wherever that part is drawn.
2. The overlay and the web page follow the same rules.
3. Colour is never the only sign.
4. A part with no tone, or `neutral`, looks exactly as it does today.

## Non-goals

- **Which fields a plugin may send.** The protocol, the Python kit and both readers stay as they are.
- **New colours, marks or sizes.** `look.json` does not change.
- **The sign of `info` and `remembered` on the parts that draw a tone today** (rows, chips, stats, progress, table rows). They
  have no mark there, and stay so.
- **The tone of a chart's series and references.** The web page draws it, and the overlay draws no chart.
- **An error state for the input** (see "The input").
- **A chart's title on the overlay**, which is not shown today.
- **`leafpeek/platform/`** and the list of dependencies.

## Design

### The sign

A toned whole part shows a **sign** once, in the tone's colour:

| Tone | Sign |
|---|---|
| `good`, `bad`, `warning`, `unknown` | the tone's mark from the look: ✓ ✕ ! ? |
| `remembered`, `info` | the word itself, small: "remembered", "info" |
| `neutral`, or no tone | nothing |

The word is needed because the look gives those two tones no mark. A part may also have no title to colour, and then nothing else
would show the tone.

### Each part

| Part | Where the sign goes | What takes the colour |
|---|---|---|
| `section` | before the title | the title |
| `table` with a title | before the title | the title |
| `table` without a title | before the first column title | every column title |
| `chart`, on the web | before the title, or alone in its place | the title |
| `chart`, on the overlay | before "Open the web page for the chart" | that line |
| `pairs` | before the first label | every value with no tone of its own; labels keep their colour |
| `input`, on the web only | before the field | the field's border |

`pairs` has no title, so it follows the rule a toned table row has on the web: the mark once, and the colour on the values.

### The three lost tones on the overlay

They follow what the web page does today:

- **Stat**: the figure in the stat's tone with its mark, unless the value has a tone of its own.
- **Progress**: the mark and the label in the tone, and the filled part of the bar in the tone. With no tone the bar stays Lantern.
- **Table row**: the mark once, before the first cell, and every cell with no tone of its own in the row's tone.

### Tones inside a toned part

- **The inner tone wins.** A value, row, series or part that names a tone keeps it, with its own mark.
- **A section, table or chart does not pass its tone on.** The tone colours its heading only. A toned row in a toned table shows both.
- **`neutral` cannot be told from no tone.** The reader fills in `neutral`, so a `neutral` value inside toned `pairs` takes the
  tone of the pairs, as in a stat today. `docs/plugins.md` will say so.
- **A mark that a value names** (`up`, `down`, `none`) stays, in the part's colour.

### The input

- **It has no error look of its own.** `Input.tsx` has two states: usable, and disabled when nothing can be sent. A plugin's tone is
  the way to say "nothing found".
- **Disabled**: the field, its border and the button fade as they do today. The sign does not fade, because what it says still holds.
- **Focus**: the Lantern ring stays, outside the toned border.
- **`bad` does not mean the text is wrong**, so the field is not marked invalid for a screen reader.

### The overlay needs no new shape

Every sign and heading is text, in pieces the layout already places. The trial drew all of it without touching `leafpeek/platform/`.

A sign takes no line of its own. There is one exception: a toned table with neither a title nor any text in its column titles gets a
line for the sign. (Found while building: a toned table without a title gets one too when it has so many columns that the sign beside
them would push the last out of the card, such as twelve columns and "remembered".)

### What a screen reader says on the web

- The mark is hidden from it, and a word is read in its place: "good", "bad", "warning", "not known". "remembered" and "info" are on
  the page already, and are read once.
- **Section**: the word is part of the title button's name, such as "warning Potions".
- **Pairs, table and chart**: the word is read just before the first label, the title or the first column title.
- **Input**: the word is the field's description, read after its name.

### The answer not chosen: refuse or drop the field

| Answer | For | Against |
|---|---|---|
| Refuse a tone on the five parts | nothing to draw; a mistake is told at once | the host refuses a whole drawing for one bad field, so a plugin that names one today would lose its panel; the approved foundation says every part may carry a tone |
| Keep it, and document that it is not drawn | three lines of text | a field that does nothing; an author finds out only by trying |
| **Draw it** | what the guide says becomes true | about 130 lines of product code that no plugin uses yet |

If the owner prefers less, the first half (the three lost tones) stands alone, and the second answer covers the rest.

### Other branches

| Branch | Shared files | How clashes stay small |
|---|---|---|
| `web-controls` | `styles.css` (its lines are in the app's part, from line 176), `docs/plugins.md` (line 5), `docs/design.md` (line 2149 on), the built app | this item's rules stay in the parts' half of `styles.css`, above line 110 |
| `row-values` | `docs/plugins.md` (line 14), `docs/design.md` (line 2070 on), `built-from.json` | this item changes `docs/plugins.md` from line 179 on, and `docs/design.md` near line 2003 |

- **No waiting branch changes** `overlay_layout.py` or `web/library/src/parts/`.
- **The built app** (`leafpeek/host/web/app/`) clashes with both. It is never merged by hand: run `npm run build:app` again after the
  merge.

## Acceptance criteria

"Toned" means any of the six tones other than `neutral`. "The sign" is the one in the table above.

1. **Shared cases.** `tests/ui_parts/tones.json` lists each tone with its sign and its spoken word. One Python test and one web test
   read it, and each fails if its display gives something else.
2. **Overlay, stat.** `{"type": "stat", "tone": "good", "value": {"number": 312}}` draws "✓ 312" in the colour of `good`. With the
   value's tone `bad` it draws "✕ 312" in the colour of `bad`.
3. **Overlay, progress.** A toned bar draws its mark, label and filled part in the tone. With no tone the label is Vellum and the
   filled part Lantern.
4. **Overlay, table row.** A `bad` row of two cells draws one ✕, before the first cell, and both cells in the tone. A cell with a
   tone of its own keeps it. This holds for a row with an `id` too.
5. **Overlay, the four parts.** For each tone, `pairs`, `section`, `table` (with and without a title) and `chart` draw the sign
   exactly once, and in the tone's colour exactly what "Each part" says.
6. **Web, the five parts.** The same, with `input`: its border has the tone's colour.
7. **Inner tones.** On both displays, a `good` value in `bad` pairs is drawn "✓" in the colour of `good`, and the parts in a toned
   section are drawn as they are in one with no tone.
8. **Nothing changes without a tone.** On the overlay, each part with no tone and with `neutral` gives the shapes it gave before this
   item. On the web, it gives the HTML it gave before.
9. **Width.** At text sizes 0.6 to 2.5, a toned part whose columns fit the card keeps every text inside it, long titles and labels
   included. (Columns wider than the card already put a "…" outside it today, with or without a tone; that is a fault of its own.)
10. **Screen reader.** The accessible name of a `warning` section's button is "warning Potions". A `bad` input's field has the
    description "bad", and no `aria-invalid`. A mark drawn by a sign has `aria-hidden="true"`.
11. **Disabled input.** The field and button of a toned input are disabled when nothing can be sent, and the sign is outside both.
12. **Documents.** `docs/plugins.md` says how a whole part's tone looks and that a `neutral` value takes the part's tone.
    `docs/look.md` no longer says that every tone but `info` and `neutral` has a mark: `remembered` has none either.
13. **Untouched.** `git diff` against main shows no change under `leafpeek/platform/`, in `leafpeek/look/`, or in the two readers.

## Risks

- **No plugin uses it.** The look is judged on made-up panels, and may need another change once a real plugin uses it.
- **Plugins that named a lost tone will look different.** That is what their authors asked for. No plugin that ships names one.
- **A toned row makes a table on the overlay wider**, because of its mark. A wide table may then be cut sooner at the card's edge.
- **"remembered" is long.** In a narrow column it makes a first label wrap, or a field shorter.
- **"info" may read as noise** before a title such as "Your listings". The owner decides (below).
- **`unknown` is close to the usual grey** of labels and titles. The ? carries it, not the colour.

## For the owner to decide

1. Is the word before `info` and `remembered` parts wanted? Without it, those two tones would show by colour alone.
2. Are the five tones wanted now, or only the three lost ones?

## QA plan

Not posted yet: the orchestrator posts it as the item's comment.

```
QA plan
What you need: a copy of the repository. The game is needed only for scenario 3.
Setup: copy tests/plugins/part_tones into ~/LeafPeekData/plugins, start `LEAFPEEK_DEVELOPMENT=1 .venv/bin/leafpeek run --overlay`,
and open http://127.0.0.1:8770. The plugin "Part tones" shows made-up data: a section for each tone. Delete the folder afterwards.

1. Web page, each part. Open the page "Part tones". Each toned pairs, section, table, chart and input shows a mark or a small word
   and the tone's colour. The first section, with no tone, looks plain.
2. Web page, tones inside. In each group of pairs, the line "Own tone" stays green with its check mark.
3. Overlay. The card "Part tones" shows the same marks, words and colours as the web page. The figure, the bar and the toned table row
   are coloured too. Inputs are not drawn on the game.
4. Without colour. Turn on greyscale (macOS: System Settings, Accessibility, Display, Color Filters). You can still tell the tones apart.
5. Nothing else changed. The Progression Tracker, the Market Analyzer and the Debugger look as before.

Not tested: a real screen reader (automatic tests check the words it is given), and the overlay on Windows.
```
