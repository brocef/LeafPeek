# Plan: the tone of a whole part, on the overlay and on the web

Each step begins with a test that fails, and ends with all tests of the files it names passing. Steps 1 and 2 are the first half (the
three lost tones) and can be merged alone.

- Python tests: `/Users/brian/Projects/LeafPeek/.venv/bin/pytest <file>` from the worktree.
- Web tests: `npm test` at the root. In a worktree this needs Node's packages there first (CONTRIBUTING.md, "Node, for web work").

Since this was written: steps 1 and 2 are on main (merges 46a4b839 and e9bdffc2), so building began at step 3. `in_part_tone` and
`_cells` are there already, and `_column_widths`, new on main, now takes each column title as pieces, so that it counts the sign.

## Step 1: the overlay draws a stat's and a progress bar's tone

Files: `tests/test_overlay_layout.py`, `leafpeek/host/overlay_layout.py`.

1. Tests: criteria 2 and 3, with parts read through `read_part`, as the file's `card` helper does. Both fail: the figure is "312" in
   Vellum, and the bar is Lantern.
2. Add `in_part_tone(value, tone, own_mark=True)` beside `mark_of`: the same rule as `inPartTone` in the web library's `tone.ts`.
3. `_stats`: pass the value through it. `_progress`: the mark before the label, and the label and the bar's filled part in the tone.

## Step 2: the overlay draws a table row's tone

Files: the same two.

1. Tests: criterion 4, for a row without an `id`, one with an `id` (one button drawn from its cells), and one whose cell has a tone of
   its own. They fail: no ✕ is drawn.
2. Add `_cells(row, click)`, which `_table` uses for each row: cells through `in_part_tone(..., own_mark=False)`, and the row's mark
   as a piece before the first cell. The column's width then includes the mark.

## Step 3: the signs and words, held in one shared file

Files: new `tests/ui_parts/tones.json`, `tests/test_overlay_layout.py`, new `web/library/test/parts/tones.test.tsx`,
`leafpeek/host/overlay_layout.py`, `web/library/src/parts/tone.ts`, new `web/library/src/parts/Toned.tsx`,
`web/library/src/styles.css`.

1. `tones.json`: for each of the seven tones, `sign` and `word`, as the spec's "The sign" and "What a screen reader says" give them.
2. Tests: `sign_of(tone)` gives each `sign`; the web's `<Sign tone>` shows each `sign` and gives each `word` to a screen reader. Both
   fail, as neither exists.
3. Python: `WORDS` for `info` and `remembered`, and `sign_of(tone)`.
4. Web: `wordOf(tone)` in `tone.ts`. In `Toned.tsx`, `Sign` (the mark with `aria-hidden` and the word in `lp-unseen`, or the word shown)
   and `Heading` (its children unchanged for `neutral`; otherwise a span in the tone, with the sign unless `sign={false}`).
5. `styles.css`: `.lp-sign-word`, in the caption's size, in the parts' half of the file.

## Step 4: the overlay draws the tone of pairs, sections, tables and charts

Files: `tests/test_overlay_layout.py`, `leafpeek/host/overlay_layout.py`.

1. Tests, over the six tones: criterion 5 for each part, a table without a title, and one with neither title nor column titles.
   Criterion 7 for pairs and a section. Criterion 9 for long titles and labels, in `widths_hold`. The tone tests fail; the width test
   passes from the start and guards the change.
2. A test for criterion 8: each part with no tone and with `neutral` gives the same shapes, and the exact text, colour and place of
   one heading of each part, written down from main. It passes from the start and guards the change.
3. `_sign(tone)` and `_heading(text, font, colour, tone)` in `Cards`, used by the section, the table's title and the chart's line.
4. `_pair` takes the tone: the sign before the first label, and the value through `in_part_tone(..., own_mark=False)`.
5. `_table` without a title: the sign before the first column title, and every column title in the tone.

## Step 5: the web page draws the tone of pairs, sections, tables and charts

