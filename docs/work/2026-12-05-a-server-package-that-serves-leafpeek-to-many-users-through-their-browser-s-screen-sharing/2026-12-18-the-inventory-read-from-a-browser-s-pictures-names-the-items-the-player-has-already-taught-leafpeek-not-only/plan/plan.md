# Plan: learned items are named in the inventory read from a browser's pictures

Each step ends with its tests passing. Decisions and criteria are those of `spec/spec.md`.

## Step 1. A slot says whether it is covered (decision 4; criteria 8, 9)

**`leafpeek/builtin/slots.py`**
- Move here from `leafpeek/engine/learning.py`: the frame's colour (`FRAME`) and the shadow test (`_shadow`, with its `SHADOW`
  limits), as `slots.FRAME` and `slots.shadow`. `learning.py` goes on offering the name `FRAME`, which tests import.
- Give `shadow` its tolerance as an argument: 1.5 by default, as today.

**`leafpeek/builtin/inventory.py`**
- `Slot` gets `covered: bool | None = None`, last, and it counts when two slots are compared. (The game state keeps the older of two
  equal values, so a field left out of the comparison would go stale.)
- `unnamed(window, x, y, over)` returns the `Slot` for a filled slot without a name. `over` is the hand's mask over the window, or
  None. `covered` is True when the mask touches the slot's 32 × 32 pixels. It is False when all the conditions of the spec's decision 4
  hold for the sides that lie inside the window. Otherwise it is None.
- Exact colours for the game's own pictures. For a browser's: within 5 of the frame's colour, black up to 40, shadow tolerance 8.
- `slots._hand_hides` becomes `slots.hand_hides`, since this module uses it too.
- `InventoryReader.read` uses it in place of the empty `Slot()` for every filled slot without a name.

**`leafpeek/engine/learning.py`**: where a learned name is put into a slot (two places), set `covered=None`.

**`leafpeek/plugins/debugger/main.py`**: the row says "covered", "unknown" or "unknown or covered". The colour stays red.

**`examples/inventory.py`**: the same three texts.

**Tests**
- `tests/test_inventory.py`: an unknown picture in plain view gives False; with a pointer form from `templates/pointer-hand` over it,
  True; with a dark box over one side of the frame, None; with black or a shadow on the frame, False; wholly under a black, near-black,
  white, mid-grey or frame-coloured box, None; with a hand's colours inside the frame but no known form, None. Each is run on the exact
  picture and through `through_browser`. A named slot and an empty one give None.
- The generated window is drawn in the real frame's colour, `slots.FRAME`.
- `tests/test_debugger.py`: the three texts. The existing rows without the field keep "unknown or covered".
- `tests/test_learning.py`: a slot given a learned name has `covered` None.

## Step 2. Learned pictures can be read without changing anything (decisions 1, 3; criteria 4, 5, 6)

**`leafpeek/tables/seen.py`**: a class `LearnedPictures(folder)`.
- `refresh()` looks at the time (in nanoseconds), size and file number of `seen.json`, and reads the list again only when they changed.
  It takes them before reading and remembers them only after the list and all its pictures were read, so that a brief error is tried
  again. It uses `_check` for the list's form, and reads only the pictures it does not hold yet.
- It holds the fingerprints, the pictures in one array, and the name of each or None. A fingerprint in LeafPeek's own table takes the
  table's name.
- Left out: pictures whose file LeafPeek ships (`items.shipped`, not `items.has_picture`), pictures that cannot be read, are not 32 × 32
  or do not have the fingerprint in their file name, and pictures where `slots.cooldown_top` finds a band.
- `cooldown_top` always answers None while a browser's picture is being read, so `refresh()` looks for the band by the exact rules
  itself, wherever it is called from. A test holds it.
- A damaged or unreadable list is logged once, and what was read before stays. It has no way to write: no `set_aside`, no `save`.

**`tests/test_items.py`**
- A missing folder; a damaged list, left as it is with the folder's files unchanged and the earlier pictures still used.
- A list changed after the first read; a picture that cannot be read; a picture under a cooldown's band; a shared picture has no name.

## Step 3. Shipped and learned pictures are compared together (decision 3; criteria 3, 4)

**`leafpeek/tables/items.py`**: `nearest(slot, learned=None)` compares the slot with the shipped pictures and those of a
`LearnedPictures`. The limits `OFF`, `SAME` and `GAP` do not change. Without `learned` it answers as today.

**`leafpeek/extend.py`** (`_reading_as`) and **`leafpeek/engine/analysis.py`**: the lines of `analyse` that set and reset "from a browser" and the font
set become one context manager in `extend.py`, used by `analyse` and by step 4. Counts outside `analyse` would otherwise be read
by the rules for exact colours.

**`leafpeek/engine/learning.py`**: a function `name_learned(pixels, readings, areas, learned)` for a browser's inventory. It returns the
readings, changed only in `inventory`. For each filled slot it asks `items.nearest` with the learned pictures:
- the slot's fingerprint is exactly that of the name the reader gave: the slot stays as it is;
- a shipped picture: the slot stays as the reader gave it;
- a learned picture with a name, not under the hand by the rule at `leafpeek/builtin/inventory.py:75-79`: the name, the count read with
  the hand's mask, and the ID within the chosen tab;
- anything else: `inventory.unnamed(...)`, which also removes a name the reader gave.

