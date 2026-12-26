# Plan: the world and the channel, read before the game and kept

Work item: `leafpeek.work/2026-12-06-market-analyzer-…/2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-and-keep-them-for-the-session`.
Written 2026-12-25 from `spec/spec.md`, and corrected the same day after its review (`plan/review-round-1.md`).

## Order

| Part | What | Waits for | Merged |
|---|---|---|---|
| A | reading the screen, `server`, the log line | steps 2 and 3 of `2026-12-25-hide-the-overlay-while-the-launcher-…` | by itself, second after that item |
| C | the Market Analyzer uses the world | part A | by itself |
| D | about 8 pictures a second while the channel screen is shown | part A | by itself |
| B | the change-channel window, and `channel` | nothing more: the recording is there, and the spec is revised | last |

A, C and D are merged. The item stays open until B is done. `tasks/change-channel-windows.yaml` checks B at 2560 × 1440; B does not wait for it.

## Part A

### 1. The pieces

- **Files:** new `leafpeek/builtin/templates/world-channel.png` (three signs, two names, the box's heading, the 40 labels) and `world-channel-ring.png` (which pixels are the ring); new `leafpeek/builtin/world_channel.py` with the places of each piece in it.
- Cut from `login-channel-2026-12-25`: login's sign 11, the world's sign, Windia and the labels 92, Zenith 78, the character's sign 112, the box 106. The ring is what 98, 103 and picture 5 of `auto-new-level-digit-20261216-130102` have in common.
- Look at them before committing (criterion 10).

### 2. The reader

- **Files:** `leafpeek/builtin/world_channel.py`, new `tests/test_world_channel.py`.
- `read(book) -> Seen`: the screen, the world, whether the box is there, the ringed channel or None, whether the scroll is there, and whether the channels are proven (spec, section 9: no list of cells without a ring is needed). `book` is what the first item's `book_at` gives.
- **Proof:** criteria 5 and 9. The made-up grid is built from the pieces on a plain ground.

### 3. Which channel counts, and how long

- **Files:** new `leafpeek/engine/whereabouts.py` (`Whereabouts`, with no clock of its own), new `tests/test_whereabouts.py`.
- It is fed `Seen` or None with the time, the window's number, the reason for no picture, `again`, and whether the picture has the places of 1366 × 768 (the first item's `grid_known`; at 2560 × 1440 the book is known, but not yet this reader's places). It holds the candidate and the two kept values.
- **Proof:** criteria 6 and 7, written first, each row of the spec's two tables as one case, and the four that criterion 6 names.

### 4. Into the engine

- **Files:** `leafpeek/engine/loop.py`, `leafpeek/host/host.py` (the view's `values`), `leafpeek/tools/events.py` and the Debugger (they list every event), `tests/test_whereabouts.py`, `tests/test_host.py`. The log line is written by the engine, since the event does not carry the channel.
- `Engine.process` calls the reader only when the first item found the book. It lays `server` over the snapshot, and makes the event with `GameState.make`, after the capture events.
- `channel` is kept inside and not laid over the snapshot. A test says so, and part B turns it round.
- **Proof:** criteria 1 to 4 and 8. Tests on the recordings skip where the data folder lacks them.

### 5. Documentation Sync for part A

| File | What |
|---|---|
| `docs/design.md` | 6.5 the reader; 7.4 what outlives a stint; 7.5 the event; 16.1 that LeafPeek's way is the screen. |
| `docs/plugins.md` | `server` in `state.values`: `visible` is False during play. The event. |
| `docs/displays.md` | `server` in the view's `values`. |
| `docs/compatibility.md` | Rows for the Mac, Windows and a browser: supported at 1366 × 768 on the Mac, else untested. |
| `docs/privacy.md` | The world and channel screen is read, and nothing on the login and character screens but which of them it is. |
| `README.md` | "Using LeafPeek from Python", if it lists the values or events. |
| `docs/release-notes/upcoming/<this item's folder name>.md` | "New", and "For plugin authors". |
| Capabilities and taxonomy | As `capabilities.yaml` names them; the new capability is "Partial" until part B. |

Then `check-rules`, `npm test`, `tests/test_reader_in_browser.py`, and the full suite once on each computer.

## Part C

### 6. One shop's key

- **Files:** `leafpeek/plugins/market_analyzer/store.py`, `visits.py` (`see`, and `ended`, which is kept by seller and server), and new `tests/test_market_worlds.py`.
- One method of the store says which world a visit counts for, from the known worlds of its seller. They are read once and changed with each write, and read again when another program wrote (`pragma data_version`, as `_all` does).
- Each `server is ?` asks by it: `previous`, `earlier`, `sold` and `_visits_of`. `sold` merges its pairs of seller and server first (`store.py:587`), then goes through them (`:606`).
- **Proof:** first criterion 12: the present tests pass with nothing changed in them. Then criteria 11 and 11a.
- The queries' time is compared before and after on a copy of a large store that a test makes: the index `visits_by_shop` begins with the seller, so it still serves.

### 6a. Each world's own prices

- **Files:** `store.py` (`listings`, `checked_listings`, `sold`, `sales`, `own_listings`), `prices.py` (every function that asks them), `main.py` (`values`, `group`, `low`, `own_last`), `page.py` (`checked`, `_own_last` and the calls at `:393`, `:644`), and `tests/test_market_worlds.py`.
- The store's five readings take a `world` and leave out what does not count for it. None leaves out nothing, for the page's list of all visits.
- `prices` hands the world on, and goes by the seller alone as now.
- The kept prices in `main.py` and `page.py` have the world in their keys.
- `leafpeek/tools/price.py` (`:170`) uses the world of the newest visit that has one.
- **Proof:** criteria 11b and 11c. Criterion 12 once more.

### 7. Taking the world

- **Files:** `leafpeek/plugins/market_analyzer/main.py`, `tests/test_market_worlds.py`.
- `server` is taken whether visible or not, as `_player` does (`main.py:123`). It comes last: until here nothing changes for a player.
- **Documentation Sync:** `docs/bundled-plugins.md`, the capability `plugins/market-analyzer` with its gap about the server, and this item's release note, which says that prices are now of one world and that older visits count for both.

## Part D

### 7a. About 8 pictures a second on the channel screen

- **Files:** `leafpeek/engine/inputs.py`, `leafpeek/frames/clips.py` (it hands the call on, as `set_rate`), `leafpeek/engine/loop.py`, and the tests of the inputs and of `Clips`.
- A new method `hurry(rate | None)` of `FrameInput`, which does nothing by default. `LocalCapture` keeps the player's rate (`set_rate`, `inputs.py:111`) and this one apart, and waits by the faster of the two. So a setting changed meanwhile (`host.py:599`) is not lost.
- `Engine.process` calls it when the sign begins or ends to say "Select a world/channel", not at each picture.
- `Clips` keeps 10 seconds of pictures, so twice as many for that time. Measure the memory and the reading's time once.
- **Proof:** criterion 13. Part A's limits in seconds stay as they are.
- **Documentation Sync:** `docs/design.md` 6.5 and the release note.

## Part B

Written 2026-12-25 from the spec's sections 10 to 16. Each step is a commit of its own. Before step 14 a player sees nothing new, but for the log.

### 8. The log's line about an unknown world

- **Files:** `leafpeek/engine/loop.py` (`_place`), `tests/test_whereabouts.py`.
- Today one picture with the cells but no name writes it, and in the owner's login the name was read right after. Now `_place` only remembers that the name was missing, and forgets it once a name is read.
- The line is written when the login, the characters or the game is seen, or the window is gone, and no name was read since the channel screen came. Still once a run.
- **Proof:** criterion 29.

### 9. The window's pieces and its reader

- **Files:** new `leafpeek/builtin/templates/change-channel.png` (the title, "WINDIA" and the foot with "CANCEL"), new `leafpeek/builtin/change_channel.py`, new `tests/test_change_channel.py`.
- A panel and a reader, as the shops have. So the picture halved at 2560 × 1440, the pictures sent in parts and the near colours of a browser come with it. `Finder` looks for the pieces.
- Its value is LeafPeek's own: the world, the current, the chosen and the pointed channel, and the place of the pointed cell. The host always names this panel as needed, as the status bar, and leaves its value out of the view.
- **Proof:** criteria 14, 17, 18, 22 (the reading), 23, 26 and 27.

### 10. Black screens, and the same place

- **Files:** `leafpeek/builtin/change_channel.py` or a small module beside it, and its tests.
- Whether a picture is wholly black, asked only when the status bar is not found. Whether two pictures show the same minimap. Whether the hand points into a cell (`pointer.finds`), asked only for the first picture without the window.
- Measure the minimap's likeness on every pair of maps in the recordings first. If two different maps reach 0.6, raise the limit, and say so in the spec.
- **Proof:** the numbers of the spec's section 10.

### 11. What a black screen does

- **Files:** `leafpeek/engine/whereabouts.py`, `tests/test_whereabouts.py`, `tests/whereabouts_sessions.py`.
- Cases A and B of section 12, tests first: one for each condition. The two limits of part A from section 14, and black pictures at 2560 × 1440.
- `whereabouts_sessions` learns the window, refusals, cancels and portals.
- **Proof:** criteria 19 and 21, and all of part A's.

### 12. Into the engine, still not offered

- **Files:** `leafpeek/engine/loop.py`, `tests/test_whereabouts.py`.
- `_place` gives `Whereabouts` what the window shows. The log says once for each time: `channel 18, from the change-channel window` or `channel 35, chosen there`.
- **Proof:** criteria 15, 16, 20 and 22.

### 13. More pictures while the window is open

- **Files:** `leafpeek/engine/loop.py`, `tests/test_channel_hurry.py`.
- `_hurry` also while the window is in sight, and for 1 second after.
- **Proof:** criterion 13's tests, for the window too.

### 14. `channel` is offered

- **Files:** `leafpeek/engine/loop.py` (`_values`, the event), `leafpeek/host/host.py:414`, `leafpeek/tools/events.py`, `leafpeek/plugins/debugger/main.py`, `tests/test_host.py`.
- The tests that say "channel" is not offered are turned round.
- **Proof:** criterion 24.

### 15. The Market Analyzer

- **Files:** `leafpeek/plugins/market_analyzer/main.py` (`context`, the quiet line), `visits.py` (`see`), `tests/test_market_worlds.py`.
- **Proof:** criterion 25. The present tests pass unchanged, but for those that expect no channel.

### 16. Documentation Sync for part B

| File | What |
|---|---|
| `docs/design.md` | 6.5 the window; 7.4 what a black screen does; 7.5 the event |
| `docs/plugins.md`, `docs/displays.md` | `channel`, and that it is absent for a moment at each change |
| `docs/compatibility.md` | the spec's table in section 16; "Untested" where it says "expected" |
| `docs/privacy.md` | the change-channel window is read |
| `docs/bundled-plugins.md` | "Where", and the quiet line |
| the item's release note | "New", and "For plugin authors" |
| Capabilities | `reading/world-and-channel` with its new gaps, and those `capabilities.yaml` names |

Then `check-rules`, `npm test`, `tests/test_reader_in_browser.py`, and the full suite once on each computer. Delete `tasks/change-channel.yaml`, and sort its recording as `docs/recordings.md` says.

## Verification

What tests cannot show: that the channel offered is the one the player is on, checked by the owner in the game's own window. The QA plan is posted anew with step 16.
