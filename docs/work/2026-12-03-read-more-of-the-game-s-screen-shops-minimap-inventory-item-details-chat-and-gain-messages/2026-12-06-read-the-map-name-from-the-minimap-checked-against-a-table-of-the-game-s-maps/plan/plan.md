# Plan: read the map name from the minimap

## Measured before planning (2026-12-06)

- **The full state's lettering is the same on any panel.** Each pixel's ink was computed as
  `(darkest channel − panel) / (255 − panel)`, the panel being the title area's most common value. "Dungeon" on a panel
  of 142 (`m0-smoke-2026-12-01`) matches "Dungeon" on a panel of 153 (`gains-2560`, a doubled 2560-wide picture with one
  pixel of each block taken, and `gains-bright-2`). The worst difference is 0.01, and no pixel differs by more than 0.08.
- **So the full state can use `glyphs.Font` as it is:** ink above 0.5 counts as ink, which gives the same on/off letters
  on any panel. This replaces the spec's "cut into a few levels".
- **The panel is anchored by the "WORLD" button**, which looks the same in all three states. The "–" and "+" buttons
  beside it show the state:
  - full: "–" blue, "+" grey;
  - compact: both blue;
  - minimized: both grey, on the grey bar.
  This replaces the spec's way of telling the states. The spec is corrected to match.

## Step 1: the panel and its states

**Creates:**
- `leafpeek/builtin/minimap.py`, with `MinimapPanel` (a `PanelDefinition` named `minimap`).
  - It finds the "WORLD" button with a `Finder` on its picture.
  - It tells the state from the colour of the "–" and "+" buttons at their fixed offsets from it.
  - It gives the title area for the state:
    - minimized: the bar's row, from its left edge to the "–" button;
    - full: the title area under the header, right of the map's picture.
- `leafpeek/builtin/templates/minimap-world.png`, the button, cut from `m0-smoke-2026-12-01`. It is a crop of the
  interface only.
- `tests/test_minimap.py`, with each state found and told on frames of:
  - `m0-smoke-2026-12-01` (full);
  - `gameplay-2026-12-03` (compact);
  - `sweatbottom-shop` (minimized);
  - a picture with no minimap.

**Done when:** those tests pass.

## Step 2: the minimized reader and the `map` value

**In `minimap.py`:**
- `MinimapReader` produces `map`.
- In the minimized state, the dark ink of the bar is read with `gain_messages.font()`. The text is split at the colon
  glyph, the street and the name are read each with `font().texts`, and `with_capital_i` is applied. Where it gives
  None, every I/l combination is tried against `maps.titled`, and a title is kept only if exactly one combination is a
  title.
- Values: a `Map`; a `MapTitle(street, name, ids)` when the title is shared; or `Reading.none` with `not_open`,
  `no_name_shown`, `unreadable` or `not_in_table`.

**Also:**
- `ValueDefinition("map")` is added, and `minimap.EXTENSION` goes into `BUILT_IN_EXTENSIONS` (`leafpeek/engine/loop.py`).
- **Tests (criteria 1, 2, 5, 6, 7):**
  - every title `font()` can draw, drawn into a made bar and read back;
  - the three recordings of the bar;
  - the compact recording;
  - a title not in the table;
  - "Hidden Street: Coconut Harvest" as a shared title.

**Done when:** those tests and the full suite pass.

## Step 3: the minimap font tool and the full reader

**Creates `tools/learn_minimap_font.py RECORDING "Street" "Name"`:**
- It finds the minimap in full state in each frame and turns the title area into on/off ink.
- It cuts each line into letters at empty columns. Where letters touch, it stops and says which title and where.
- It checks the count of letters against the title's characters, less spaces.
- It records each letter's ink, and its `before`/`after` from the gaps, into `leafpeek/builtin/templates/minimap.json`.
- It refuses a letter whose ink differs from the one already stored, and a title the table lacks.

**In `minimap.py`:** the full reader reads both lines with `Font.load("minimap")`, and looks the title up with `maps.titled`.

**Run the tool** on the 11 titles already recorded (spec criterion 3). That gives the 34 characters seen.

