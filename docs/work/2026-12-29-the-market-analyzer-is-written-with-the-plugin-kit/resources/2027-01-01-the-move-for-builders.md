# The move: lists for builders

Belongs to [the-move.md](../spec/the-move.md). Looked up on 1 January 2027 at f6a1c19b0. Lines are counted up to the first `#[cfg(test)]`.

## 1. The parts, file by file

All in `rust/market/src/`. A file becomes one of the same name in `plugins/market_analyzer/`.

| Step | Files (lines) | Its questions in the books | Tests in `rust/market/tests/` that get a successor |
|---|---|---|---|
| 3 | `rows` 155, `stocking` 249, `slot_sales` 231, `sold` 269, `pictures` 176, `small` 179, `field` 138, `names` 127, `pairing` 124, `dates` 122, `counts` 118, `ordered` 111, `worlds` 59, `shops` 46, `spot_price` 44, `lib` 41, `stacks` 19, `spot` 5 | `market-visits`: 32 runs `listed`, and the functions (`pieces_sold`, `taken_over`, `same_page`, `dates`, `rows_moved_up`, `news`, `moves`, `compare`, `sold_between`, `full`) | `pages.rs` in part, `spot_price.rs` |
| 4a | `checks` 956, `later` 593, `groups` 194 | 70 runs `checks` | those beside the code |
| 4b | `hovers` 1,010, `under_mouse` 543 | 154 runs `hovers`, 110 `under` | `unread_parts.rs` |
| 5 | `visit` 506, `visits` 714, `looks` 161 | 298 runs `visits` | `unnamed_shop.rs` in part |
| 6 | `store` and `store/` 2,350, `db` 327 | `market-store`: `own_last`, `worlds_of`, `counts`, `previous`, `newest_world`, `values`, `earlier`, `sold`, `checked`, `checked_listings`, `wrote`, `rows` | `refused.rs`, `crashes.rs`, `reading.rs`, `unnamed_store.rs` |
| 7 | `prices` 993, `verdict` 393, `scrolling` 232, `npc` 49 | `market-store`: `money`, `brief`, `mesos`, `percent`, `middle`, `mean`, `bundle_words`, `value_words`, `own_words`, `average_words`, `reachable`, `cost`, `judge` | `npc_price.rs`, `spot_values.rs`, `unnamed_prices.rs` |
| 8 | new, with `store/opening` 406 as the model for old files | `market-store`: 13 `opening` | `opening.rs` |
| 9 | `page` and `page/` 2,035 | `market-store`: 683 `parts`, 217 `search` | `pages.rs` |
| 10a | `analyzer` 819, `analyzer/shop` 695, `labels` 351, `checking` 326, `known` 38 | `market-played` in part | `labels_follow.rs`, `buy_item_recordings.rs` |
| 10b | `to_sell` 325, `analyzer/window_name` 251, `analyzer/to_sell` 139 | `market-played`: the runs "to sell", "dragged" and "character info" | `to_sell*.rs`, `character_info.rs` |

Together 16,218. `proof.rs` and `proof/` (2,176) are not moved.

**Who needs whom,** where the order is not plain:

- `visit` keeps checks, so 5 needs 4a. `hovers` needs no visit, so 4b can go beside 5.
- `checks` and `later` need each other, and so do `rows`, `slot_sales`, `stacks` and `stocking`.
- The store needs `spot_price` and `looks`, so these come before it. `npc` needs `under_mouse`, and so does `page/cells`.
- `prices` asks the store. `scrolling` needs only item tables and prices that are handed in.
- `analyzer` needs the page's types, not its code: `Told`, `Shop`, `ShopRow`, `NoShop`, `Why`, `Advice` and `Action`. They are written before 9, 10a and 10b begin.

**Old files** of a LeafPeek before 0.4.0 can lack tables and columns (`store/opening.rs`, `ADDED`, `REQUIRED`, `UNNAMED`). The Rust version adds them. The new one may not write to the old file, so it reads what is there and takes the rest as not known.

## 2. The core against the kit

"Plugin" means a small function of the plugin's own.

