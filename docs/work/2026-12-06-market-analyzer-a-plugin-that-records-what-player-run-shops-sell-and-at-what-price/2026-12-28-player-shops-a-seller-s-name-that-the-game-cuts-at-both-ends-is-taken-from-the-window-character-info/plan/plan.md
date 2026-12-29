# Plan: a seller's name is taken from the window Character Info

Paths are in `rust/` unless they begin with `docs/`, `tasks/` or `leafpeek/`. No Python file changes. Where 0.4.1 has moved a file, the new place counts. The near tests run after each step, and `cargo dev test` once before the merge, on the Mac and on Windows.

This item and `2026-12-28-market-analyzer-a-shop-whose-seller-cannot-be-read-still-gives-its-prices-to-the-market-values` can be built in either order. Both need the field `buy_item` of `PlayerShop` (step 1 of that plan): the first one built adds it.

Every new test is seen to fail first. The **planted faults** of a step are made by hand in the finished code, for a moment, to see that a test fails.

## 1. The window is looked at

### Asked of the Windows session, from the recording `shop-seller-name-20261228`

No name and no picture of one leaves that computer. The answers are numbers, words, and the cuts named below. All places are counted in the interface's own pixels, from the window's upper left corner.

**Measures, for each of the 6 pictures:**

1. What it shows: the shop, the window Character Info, or both, and which lies over the other.
2. The corner of the shop's window, and the corner, width and height of Character Info.
3. Whether Character Info covers any part of the shop's box for the seller's name (13 from the left, 137 from the top, 85 x 11), of its rows, or of its button.
4. The seller's box in the shop: the first and the last column with ink, how many pixels are neither ink nor the box's blue, and what `centred` answers.
5. The name's line in Character Info: its first row and its height, the first and the last column with ink, and the middle between them against the window's middle.
6. Its colours: that of the ink and that behind it, in each row. Are there more than two, that is, are the letters smoothed?
7. Whether `names::FONT` reads the line: yes or no, how many letters, and the advance. If not: which letters differ, by their size only.
8. The name as read there, drawn centred in 85 columns, against the shop's box: how many pixels differ. The answer hoped for is 0.
9. What stands in the 10 rows above and below the line, and whether any part of the character's picture, a guild's sign or a medal can lie over it.

**Cuts, as PNG files, in the game's own colours:**

10. The window's title "Character Info" with 2 pixels round it. It holds no name.
11. The four corners and one strip of each edge of the window, 8 pixels wide.
12. The strip that holds the name, over the window's whole width, with every pixel between the first and the last column with ink made black (0, 0, 0). So the background and the edges are seen and the name is not.
13. The shop's button SELLER INFO, as it is and lit under the mouse, if the pictures have both.

### Asked of the owner, as collection tasks

The six pictures are of one shop. `tasks/seller-info-windows.yaml` and `tasks/seller-info-mac.yaml` ask for what they cannot show: a shop whose name reads, another player's window beside the shop, and the browser's pictures of the same.

- The files' answers stay on the computer where they were recorded. The session there gives the measures 1 to 9 for them.
- The Mac's recording also says whether the window looks the same there.

**Done when** the four assumptions of the spec are each answered. If the title or the letters are not as assumed, or the shop does not stay open, back to the spec.

## 2. What the shop shows of a name that does not read

- `types/src/player_shop.rs`: two fields of `PlayerShop`. `seller_unread`: `"in_view"`, `"covered"`, or nothing where the name reads or the box is not whole in the picture. `seller_in_sight`: two lists of 85 numbers, one for each column, with a bit for each row: which pixels are ink, and which are covered. Only where the name does not read.
- `reader/src/player_shop.rs`, `seller` and `centred`: they give both. `Reasons` gets the part `seller` with its two words.
- `telling/src/now.rs`: "Reading now" says which of the two it is.
- `dev/src/newer.rs`: the fields are taken out before the comparison with Python's books.
- `dev/tests/repository/private.rs`: `seller_in_sight` is a player's word, so that it is in no log and no report.
- Tests in `reader/src/player_shop.rs`: names of 12 wide letters in both letter sets, whole and cut; a cover at each place; a browser's four starts.

**Planted faults:** count a covered pixel as blue; say `in_view` with one covered pixel.

**Done when** the tests pass and no seller in the stored pictures reads otherwise than before.

## 3. The window

