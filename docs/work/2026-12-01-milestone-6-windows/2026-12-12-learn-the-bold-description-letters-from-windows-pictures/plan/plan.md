# Plan: learn the bold description letters from Windows pictures, which label themselves

Each step leaves the whole suite passing. The riskiest part (naming the hovered item from a real picture) comes after the
learner it feeds exists and is tested on drawn lines.

## Step 1: the learner, on drawn lines

- **Create** `leafpeek/tools/description_font.py` with the pure parts:
  - `candidates(text: str) -> list[str]`: a whole row name gives itself when `items.known`; a shortened one
    ("Earring Crit. Damage Scr...") gives every table name that starts with its text before
    the "...", in table order.
  - `learn(lines, letters) -> (letters, report)`: `lines` are (name-line ink, candidates). Each candidate cuts the line's ink
    pieces at its own spaces (minimap_font's `_words`), and each word into ink pieces; a
    candidate fits when its words have the same count and each word's pieces group into its letters with every letter
    either already known with the same ink or new (minimap_font `_groupings`' approach). Spacing: each pair of neighbours
    gives `after[a] + before[b] = gap`; each word gap gives `after[a] + S + before[b] = gap`, with the space's width
    S an unknown of the same system (so word gaps also link groups). The learner solves the whole system together (one
    free offset per group of letters it links, fixed by `before = 0` for the group's first letter), and reports any pair
    seen with two gaps or a system with no solution (naming the pictures and the letter or pair). A new letter's ink is taken only when two lines with different names agree. A
    line is taken only when exactly one candidate fits; learning repeats over
    the lines left until nothing changes. Two inks for one letter raises (nothing written). The report lists, per line, the
    name taken or why not: `several fit`, `none fits`, `touching letters` (no grouping of any candidate), `not in the table`.
- **Create** `tests/test_description_font.py`: lines drawn with the shared `bold14` inks but spacing unlike the Mac's
  (each letter given its own `before`/`after`, a space of 5), including words whose neighbouring letters are linked only
  through a space (S must come out the same), as stand-in truth: learning from an empty start over a set of
  drawn names, then reading the same names back with the learned letters, gives the names (letters are compared by ink,
  spacing by reading, since a group's offset is free); a pair drawn with two different gaps in two lines writes nothing; a line two candidates fit equally is not taken; two letters drawn touching are reported `touching letters`;
  a letter drawn with a changed pixel in a second line raises; a candidate not in the table is never taken; `candidates`
  for a whole name, a shortened name and an unknown name.
- Done when: the new tests pass (criterion 4).

## Step 2: the line and its item, from a picture

- **Add** to `leafpeek/builtin/descriptions.py` (so the engine can use it without importing a tool): `name_line(pixels,
  readings, areas) -> (ink, hovered_text) | None` for one frame, from readings and areas already made (the tool makes them
  with `analyse` and the descriptions, player-shop, shop and inventory extensions); the description's
  dot (`descriptions._dot()`, `DOT_AT`) and the exact-white ink of its first line as `_name` cuts it (`NAME`, `GAP`); the
  hovered point (dot x - 9, dot y - 38, at the interface's scale); the player-shop or shop row whose `place` holds it, or the
  inventory slot; rows are placed by `NAME_TOP`, `PITCH` and `ROW_PLACE` (player_shop.py:66-68), since a covered row has
  no reading. The row's text is its reading's name when read, or its name line when that line reads as a whole name or a
  name ending in "..." (the row reader's own rule, `_row_line`, player_shop.py:244-266); a line the pointer or box covers
  gives nothing (no prefix: half a letter can read as another). An inventory slot gives its reading's name. Orange (+N)
  names give None (white only, as the spec says). A box touching the frame's edge gives None; with two dots, only the
  hovered item's dot is used (`_line_left`, descriptions.py:199-216).
- **Tests** in `tests/test_descriptions.py`, on generated frames (the existing frame builders in tests, such as those of
  tests/test_descriptions.py and tests/test_player_shop.py): a description drawn beside a shop row gives that row's text; a
  "..." row gives its text; a row whose name the pointer covers gives None; no dot gives None; an orange name gives None;
  a box touching the frame's edge gives None. The box's edge: from the dot, its right edge is where the box's background
  colour ends along its top line, and its bottom where it ends down its left side; touching is within 2 pixels of the
  frame's (or game area's) right or bottom edge, which is where the game pushes a box.
- Done when: the tests pass, and a dry `python -c` over the 17 kept pictures (scratch, not committed) names the same items
  as the survey, less any it named from a covered row's prefix (recount and write it in the round; 184541 and task 6 without a dot; task 1 and task 2's worn item without a row).

## Step 3: the command

- **Add** `COMMAND`, `_arguments`, `_run` to `leafpeek/tools/description_font.py` like minimap_font's: sources are
  recordings (by name or path, `NAME:FIRST-LAST`), task result folders, report folders and the samples folder (step 5's);
  `--font-set` through `tool_font_set` (refuses without it on Windows); each run starts empty and always reads `tests/fixtures/windows/bold14/` too, so the spacing is solved from every line
  each time; a run that takes no line writes nothing;
  `--dry-run`; writes with `write_letters("bold14", font_set, ..., left_out_missing=True)`. Prints the letters (count, new
  ones), and one line per picture: the name taken, or the reason.
- **Change** `leafpeek/cli.py`: register `description_font.COMMAND` beside `minimap_font`.
- **Tests**: refusal without `--font-set` when `platform.here()` is windows (monkeypatched); `--dry-run` writes nothing; a
  run over drawn sources writes an overlay to a patched `TEMPLATES` folder that lists the shared letters not learned as left
  out.
- Done when: the tests pass (criteria 1's refusal, 2's left-out letters).

## Step 4: learn from the kept pictures

- Run on the Windows PC: `.venv\Scripts\leafpeek description-font --font-set windows --dry-run` over the 17 kept pictures
  (recordings report-item-20261213-184020, -184209, -184227, -184236, -184311, -184541, -184550; tasks
  win-fonts-descriptions-1 to -10), check each named item by eye against the picture, then without `--dry-run`.
- **Create** `leafpeek/builtin/templates/windows/bold14.json` (written by the tool).
- **Create** `tests/fixtures/windows/bold14/` with the name lines' exact-white ink (1x PNG of two colours, the first line
  only, cut by `name_line`'s bounds) of every picture taken, and `names.json` (crop file to name).
- **Create** `tests/test_windows_bold.py`: each crop read through `descriptions._name` (on an area built around it) with the
  windows set gives its name; with the crossover set gives None; the shared `bold14.json`'s SHA-256 equals the one stored in
  the test (taken before this item); every glyph in the windows overlay is 13 rows high.
- **Change** `leafpeek/builtin/descriptions.py`: `_bold` keeps the width of a `" "` the font has, rebuilding it as
  `Glyph(np.zeros((h, 0), bool), 0, font.glyphs[" "].after)` (Font.parse makes an empty float64 array of it, and
  `float & bool` raises in Font.texts), else 3 or 4 as today; and the tool
  writes the learned space as a `" "` letter; on the windows set `_name` takes a name only when `items.known` holds.
- **Tests**: each fixture holds two values only; on the windows set a line drawn with one wrong letter gives
  `unreadable`, and `Learner.complete` on it records no new item; crossover reads as before.
- Count again how many table names the learned letters and pairs can read (the spec's 2,460 counted any gap), and write
  the number in the implement round.
- Done when: criteria 1, 2, 3 and 5 pass; the whole suite passes on Windows.

## Step 5: samples kept in play

- **Change** `leafpeek/engine/loop.py`: `Engine(..., keep_samples: Path | None = None)`; after the readers and learning, on
  the windows font set only, when `descriptions` is `unreadable` and `descriptions.name_line` (from this pass's readings
  and areas) gives a row text with
  candidates, write `<keep_samples>/bold14/<n>.png` (the line's ink as a 1x black-and-white picture) and `<n>.json`
  (`text`, `candidates`, `time`); skip when a sample with the same candidates and the same ink (hash) exists; stop at 500. Errors are logged, never
  raised (as learning's).
- **Change** `leafpeek/host/host.py` (77-78): build the engine with `keep_samples=self.folder / "samples"` when there is a
  collector, as `keep_last_picture` is decided there; `run.py` needs no change.
- **Tests** in `tests/test_engine.py` (or a new `tests/test_samples.py`): a generated frame with an unread name over a known
  row keeps one sample whose PNG has the line's size; a second frame of it keeps no second; crossover keeps nothing;
  without `keep_samples` nothing; with 500 present, nothing.
- Done when: criterion 6 passes.
- Accepted deviation (at review): `name_line` runs on the engine's thread for every frame whose description
  is `unreadable` on the windows set, not only for new lines (it must, to know whether a line is new). It took about 1.5 to
  7 ms a frame on the owner's pictures (measured on the Windows PC); only the writing went to a thread of its own. Samples are
  kept only when the frame before showed the same line over the same row's text, and never from a browser's pictures.

## Documentation Sync (one block, after step 5)

CLAUDE.md declares no Documentation Sync section; the entries that fire are the project's usual ones:
- `docs/design.md`: section 9's "windows overlays so far" adds `bold14`; "The tools that learn letters" adds
  `description-font`; section 6.5's descriptions bullet says how Windows reads names; the engine's `keep_samples`.
- `docs/recordings.md`: `samples/bold14/` in the data folder, and that an agent runs `description-font` over it after the
  owner plays.
- `README.md`: the command list beside `minimap-font`.
- Capabilities (`tcw capabilities`): new `tools/description-font`; changed `reading/item-descriptions` and
  `tools/development-reports`, as `capabilities.yaml` declares.
- `tcw validate`; `leafpeek check-rules leafpeek/`.

## Verification (what tests cannot check)

- Criterion 7, by the owner's use on Windows (qa by use): hovering a scroll whose letters are learned shows its name in the
  Debugger. The Mac reads descriptions as before (its whole suite).
- After the owner's next play in development mode, `samples/bold14/` holds only name-line pictures (checked by eye), and a
  second tool run learns more letters from them.
