# Plan: the world and the channel, read before the game and kept

Work item: `leafpeek.work/2026-12-06-market-analyzer-…/2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-and-keep-them-for-the-session`.
Written 2026-12-25 from `spec/spec.md`.

## Order

| Part | What | Waits for | Merged |
|---|---|---|---|
| A | reading the screen, `server`, the log line | steps 2 and 3 of `2026-12-25-hide-the-overlay-while-the-launcher-…` | by itself, second after that item |
| C | the Market Analyzer uses the world | part A | by itself |
| B | the change-channel window, and `channel` | `tasks/change-channel.yaml` | last; the spec is revised first |

A and C need nothing from the owner. The item stays open until B is done.

## Part A

### 1. The pieces

- **Files:** new `leafpeek/builtin/templates/world-channel.png` (three signs, two names, the box's heading, the 40 labels) and `world-channel-ring.png` (which pixels are the ring); new `leafpeek/builtin/world_channel.py` with the places of each piece in it.
- Cut from `login-channel-2026-12-25`: login's sign 11, the world's sign, Windia and the labels 92, Zenith 78, the character's sign 112, the box 106. The ring is what 98, 103 and picture 5 of `auto-new-level-digit-20261216-130102` have in common.
- Look at them before committing (criterion 10).

### 2. The reader

- **Files:** `leafpeek/builtin/world_channel.py`, new `tests/test_world_channel.py`.
- `read(book) -> Seen`: the screen, the world, whether the box is there, and the ring: a channel, "none" or "cannot tell". `book` is what the first item's `book_at` gives.
- **Proof:** criteria 5 and 9. The made-up grid is built from the pieces on a plain ground.

### 3. Which channel counts, and how long

- **Files:** new `leafpeek/engine/whereabouts.py` (`Whereabouts`, with no clock of its own), new `tests/test_whereabouts.py`.
- It is fed `Seen` or None with the time, the window's number, the reason for no picture and `again`. It holds the candidate and the two kept values.
- **Proof:** criteria 6 and 7, written first, each row of the spec's two tables as one case.

### 4. Into the engine

- **Files:** `leafpeek/engine/loop.py`, `leafpeek/host/host.py` (the view's `values`, the log line), `tests/test_whereabouts.py`, `tests/test_host.py`.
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

- **Files:** `leafpeek/plugins/market_analyzer/store.py` (each `server is ?`), `prices.py` (`_newest_by_shop`, `_lowest_of_shops`, `_paid_in_shops`), `visits.py` (`see`), and new `tests/test_market_worlds.py`.
- First criterion 12: the present tests pass with nothing changed in them. Then criterion 11.
- `Store.sales` gives the world too, which `_paid_in_shops` needs.
- The queries' time is compared before and after on a copy of a large store that a test makes: the index `visits_by_shop` begins with the seller, so it still serves.

### 7. Taking the world

- **Files:** `leafpeek/plugins/market_analyzer/main.py`, `tests/test_market_worlds.py`.
- `server` is taken whether visible or not, as `_player` does (`main.py:123`). It comes last: until here nothing changes for a player.
- **Documentation Sync:** `docs/bundled-plugins.md`, the capability `plugins/market-analyzer` with its gap about the server, and this item's release note.

## Part B, once the recording is there

8. Process `tasks/change-channel/` as `docs/recordings.md` says. Measure how the window, the change and the arrival look, beside the map changes of `map-change-1` to `-4`.
9. Revise the spec, sections 5 and 8, with criteria, and post a new QA plan.
10. Build it, lay `channel` over the snapshot, let the Market Analyzer take it, and delete the task.

If the recording shows that a change of channel cannot be told from a map change, and the window need not be opened for it, `channel` stays unoffered. That is then brought to the owner.

## Verification

What tests cannot show: that the log's channel is the one the player is on, checked by the owner in the game's own window (the QA plan).
