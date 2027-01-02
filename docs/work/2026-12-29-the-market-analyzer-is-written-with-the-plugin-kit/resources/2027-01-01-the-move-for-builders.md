# The move: lists for builders

Belongs to [the-move.md](../spec/the-move.md). Looked up on 1 January 2027 at f6a1c19b0, and the kit's database at cabf2afeb (`kit-database-4`). Lines are counted up to the first `#[cfg(test)]`.

## 1. The parts, file by file

All in `rust/market/src/`. A file becomes one of the same name in `plugins/market_analyzer/`.

| Step | Files (lines) | Its questions in the books | Tests in `rust/market/tests/` that get a successor |
|---|---|---|---|
| 3 | `rows` 155, `stocking` 249, `slot_sales` 231, `sold` 269, `pictures` 176, `small` 179, `field` 138, `names` 127, `pairing` 124, `dates` 122, `counts` 118, `ordered` 111, `worlds` 59, `shops` 46, `spot_price` 44, `lib` 41, `stacks` 19, `spot` 5 | `market-visits`: 32 runs `listed`, and the functions `pieces_sold`, `dates`, `rows_moved_up`, `news`, `sold_between` | `pages.rs` in part, `spot_price.rs` |
| 4a | `checks` 956, `later` 593, `groups` 194 | 70 runs `checks`, and the functions `same_page`, `moves`, `taken_over`, `full` | those beside the code |
| 4b | `hovers` 1,010, `under_mouse` 543 | 154 runs `hovers`, 110 `under` | `unread_parts.rs` |
| 5 | `visit` 506, `visits` 714, `looks` 161 | 298 runs `visits`, and the function `compare` | `unnamed_shop.rs` in part |
| 6 | `store` and `store/` 2,350, `db` 327 | `market-store`: `own_last`, `worlds_of`, `counts`, `previous`, `newest_world`, `values`, `earlier`, `sold`, `checked`, `checked_listings`, `wrote`, `rows` | `refused.rs`, `crashes.rs`, `reading.rs`, `unnamed_store.rs` |
| 7 | `prices` 993, `verdict` 393, `scrolling` 232, `npc` 49 | `market-store`: `money`, `brief`, `mesos`, `percent`, `middle`, `mean`, `bundle_words`, `value_words`, `own_words`, `average_words`, `reachable`, `cost`, `judge` | `npc_price.rs`, `spot_values.rs`, `unnamed_prices.rs` |
| 8 | new, with `store/opening` 406 as the model for old files | `market-store`: 13 `opening` | `opening.rs` |
| 9 | `page` and `page/` 2,035 | `market-store`: 683 `parts`, 217 `search` | `pages.rs` |
| 10a | `analyzer` 819, `analyzer/shop` 695, `labels` 351, `checking` 326, `known` 38 | `market-played`: the runs that need neither window of 10b; panel and drawings alone | `labels_follow.rs`, `buy_item_recordings.rs` |
| 10b | `to_sell` 325, `analyzer/window_name` 251, `analyzer/to_sell` 139 | `market-played`: all runs, above all "to sell" (9), "dragged" (5) and "character info" (6); panel and drawings alone | `to_sell*.rs`, `character_info.rs` |

Together 16,218.

**What plays the books of single parts.** A line of `market-visits` or `market-store` names a part and what it is given. In Rust `proof.rs` (1,024 lines), `proof/store.rs` (673) and `proof/evening.rs` (249) turn that into calls, and the answers into the book's form. Its counterpart lies in `plugins/test/`, as the Tracker has one for its bag (`plugins/test/progression-tracker-bag.test.ts`), and is no part of the kit. Step 1 writes the reading of lines and the comparison. Each step adds the questions in its row above. `together.rs`, `watched.rs` and `folder.rs` have no counterpart.

**10a and 10b** compare the panel and the drawings of whole evenings by a test of their own, since the kit's `playBook` compares whole answers. `analyzer` calls `window_name` and `to_sell` at the head of each drawing, so 10a has a stand-in for both that knows nothing, and 10b puts the real ones there.

**Who needs whom,** where the order is not plain:

- `visit` keeps checks, so 5 needs 4a. `hovers` needs no visit, so 4b can go beside 5.
- `checks` and `later` need each other, and so do `rows`, `slot_sales`, `stacks` and `stocking`.
- The store needs `spot_price` and `looks`, so these come before it. `npc` needs `under_mouse`, and so does `page/cells`.
- `prices` asks the store. `scrolling` needs only item tables and prices that are handed in.
- `analyzer` needs the page's types (`Told`, `Shop`, `ShopRow`, `NoShop`, `Why`, `Advice`, `Action`), and the page itself for three things: it makes one in `open`, keeps the world and whether it is assumed in it (`know_world`), and takes its log. The types, and world and assumption as a thing of their own, are written before 9, 10a and 10b begin. 10a and 10b get a page that does nothing. The real one comes in 11.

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
| A book of single questions | not the kit's: `plugins/test/` |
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
| `rust/leafpeek/src/price.rs`, `rust/dev/src/commands_book.rs` | `leafpeek price` | 12: goes, with the command's part in its book's comparison. The book keeps its lines |
| `rust/leafpeek/src/words.rs:181`, `docs/plugins.md:16` and `:19-20`, `docs/for-developers.md:145`, `docs/design.md` (five places), `docs/capabilities/tools/price` | tell of `leafpeek price` | 12: go, or are worded anew |
| `rust/leafpeek/tests/old_folder.rs` | folders of 0.3 and 0.4 open, one with "28 shop visits, 172 listings" | stays, with the new plugin. Only the question for a price in its last test goes |
| `rust/leafpeek/tests/overlay.rs:128`, `:269` | waits until the settings window names this plugin | 12: goes on, with the new one |
| `rust/telling/src/readings_file.rs:15` | the reason codes that a report may have | stays. The new plugin sends the same codes, and a test compares the two lists |
| `rust/dev/src/plugins/books.rs:38` | newer words of its settings | 12: reads the new manifest |
| `rust/approved.toml:16` | the reason for `rusqlite` names this plugin | 13: worded anew, or the package goes if nothing else needs it |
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

