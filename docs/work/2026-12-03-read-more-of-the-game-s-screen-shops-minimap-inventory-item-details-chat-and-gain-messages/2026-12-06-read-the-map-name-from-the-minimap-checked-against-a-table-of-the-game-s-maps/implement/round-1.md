# Implement round 1

## What was done

**Step 1, the panel.** `leafpeek/builtin/minimap.py`:
- `MinimapPanel` finds the "WORLD" button exactly (`builtin/templates/minimap-world.png`, cut from `sweatbottom-shop`, 10 × 34
  pixels of the button only).
- The state comes from the "–" button and the "+" button beside it: full, minimized or compact.
- The area begins 520 columns left of the button, or at the picture's edge.

**Step 2, the minimized bar.** Its black letters are read with `gain_messages.font()`:
- They are split at the colon, since the gap after it is not a space.
- Each `l` is also tried as `I`.
- The table must hold exactly one title among the readings.
- Values: `Map`, `MapTitle` (a shared title), or the reasons `not_open`, `no_name_shown`, `unreadable` and `not_in_table`.
- The extension is in `BUILT_IN_EXTENSIONS`. The debugger shows "Street: Name #id" below the minimap.

**Step 3, the full title.**
- `TitleFont` and `title_lines` hold the full title's lettering.
- A pixel is ink when it is at least half way from the panel's colour to white.
- `leafpeek minimap-font --title RECORDING "Street" "Name"` (`leafpeek/tools/minimap_font.py`) learned 39 characters from 11
  titles in 20 stretches of recordings, with every word settled. The font is `builtin/templates/minimap.json`.

**Guard against a covered end.** Both readers need only the panel's own colour (the bar's grey) after a line's last letter and its
shadow.

**Step 4 waits for the owner's recording session** (the route in the request's amendment). It brings the full state from 39 to
61 characters, and `<` and `>` to the bar. Nothing in steps 1 to 3 depends on it.

## Tests (run just now)

- `.venv/bin/pytest`: **938 passed, 4 skipped** in 3 min 50 s, the same time as without the minimap reader.
- `tests/test_minimap.py`, 22 tests:
  - every one of the 279 bar titles drawable today, drawn and read back;
  - every title the full letters cover (at least 50), drawn and read back;
  - the full title on panels of 120 to 170;
  - a shared title gives a `MapTitle`;
  - the four reasons;
  - a window over the end of "Ant Tunnel III", in both states;
  - two candidate titles give none;
  - the recordings, every third frame;
  - speed, under 5 ms a frame.
- Every frame of every recording was read once (a scratch script): **no frame gave a wrong map.**
  - Full and minimized minimaps were read in 23 recordings.
  - The rest gave `not_open` (closed, faded, or off-colour `m0-smoke-2026-12-01`) or `no_name_shown` (compact).
- `leafpeek check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.

**Test-first:** the tests were written after the code. Every test was then seen failing against a broken copy of the code:
- the covered-end test before its fix;
- the shared-title test, with `MapTitle` removed;
- the compact-state test, with compact read as full;
- the two-titles test, added because removing that rule broke no other test.

## What the plan or spec got wrong

- The full title's letters split into pieces at the ink level. `glyphs.Font` cannot hold them, so the tool groups pieces into
  letters and the reader tries every grouping (plan amendment).
- "Minimized" was told by both buttons being grey; the "+" is blue whenever the minimap can be opened (`gameplay-2026-12-03`).
- The spec's criterion 3 listed recordings that cannot be read: `m0-smoke-2026-12-01` has slightly wrong colours, and
  `m0-kill-2026-12-02`, `own-shop-open` and the `map-change` recordings show a faded minimap. The spec is corrected; the tested
  list is `RECORDED` in the test file.
- The spec counted 284 bar titles. That is maps; the distinct titles are 279.
- Neither document foresaw that a covered end could leave a shorter real title. Fixed with the panel check above.
- The tool is a `leafpeek` command, not a script in `tools/`.

## Records changed

- **Capability:** `reading/more-panels` set to Partial, with its gaps: the party size, compact, faded, letters not yet
  recorded, `< > *` on the bar, and browsers.
- **Documents:**
  - `docs/design.md`: 6.4 says the "only when changed" check is not built; 6.5 describes the minimap; 9 describes its font.
    The value is named `map`, not `map_name`, throughout.
  - `README.md` and `docs/game-data.md`: a line each.
- **Follow-ups:**
  - `…/2026-12-06-read-the-map-name-from-a-faded-minimap`
  - `…/2026-12-06-read-the-minimap-title-only-when-it-changes`
  - `…/2026-12-06-read-the-party-size-from-the-party-list`
  - `leafpeek.work/2026-12-05-a-server-package-…/2026-12-06-read-the-map-name-from-a-browser-s-screen-sharing`

## Rejections answered

None; this is the first round.

## Decisions made without the owner

- **The value's name is `map`** (the spec), and the design's `map_name` examples were renamed to match. The value holds a whole
  `Map`, not only a name.
- **A faded minimap gives `not_open`**, not a reason of its own, until its follow-up item.
