# Plan: learn the bold description letters from Windows pictures, which label themselves

Each step leaves the whole suite passing. The riskiest part (naming the hovered item from a real picture) comes after the
learner it feeds exists and is tested on drawn lines.

## Step 1: the learner, on drawn lines

- **Create** `leafpeek/tools/description_font.py` with the pure parts:
  - `candidates(text: str) -> list[str]`: a whole row name gives itself when `items.known`; a shortened one
    ("Earring Crit. Damage Scr...", or a prefix read up to a cover) gives every table name that starts with its text before
    the "...", in table order.
  - `learn(lines, letters) -> (letters, report)`: `lines` are (name-line ink, candidates). Each line's ink is split into
    words at gaps of 5 or more columns (the survey: spaces 5 to 7, letters 1 to 3), and each word into ink pieces; a
    candidate fits when its words have the same count and each word's pieces group into its letters with every letter
    either already known with the same ink or new (minimap_font `_groupings`' approach, generalised to bold14 glyphs with
    `before`/`after` taken from the gaps seen). A line is taken only when exactly one candidate fits; learning repeats over
    the lines left until nothing changes. Two inks for one letter raises (nothing written). The report lists, per line, the
    name taken or why not: `several fit`, `none fits`, `touching letters` (no grouping of any candidate), `not in the table`.
- **Create** `tests/test_description_font.py`: lines drawn with the shared `bold14` letters (`Font.load("bold14",
  "crossover").draw`) as stand-in truth: learning from an empty start over a set of drawn names gives back exactly those
  letters' ink; a line two candidates fit equally is not taken; two letters drawn touching are reported `touching letters`;
  a letter drawn with a changed pixel in a second line raises; a candidate not in the table is never taken; `candidates`
  for a whole name, a shortened name and an unknown name.
- Done when: the new tests pass (criterion 4).

## Step 2: the line and its item, from a picture

- **Add** to `leafpeek/tools/description_font.py`: `name_line(pixels, font_set) -> (ink, hovered_text) | None` for one
  frame: `analyse` with the descriptions, player-shop, shop and inventory extensions (`font_set` given); the description's
  dot (`descriptions._dot()`, `DOT_AT`) and the exact-white ink of its first line as `_name` cuts it (`NAME`, `GAP`); the
  hovered point (dot x - 9, dot y - 38, at the interface's scale); the player-shop or shop row whose `place` holds it, or the
  inventory slot. The row's text is its reading's name when read; otherwise the row's name line read left to right with
  the row reader's letters up to the first column that is neither ink nor background (`player_shop._only` with an `end`), kept
  when at least 6 letters long. An inventory slot gives its reading's name. Orange (+N) names give None (white only, as the
  spec says).
- **Tests** in `tests/test_description_font.py`, on generated frames (the existing frame builders in tests, such as those of
  tests/test_descriptions.py and tests/test_player_shop.py): a description drawn beside a shop row gives that row's text; a
  row whose end the pointer covers gives its prefix; no dot gives None; an orange name gives None.
- Done when: the tests pass, and a dry `python -c` over the 17 kept pictures (scratch, not committed) names the same items
  as the survey (12 named; 184541 and task 6 without a dot; task 1 and task 2's worn item without a row).

## Step 3: the command

- **Add** `COMMAND`, `_arguments`, `_run` to `leafpeek/tools/description_font.py` like minimap_font's: sources are
  recordings (by name or path, `NAME:FIRST-LAST`), task result folders, report folders and the samples folder (step 5's);
  `--font-set` through `tool_font_set` (refuses without it on Windows); `start` from the set's own bold14 overlay only;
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
- **Create** `tests/fixtures/windows/bold14/` with the name-line crops (1x PNG, the first line only, cut by `name_line`'s
  bounds) of every picture taken, and `names.json` (crop file to name).
- **Create** `tests/test_windows_bold.py`: each crop read through `descriptions._name` (on an area built around it) with the
  windows set gives its name; with the crossover set gives None; `bold14.json` (shared) is unchanged against the commit
  before this item (`git show`), byte for byte.
- Done when: criteria 1, 2, 3 and 5 pass; the whole suite passes on Windows.

## Step 5: samples kept in play

- **Change** `leafpeek/engine/loop.py`: `Engine(..., keep_samples: Path | None = None)`; after the readers and learning, on
  the windows font set only, when `descriptions` is `unreadable` and `description_font.name_line` gives a row text with
  candidates, write `<keep_samples>/bold14/<n>.png` (the line's ink as a 1x black-and-white picture) and `<n>.json`
  (`text`, `candidates`, `time`); skip when a sample with the same candidates exists; stop at 500. Errors are logged, never
  raised (as learning's).
- **Change** `leafpeek/tools/run.py` `_development`: pass `keep_samples=folder / "samples"` (through `Host`, as
  `keep_last_picture` is passed); `leafpeek/host/...` where the engine is built.
- **Tests** in `tests/test_engine.py` (or a new `tests/test_samples.py`): a generated frame with an unread name over a known
  row keeps one sample whose PNG has the line's size; a second frame of it keeps no second; crossover keeps nothing;
  without `keep_samples` nothing; with 500 present, nothing.
- Done when: criterion 6 passes.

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