Files: `web/library/test/parts/tones.test.tsx`, `web/library/src/parts/Pairs.tsx`, `Section.tsx`, `Table.tsx`, `Chart.tsx`.

1. Tests, over the six tones with the real look: criterion 6 (without `input`), 7, 8 and 10. They fail except for criterion 8, which
   guards: its HTML is written down from main in the test.
2. `Section`, `Table` and `Chart`: wrap the title in `Heading`. A toned chart without a title shows the sign alone.
3. `Table` without a title: each column title in `Heading`, the sign only on the first. The sort arrow stays outside.
4. `Pairs`: `Sign` before the first label, values through `inPartTone(value, tone, false)`.

## Step 6: the web page draws the tone of an input

Files: `web/library/test/parts/tones.test.tsx`, `web/library/src/parts/Input.tsx`, `web/library/src/styles.css`.

1. Tests: the border's colour for each tone; the description and no `aria-invalid` (criterion 10); criterion 11. They fail.
2. `Input`: the tone's class on the form, `Sign` with an id before the field, and `aria-describedby` on the field when toned.
3. `styles.css`: one border rule for each of the six tones, since `currentColor` on the field would be the field's own text colour.
   The sign is centred on its own, so an input with no tone keeps its layout.

## Step 7: the built app, and a plugin for the owner to look at

Files: `leafpeek/host/web/app/` (written by the build), new `tests/plugins/part_tones/plugin.yaml` and `main.py`,
`tests/test_ui_parts_kit.py`.

1. Test: the plugin's drawing passes the host's check, and names each tone on each of the five parts and on a stat, a progress bar and
   a table row. It fails, as there is no plugin.
2. The plugin: a section for each tone, made with the Python kit, with made-up data and an "Own tone" line in each group of pairs. It
   has no player's name. The overlay cuts a card at 14 lines, so "N more" opens the rest.
3. `npm run build:app`; `tests/test_built_app.py` passes again. Commit what it wrote alone, so it can be made again after a merge.

## Documentation Sync

- **[Public-Plugin-API]** `docs/plugins.md`, "UI parts": what a whole part's tone looks like, a row for each part; the inner tone
  wins; a `neutral` value takes the part's tone; what `info` and `remembered` show. Correct the paragraph that says every part is drawn
  with its colour and mark.
- **[Design-Decision]** `docs/design.md`, "UI parts in the protocol": two sentences with the rule and the date.
- `docs/look.md`, "Tones, for plugin authors" (written by hand, not generated): `remembered` has no mark either.
- **[User-Visible]** `docs/release-notes/upcoming/2026-12-16-draw-the-part-level-tone-of-pairs-sections-tables-charts-and-inputs-on-the-overlay-and-on-the-web.md`,
  under "For plugin authors": the three tones that were lost on the overlay, and the five that are new.
- **Capability** `apps/connect`: "with its tone's colour and mark" becomes "with its tone's colour and a mark or a word", through the
  `capabilities-create` skill.
- Not fired: `README.md`, `docs/displays.md` (no message changes), `docs/compatibility.md`, `docs/recordings.md`, `examples/`,
  `CONTRIBUTING.md`, `AGENTS.md`.

## Verification

- `pytest tests/test_overlay_layout.py tests/test_ui_parts_kit.py tests/test_ui_parts_display.py tests/test_look.py
  tests/test_built_app.py`, `npm test`, `python -m leafpeek check-rules leafpeek/`, `tcw validate`.
- Criterion 13: `git diff --stat main -- leafpeek/platform leafpeek/look leafpeek/host/ui_parts.py web/library/src/read` is empty.
- By looking: compare the plugin of step 7 on the web page and on the overlay with the picture from the spec stage. The owner does the
  same at QA.

## Size

| What | Lines, about |
|---|---|
| Overlay (`overlay_layout.py`) | 65 |
| Web library | 65 |
| Tests and the made-up plugin | 250 |
| Documents | 40 |

The first two are measured from the trial; the others are estimates.