## 5. On which data each criterion fails

| | Would be green without proving anything if | So the data are |
|---|---|---|
| 1 | nothing foreign was ever imported | an import from elsewhere, planted once |
| 2 | both clocks show the same, or a part has no book | the new books; for 10a and 10b whole evenings. Each test fails below its number of answers |
| 3 | the faults change nothing | faults that somebody could see: the 119 open ones of `faults-market.md`, order, rounding, `null` beside `undefined`, clocks |
| 4 | no visit is refused, no state left out, no day due | 36 evenings in which the refused shop is opened; 200 with states left out; 60 days of visits at the start |
| 5 | nothing was written | the 242 evenings with visits |
| 6 | no day is due, as in the books; or it is asked at midnight, where a whole day and a part of one are the same | the two stores at noon. The first planted fault changes prices of 7, 14 and 30 days, the second the newest listings. Prices never look into the sums, so those are compared row by row by the first part's criteria 5 to 7 |
| 7 | the files are like those of today | the 13, which lack tables or columns, and a damaged one |
| 8 | no label is drawn, or all rows have one price | rows with different prices; without `follows` the test shows a label at the wrong row |
| 9 | no line stood there before | a year's records, and a look before in which the lines stood |
| 10 | the shop was written just before the end, or the browser stores nothing and nobody says so | a shop open for a minute, with a new row every 5 seconds, ended at many moments |
| 11 | the shop's prices are known already | 100 full shops not seen before |
| 12 | nothing was recorded after the change | visits before and after it; the old file compared byte for byte; the clock 13 and 15 days on |
| 13 | the settings are the defaults | a file in which each differs |
| 14 | there are no records | a store with records, before and after the first picture |
| 15 | – | real names and shops. They are too young to be summed up, so this proves nothing of criterion 6 |
| 16 | – | a search for the plugin's names in `rust/` |
| 17 | the refusal comes when nothing is written, or only the words are looked at | a refusal at the very change or hand-over, with a visit on which a price rests; "over" before and after LeafPeek took the hand-over; the button pressed while the store is full |

## 6. The clocks, and what the books lack

- **The two clocks.** `rust/dev/src/played/playing.rs:127` sets the computer's clock to each state's `time`. In the new books one number for each run is taken from all of LeafPeek's own times (`time`, `read_at`, `picture_time`, `since`), so that they begin near 0. A second number, of whole days, is added to the computer's clock and to the dates of a database that the run begins with, so that they lie after 2001. Rust then answers anew. The kit's helpers refuse a time above 10^9 as one of LeafPeek's. The new books of single parts have both apart as well: of 6,892 steps of `market-visits` with both, 6,875 have them equal.
- **Days that are due** were counted by the first part's section 5 from the dates of visits in the books' rows: none in `market-played`, where one run has a visit older than 40 days, and five runs of `market-store`, where 42 have one.
- **`market-held`:** 34 evenings refuse one seller by a trigger, and six of them open that seller's shop (1, 1002 to 1005, 1010). In TypeScript the test lays such a trigger on the new table. Rust counts it as the visit's own fault, drops the visit and goes on; in the kit it is "refused".
- **Numbers.** One line of `market-store` holds `Infinity`, written as a word in the new book. The seven lines with whole numbers above 2^53 are named in the test.
- **Before `market`, `market-together` and the rest of `market-held` are given up,** step 1 looks at what else they show, such as a shop being stocked or a sale that must not count twice. What no kept book shows is played as an evening with Rust first.
- **Evenings by chance** are made by `write-played market --tries`. Step 1 adds the clocks, the 60 days at the start, states left out, and a new start while a shop is open.
- **Refusals in a test.** The kit's tests can make "full" at a change, by `room`. For the others a stand-in in `plugins/test/` takes the place of what the kit hands over to (`web/plugin-kit/src/databases-in-memory.ts` is the model).
- **After "full" at the hand-over** the kit's own example closes the database and opens it again, to delete rows there. This plugin does not: it would lose the visits that its prices rest on. "Delete market records" closes it, and the failure of that `close()` is no error.
- **After "over"** LeafPeek can have a hand-over that was never confirmed (`#findOut` and `#taken` in `database-saving.ts`). So a waiting visit is looked for by number and start. One that is there is brought up to date, and not added. Each visit with its offers and sales is one `whole`.
- **`saved()`** says that LeafPeek has a change, and not that the browser has stored it. Of that the page tells the player, as today.
- **What the limits measure.** The heaviest question is that for the checked pieces of the most listed equipment, as in the trial. A save for the plugin is the finding and copying of what changed, one for the reader the taking in of it. After step 7 the values of a shop are asked by a small page of its own, since labels and plugin are not there yet. Five runs each means the mean of each run, and then the mean of the five.
