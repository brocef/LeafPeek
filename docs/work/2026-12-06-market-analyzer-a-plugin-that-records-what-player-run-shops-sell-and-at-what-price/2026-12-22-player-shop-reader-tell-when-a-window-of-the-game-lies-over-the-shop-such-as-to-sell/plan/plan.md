# Plan: LeafPeek knows when the game's window "To sell" is open, and where

Paths are in `rust/` unless they begin with `docs/`, `leafpeek/` or `tests/`. Start from `main` once 0.4.0 is merged. No Python file changes. The near tests run after each step, `cargo dev test` once before the merge.

## 1. The pictures of the window's words

- `leafpeek/builtin/templates/to-sell.png`, beside the other templates, is there already (the trial of the other item uses it). It holds, one below the other, the pieces cut from the PNG pictures of the recordings: the title, "SELL IN A BUNDLE", and the four texts of the two lines. None holds a player's name.
- `reader/src/tables/templates.rs`: its entry, `TO_SELL`.

**Done when** the tests of `reader` pass.

## 2. The reader

- Create `types/src/to_sell.rs`: `ToSell { bundle: Option<bool>, room: (i64, i64) }`. `types/src/lib.rs` and `types/src/readings.rs`: `Value::ToSell`.
- Create `reader/src/to_sell.rs`: the panel `ToSellWindow` and its reader, after the pattern of `change_channel.rs`. `locate` looks for the title, only where it is nowhere for the words beside the box, and answers `not_open` for more than one place and in a browser's pictures. The area is 232 × 142 and may be cut at the right and lower edge.
- `reader/src/lib.rs`, and `reader/src/analysis.rs`: at the end of `ALL`, so that the order of the others stays.
- `dev/tests/repository/private.rs`: the value in the list of values, as one that holds no player's words.
- Tests beside the code, with a window put together from the template on a plain ground: criteria 4 and 5, both states of the box, and two windows in one picture, which gives `not_open`.

**Done when** these tests pass.

## 3. The answer books

- `web/src/proof/`: wherever Rust's answers for `ALL` are compared, take `to_sell` out first. The comparison prints that once, and why.

**Done when** all books are equal (criterion 9).

## 4. The recordings

- Create `reader/tests/to_sell.rs`: it plays the three recordings from the data folder and compares with the picture numbers of criteria 1 and 2. It is skipped, and says so, where the recordings are absent.
- Run the reader once over the other recordings of category shop and inventory (criterion 7), and over the Windows cuts on the Windows PC (criterion 3). Write the counts in the implement round.
- Measure the search in the released program, with the title in sight, covered and absent (criterion 8).

**Done when** the counts and the time are written down. If the Windows pictures differ from the template in any pixel, stop: they need a template of their own, and the spec says otherwise.

## 5. The Market Analyzer

- `leafpeek/plugins/market_analyzer/plugin.yaml`: `to_sell` in `reads`.
- `market/src/analyzer/shop.rs`: `under_window(state, value)`, true while `to_sell` was found in the newest picture, also with the reason `off_screen`, or else by `under_dialog`. `shop` asks it before it asks whose shop it is, and `unnamed` asks it too.
- Create `market/tests/to_sell.rs`: criterion 6, with its three shops.

**Done when** these tests pass and the market's books are equal.

## 6. Documentation Sync

| Document | Change |
|---|---|
| `docs/plugins.md` [Public-Plugin-API] | The table of panels: `to_sell`, its fields, and that it is not read from a browser |
| `docs/design.md` [Design-Decision] | The section on the reader; "The game's "To sell" dialog": what is known now, and that the guess stays for other windows |
| `docs/compatibility.md` [Compatibility] | The window "To sell": the Mac supported, Windows as step 4 finds, a browser not supported |
| `docs/bundled-plugins.md` [Bundled-Plugins] | Nothing stands beside the rows while the window is open |
| `docs/release-notes/upcoming/2026-12-22-player-shop-reader-tell-when-a-window-of-the-game-lies-over-the-shop-such-as-to-sell.md` [User-Visible] | For players: the labels go. For plugin authors: the new value |
| `docs/capabilities/`, `docs/taxonomy/` | As `capabilities.yaml` says |

Looked at, and not touched: `docs/privacy.md` (nothing new is kept or sent), `docs/recordings.md`, `docs/screenshots/`, `README.md`.

**Done when** `tcw validate` passes.

## Verification

For the owner's trial: with the own shop being stocked, drag an item onto it. No label of LeafPeek lies on the window, also when it is moved, and the labels come back when it closes.