| Used by the Rust version | In the kit |
|---|---|
| `event`, `draw`, panel, page, card, data | `on`, `draw`, `webPanel`, `overview`, `data` |
| A developer's report (`hovers`, its reason codes) | `report`; the core takes it from LeafPeek's own alone. Today it is sent inside `data`; here beside it. `rust/host/src/plugins/drawing.rs:77` takes both |
| Clicks, typing, turned pages | `action`, `page`, the search field |
| Settings and their change | `settings`, `settingsChanged` |
| Groups: what stands beside a row in each choice | `when` |
| A shape follows a row or a description | `follows` with `read_at` |
| "I tell what does not read" | `explains` |
| Values `player_shop`, `descriptions`, `to_sell`, `dragged_item`, `character_info` | typed in `values.ts` |
| World, channel, map, `whereabouts_changed` | there, and `helpers.whereabouts` |
| Areas, scale, text size | `state.areas`, `state.scale`, `state.text_size` |
| `picture_time`, `new_picture_time`, `looked_at` | there; `helpers.lookedAt` |
| Shop remembered from picture to picture, places, covered rows | `RememberedShop`, `ShopSlots`, `slotOf`, `covered`, `shopWindow` |
| Points of a hovering mouse | `hoveredPoints` |
| Same name, letters that look alike | `sameName`, `compareLetters` |
| Items by name and number, several of one name, NPC price | `items` with `named`, `allNamed`, `byId`, `several`, `npcPrice` |
| Equipment, scrolls for it, equal pieces, kinds | `equipment` with `of`, `byId`, `scrollsFor`, `sameBuild`, `shared`, `kindOfType` |
| All equipment, all names | tests alone: they read the tables themselves |
| Numbers and prices in words | `format`; `money` and `brief` are the plugin's |
| Colours and tones | `look` |
| How much a part of the page counts | `room` |
| Limits of a drawing, largest price, earliest and latest time | `limits` |
| Time, date, zone | `clock` |
| SQLite: ask, change, a whole, saved | `database` |
| Rename, list, delete files | `files` |
| Log | `log` |
| A database while no game is shared | `without_game` in the manifest, for LeafPeek's own alone |
| Overwriting what is deleted | **missing:** one line in `rust/kit-store` |
| A book with a database | **missing:** `web/plugin-kit/src/book.ts` refuses it today |
| A book of single questions | **missing** |
| Waiting for another program's lock, `data_version`, hurrying | falls away: a database has one owner |
| `round_ties_even`, exact sums and means, `repr` of a number | plugin. The mean needs whole numbers without a limit (`BigInt`) |
| Order of texts by bytes | plugin: JavaScript orders by other units, which differ for rare letters |
| Trimming, folding and counting letters as Rust does | plugin |
| Whole numbers apart from fractions | plugin, where a text shows it |

**Statements** have to fit the kit's database: each `max()` and `coalesce()` gets a name with `as`; no `pragma data_version`, no `temp_store`, no `begin immediate`; no answer above 16 MB; no whole number above 2^53; a text that may be broken is asked as `hex()`.

## 3. What in Rust uses the plugin

| Where | What for | What becomes of it |
|---|---|---|
| `rust/web/src/plugins.rs`, `rust/leafpeek/src/own_plugins.rs` | runs it | 12: among those with the kit. `KEEP_DATA` stays |
| `web/library/src/reader/plugins/own.ts` | names the built files | 12: one more |
| `rust/leafpeek/src/price.rs`, `rust/leafpeek/tests/old_folder.rs`, `rust/dev/src/commands_book.rs` | `leafpeek price` | 12: goes, with the command's part in its book's comparison. The book keeps its lines |
| `rust/dev/src/evenings.rs`, `together.rs`, `visits.rs`, `market_store.rs`, `npc_prices.rs`, `otherwise.rs` and its list, `rust/web/src/proof/market.rs` | compare the old books | 13: go. Parts of `newer.rs` that other books need stay |
| `rust/dev/src/played/`, with `market/`, `playing.rs`, `mod.rs` | writes and compares `market-played`, and evenings by chance. No other plugin has a book there any more | 13: goes, after the last evenings by chance. What another book still uses of it stays |
| `rust/dev/src/hidden.rs` | the scene of this plugin in `hidden.jsonl.gz` | 12: as with the Debugger, its drawing comes from a book that `npm test` holds |
| `rust/dev/src/plugin_program.rs`, `on_and_off.rs` | the plugin as a program; what it reads | 12: gone for the first; the second reads the new manifest |
| `rust/dev/src/replay_live/counted.rs` | counts visits, rows and sales | 12: reads `market.sqlite3` |
| `rust/dev/src/making/readme/` | invented records and pictures | see the item `2027-01-01-the-readme-s-pictures-…` |
| `rust/dev/tests/pace.rs`, `pictures_between.rs` and its `made.rs` | labels between two looks | 12: played with the built file, or a small plugin that follows a row |
| `rust/leafpeek/tests/`: `closing`, `run`, `with_node`, `names`, `names_in_logs` | need some plugin | 12: with Node, or a small plugin |
| `rust/web/src/page.rs`, `development.rs`, `shut_in/tests*` | the same in the page | 12 |
| `rust/kit-store/tests/statements.rs`, `rust/host/tests/` | only its name or an old file of it | stay |
| `tests/browser/`, `tests/reader_page/`, `official-web-app/test/`, `web/library/test/` | the plugin in the page | 12: go on, with the new file's name beside the old one |
| `tests/data/market-page.json`, `overview-cards.json` (`rust/dev/tests/repository/shared.rs`) | drawings for tests of the page | stay |
| `rust/books/faults-market.md` | 119 faults that the books do not notice though they could be seen | read before the faults of each step are chosen |

## 4. What was tried

In a scratch folder, not in the repository. `stocking.rs`, with what it needs of `rows.rs`, in TypeScript, played against `market-visits.jsonl.gz` with Node 24 on a Mac:

- 32 runs, 987 steps, none different in rows, pages, page, ends, between, known or certain.
- **Eight faults were planted by hand, and five noticed.** Not noticed: `<` in place of `<=` where two counts are compared, a limit of 2 in place of 1, and a condition on `twice` left out. Whether anything could notice them was not looked into.
- **The mean of 702 questions:** the plain sum gave another number in 140, for example 237457522.67502785 in place of 237457522.67502788. With exact whole numbers none differed.
- `market-store` has one line with `Infinity`, which `JSON.parse` refuses, and six with whole numbers above 2^53. `market` has one of those.