- `leafpeek/builtin/templates/character-info.png`: the cut number 10.
- Create `types/src/character_info.rs`: `CharacterInfo { name, in_shop, letters }`: the name with every I as l, or nothing; the two lists of step 2 for the name as the shop draws it; and the first and last column of each letter there. `types/src/lib.rs`, `types/src/readings.rs`.
- Create `reader/src/character_info.rs`: the panel, found by its title and by one corner of the frame, `only_when_needed`, and its reader. The name's line is read like the shop's title: exact colours, or a browser's put into the line's own. Anything over the line leaves the name unread.
- `reader/src/player_shop.rs`: `as_the_shop_draws(name, letters)`, taken out of `may_be_cut`, so that both draw alike.
- `reader/src/analysis.rs`, `reader/src/lib.rs`, `host/src/plugins/mod.rs` (`PANELS`), `dev/src/on_and_off.rs`, `dev/src/newer.rs`, `dev/tests/repository/private.rs`, `web/src/proof/`: as `to_sell` has it in each.
- `reader/src/showable.rs`: the whole window with a margin is hidden, over all that is shown.
- Create `reader/tests/character_info.rs`: made windows with made names, exact and from a browser; part of the title covered; the window partly outside the picture; criteria 9 and 11. The test with the real recordings is ignored where they are absent.

**Planted faults:** find it by the title alone, beside a chat line with the same words; hide only its name's line in a report.

**Done when** the tests pass and the window is found in no stored picture that lacks it.

## 4. The comparison

- Create `helpers/src/shop_seller.rs`: `agrees(in_sight, window) -> Agreement`, with the answers `Same`, `Other` and `TooLittle`, by rules 2 and 3 of the spec. It needs no picture and no letters, so any plugin can use it.
- Tests there: criteria 2, 3 and 4 with random names in both letter sets. The pairs of criterion 3 that differ only out of sight are counted, and the number goes into `docs/design.md`.
- `resources/part_in_sight.py` in this item counted how often two recorded names agree by chance.

**Planted faults:** compare the ink only and not the blue; count a letter that is half covered; ask for 3 letters.

**Done when** none of 10,000 pairs gives a wrong name.

## 5. The shop gets its name

- Create `market/src/shop_name.rs`: it keeps what was in sight of the open shop's name, joined over its pictures while they agree. A picture that does not agree, one without the shop, or another title begins it anew.
- `market/src/analyzer.rs`: the name of the window, once it read alike in two pictures, is asked against the open shop. When it is the same, the name is put into the shop's value from then on, before anything else sees it. So `Visits`, the remembered rows and the hovers need no change.
- The name is written with `with_capital_i`, as the shop's reader does.
- Create `market/tests/character_info.rs`, through `proof::evening::Evening`: criteria 1, 5, 6 and 7, and that `listings` is as if the name had read in the shop from that picture on.

**Planted faults:** keep the name for the next shop with the same title; take it after one picture; keep it over a picture without the shop.

**Done when** the tests pass and the books are equal.

## 6. The advice

- `market/src/analyzer/shop.rs`, `unnamed`: the line of the table. `market/src/page/shop.rs`: the sentence, as a part of its own that names SELLER INFO.
- From a browser it is left out, by one constant, until step 7 says that the window reads there.
- `leafpeek/plugins/market_analyzer/plugin.yaml`: `character_info` in `reads`.
- Tests in `market/tests/character_info.rs`: criterion 8, every line in its case and in no other, and none in the first 2 seconds or in the own shop.

**Planted faults:** say the advice at once; say it without "BUY ITEM".

**Done when** the tests pass.

## 7. The real pictures

- The 6 pictures and the recordings of both tasks through the finished reader, each on its own computer: criterion 12. Counts only.
- The browser's pictures of the same minutes. If every window there gives its name or none, and at least 9 of 10 give it, the constant of step 6 goes.
- The time of one look for the window: beside that of `to_sell`, on both computers.

**Done when** the counts are in the implement round and no wrong name was given. One wrong name sends the item back to the spec.

## 8. Documentation Sync

| Document | Change |
|---|---|
| `docs/bundled-plugins.md` [Bundled-Plugins] | "Market Analyzer": what to do where a seller's name does not read |
| `docs/plugins.md` [Public-Plugin-API] | The table of panels: `character_info`; the two fields of `player_shop`; the helper |
| `docs/design.md` [Design-Decision] | 6.5: the window, the comparison and its counts; a name with something over it is still not worked out from its letters. 12.5: what is said |
| `docs/privacy.md` [Privacy] | What is read: the name in the window Character Info, and that it is kept only as the seller of the shop beside it |
| `docs/compatibility.md` [Compatibility] | The window on the Mac, on Windows and from a browser, as step 7 finds |
| `docs/recordings.md` [Recordings] | Nothing, but the two tasks' files are deleted once their results are worked through |
| `docs/release-notes/upcoming/2026-12-28-player-shops-a-seller-s-name-that-the-game-cuts-at-both-ends-is-taken-from-the-window-character-info.md` [User-Visible] | Under "New", and one for plugin authors |
| `docs/capabilities/`, `docs/taxonomy/` | As `capabilities.yaml` says |

Looked at, and not touched: `README.md`, `docs/screenshots/`, the official site's pages.

**Done when** `tcw validate` passes.

## Verification

What no test shows, for the owner's trial: whether the click is found from the words alone, whether the advice disturbs in shops that do not matter to the player, and how long the name takes to stand there after the click.