**Tests:**
- criterion 3, the recordings;
- criterion 4, every title the font has the letters for, drawn and read back. The test also reports how many titles
  are covered, which the owner's session will grow.

**Done when:** those tests pass.

## Step 4: speed, then the owner's session

- **Criterion 8:** time the panel and the reader over `m0-smoke-2026-12-01`'s frames, in a test.
- **The owner records the route** from the request's amendment.
  - The tool is run on each new title. Each Free Market room in the bar gives `<` and `>` to `gain_messages`' font as
    well, through `leafpeek build-templates` for names, as earlier letters were added. If that command cannot add
    them, they are added by hand from a cropped frame.
  - Then criteria 1 and 4 are checked with the full counts: 363 titles in each state.
- **This step waits for the owner's recording.** Steps 1 to 3 do not.

## Documentation Sync

- **D1:** `docs/design.md` 6.5 ("Minimap: map name"): the three states, the `map` value, and the reasons.
- **D2:** `docs/design.md` 9: the minimap title's font, measured here, smoothed with a shadow, read as on/off ink above
  half brightness. This replaces "did not identify the map name's font".
- **D3:** `README.md`: the `map` value, in the list of what LeafPeek reads.
- **D4:** the capability `reading/more-panels`, set to Partial with the gaps from the spec.
- **D5:** follow-ups: reading only when the title changes (design 6.4); a browser's pictures; the party list.

## Verification

- QA with the game: the five scenarios of the QA plan.
- The owner's recording session is needed before the full state covers every title. This plan says so; it is not a
  failure of steps 1 to 3.

## Amendments during implement (2026-12-06)

- **Minimized is told by the "–" button alone.** The "+" is blue when the minimap can be opened again (`gameplay-2026-12-03`,
  frames 138 to 166) and grey otherwise (`sweatbottom-shop`).
- **The area** starts 520 columns left of the "WORLD" button (or at the picture's left edge), because an area cannot start left of
  its panel's place. The reader finds the button again inside it.
- **The full title's letters fall apart.** At half brightness, letters such as H split into several pieces, so `Font` (one piece
  per letter) cannot hold them. The font is its own small format (`TitleFont`: letters, gaps between letters 1 to 3, gaps
  between words 3 to 5).
  - The tool groups each word's pieces into its letters. It keeps a grouping only when exactly one fits the letters already
    known and gives a letter the same ink each time; other words wait for more letters.
  - Reading tries every grouping and every gap, and the table settles the result.
  - The tool is `leafpeek minimap-font --title RECORDING "Street" "Name"` (a `leafpeek` command, like the other tools), not a
    script in `tools/`.
- **More titles were recorded than the spec counted:** 11 titles in 20 stretches of recordings, including Kerning City,
  Perion, Perion Dungeon Entrance and Deep Valley II. They teach 39 characters.
- **Nothing may follow a line's end.** A test found that a window over the end of "Ant Tunnel III" left "Ant Tunnel I", which is
  in the table. Both readers now need the panel's own colour (the bar's grey) after a line's last letter and its shadow.
- **Recordings that are not read:**
  - `m0-smoke-2026-12-01` has colours a little off from the game's own (the button differs by up to 34), as early recordings
    did.
  - A faded minimap (`m0-kill-2026-12-02`, `own-shop-open`, `map-change-1` to `-4`) is not found.
  - Both give `not_open`, never a wrong map. The faded minimap is filed as a follow-up.
- **Every line is anchored at its start as well as its end** (review round 1).
  - The full title's lines begin 8 or 9 columns after the icon's last dark column (6 or 7 after the reader's `left`), with only
    the panel before them.
  - On the bar, the street begins 7 columns in, and the name 4 columns after the colon. A reading may not begin with a space.
- **The full title's spaces are decided by the table** (review round 1).
  - The reader gives each line's letters and gaps, treating `I` and `l` as one letter since their ink is the same.
  - A title fits when it has the same letters, a gap between words wherever it has a space, and a gap between letters
    everywhere else.
  - This replaced trying every space, which could lose the true reading after 64 tries.
- Plan step 2's `with_capital_i` is not used: every `l` is tried as `I`, and the table decides.