The rule about the hand moves into a function that `_slot` and this one both use. The hand is searched for at most once a picture, and
only when a slot needs it.

**`tests/test_learning.py`**, with generated pictures sent through `through_browser`:
- a learned item gets its name, count and ID;
- a learned picture without a name, nearer than a shipped one that alone would name the slot, leaves it unnamed;
- a learned picture 5 pixels from a shipped one leaves the slot unnamed;
- a learned copy of "Return Scroll to My Home" under a band does not take its name away;
- a learned item mostly under the hand is not named, and its count is never read short.

## Step 4. The engine, the host and browser-app use it (decisions 1, 2; criteria 5, 6, 7)

**`leafpeek/engine/loop.py`**: `Engine(learned=FOLDER)`, None by default. For a browser's picture with an open inventory, `process` calls
`refresh()` and then `name_learned`, after `analyse`. `readings_seen` stays what the readers read, so a report still lists the added
names under "completed". An error is logged once and never stops the reading, as in `_learn`.

**`leafpeek/host/host.py`**: `Host(learned=FOLDER)`, None by default, given to the engine.

**`leafpeek/tools/browser_app.py`**: `host_for` gives `data_folder / "items"`. Its description and the module's say that this folder is only
read.

**`leafpeek/host/process.py`**: not changed.

**Tests**
- `tests/test_engine.py`: a name saved in the folder while the engine runs is used for the next picture; a failing read does not stop
  the reading.
- `tests/test_browser_share.py`: `host_for` names an item learned in `<data>/items`. Afterwards that folder's files have the same names,
  contents and modification times, and `browser-app/items` holds no picture. The same with a damaged `seen.json`.
- `tests/test_host_process.py`: a host started with `--browser` in `<data>/player` does not use `<data>/items`.

## Step 5. Real slots from Chrome on Windows (criteria 1, 2, 10)

**`tests/fixtures/browser-learned/`** (new): the nine slots of the evidence picture, each cropped with its frame only (68 × 68 pixels); the
seven learned pictures they match, with a `seen.json` of only those; and `crops.json`, saying where each comes from. They show items
and counts, no names of players. Read `~/LeafPeekData` only; write nothing there.

**`tests/test_inventory.py`**: the nine slots, placed in a generated window, read as criterion 1 says, and slots 7, 17, 22 and 23 have
`covered` False.

**`tests/test_browser_recordings.py`** (the owner's data; skipped without it): with the learned folder, Chrome's nine pictures still give
every name and count they give today.

Then, once and by hand, recorded in the implement round: the whole evidence picture with the real learned folder (criteria 1 and 2), and
the time for one picture with and without it (criterion 10), with nothing else running on the Mac.

## Step 6. Documentation Sync

- `docs/items.md` [Item-Pictures]: the sentence on the five items named only from the Mac's own capture is corrected. In "What LeafPeek learns while playing", that `browser-app` reads these pictures and never writes them.
  In "The pictures of items", that shipped and learned pictures are compared together, what a picture without a name does, and that
  pictures under a cooldown are left out.
- `docs/design.md` [Design-Decision]: the "Inventory" and "Learning" paragraphs of the readers' section (from line 797), with the new
  `covered` field, and decisions 1 to 3.
- `docs/compatibility.md` [Compatibility]: line 197 (Inventory from a browser), a note that items learned by `leafpeek run` on the same
  computer are named. Line 209 (learning) stays "Not supported", with a note that learned items are used.
- `docs/displays.md` [Public-Display-API]: the `browser-app` paragraph (line 213), that it reads `<data>/items` and writes only in its
  own folder; and `Host(learned=...)` for a program of one's own, with the warning never to name one player's folder for another.
- `README.md` [Public-Engine-API]: the `inventory` row (line 357), that an unnamed slot says whether it is covered; and
  `Engine(learned=...)` where the engine's arguments are described, if they are.
- `examples/inventory.py` [Public-Engine-API]: done in step 1.
- `docs/plugins.md` [Public-Plugin-API]: a plugin receives the new field. The guide does not list a slot's fields today; add one
  sentence beside the text about covered places (line 128).
- `docs/release-notes/upcoming/2026-12-18-the-inventory-read-from-a-browser-s-pictures-names-the-items-the-player-has-already-taught-leafpeek-not-only.md`
  [User-Visible]: learned items are named in `browser-app`; the Debugger's words; under "For plugin authors", the new field.
- Capability records, with the `capabilities-create` skill: `reading/inventory`, `reading/learned-items` and `tools/overlay`, as the spec's
  "Capability changes" says.
- Evaluated, nothing to change: `README.md` [Public-API] and [Public-CLI-API] (no command or option changes), `examples/web_page.py`,
  `CONTRIBUTING.md`, `AGENTS.md`, `docs/recordings.md`, `docs/game-data.md`.

## Step 7. Checks

`.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (must exit 0), `tcw validate`, and the suite on Windows.

## Verification

What the tests cannot show, and the owner's check does:

- Learned items named in `browser-app` with the real game, on Windows through Chrome.
- `leafpeek run` and `browser-app` running together on the Mac, and an item taught in the first appearing in the second.

## Self-review

Criteria and steps: 1 (5), 2 (5), 3 (3), 4 (2, 3), 5 (2, 4), 6 (2, 4), 7 (4), 8 (1), 9 (1, 7), 10 (5). No step is without a criterion.
Nothing unfinished blocks this item.
