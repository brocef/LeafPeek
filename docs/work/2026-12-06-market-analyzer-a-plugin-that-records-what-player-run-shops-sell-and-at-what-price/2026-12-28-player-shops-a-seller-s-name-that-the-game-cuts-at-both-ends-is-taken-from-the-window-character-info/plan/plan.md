# Plan: a seller's name is taken from the window Character Info

Paths are in `rust/` unless they begin with `docs/`, `tasks/`, `tests/` or `leafpeek/`. No Python file that runs in play changes; a list of names (`leafpeek/host/plugins.py`) and two tests do (corrected while building). The near tests run after each step, and `cargo dev test` once before the merge, on the Mac and on Windows.

**Built after its neighbour,** `2026-12-28-market-analyzer-a-shop-whose-seller-cannot-be-read-still-gives-its-prices-to-the-market-values` (branch `next-unread-seller`). That is an order of building, since both change the same files, and no blocker by content.

| Where they touch | The neighbour | This item |
|---|---|---|
| `reader/src/player_shop.rs`, `types/src/player_shop.rs` | The button "BUY ITEM", field `buy_item` | The button SELLER INFO and what is seen of the name, three fields |
| `market/src/analyzer.rs`: `step`, `rows`, `completed` | Feeds the looks; an older value without its field | Puts the name into the value before `step`, so before the looks too; an older value without the three fields |
| `market/src/analyzer/shop.rs`: `unnamed`, `SELLER_NOT_READ`; `market/src/page/shop.rs`, `market/src/page.rs` | The sentence "prices kept without it" | One more line below it, whichever sentence stands there |
| `market/src/look.rs` | A look ends when a seller comes | A name in doubt is no seller: its rows go into a look, never into the visit |
| `dev/src/newer.rs`, and the documents of step 7 | Its field and its texts | The same places once more |

The line numbers below are from before the neighbour.

Every new test is seen to fail first. The **planted faults** of a step are made by hand in the finished code, for a moment, to see that a test fails.

## 1. The gates

`resources/measures-windows.md` has the first measures. The rest comes from the collection tasks `seller-info-windows` and `seller-info-mac`, and from the Windows session. Names and pictures stay on their computer; the answers are numbers and words.

| | Assumed | Checked by | When it is false |
|---|---|---|---|
| 1 | The title, the frame and the letters are the same for every seller | The new shops against the cuts in `tests/fixtures/character-info/` | Other letters: back to the spec. Another title or frame: find it by what is equal in all; if nothing is, back to the spec |
| 2 | The Rust reader's `FONT` reads the name in Character Info on Windows | At the end of step 3, with A and C | Back to the spec |
| 3 | The shop stays in sight while the window opens | The pictures round the click, in the new recording | Condition 1 of the spec can never hold: back to the spec, and no advice goes out |
| 4 | The window may stay when the shop is closed, or close with it | The task's second step | Nothing changes. If it always closes, the line "Close Character Info ..." never comes |
| 5 | A click on SELLER INFO while the window is open may change it, open a second one, or do nothing | The task's second step, and the click in the next shop | Nothing changes: LeafPeek asks to close it first. Two titles in one picture give no name |
| 6 | SELLER INFO stands in every other player's shop | Seen in 489 pictures on the Mac and all on Windows. One with nothing left was never seen | No button, no advice. Only today's line stands there |
| 7 | Under the mouse the button may look different | The task's first step | One look without the mouse is enough. If it stays different after a click, a cut of that look is added |
| 8 | The window looks the same on the Mac | `seller-info-mac`. **Answered on 30 December 2026: it does,** but for its letters (`resources/measures-mac.md`), so the Mac is on | The Mac stays off (step 6) |
| 9 | A browser's pictures can be read | A collection task of its own, added once the window works on Windows | The browser stays off (step 6) |
| 10 | The rule for the weapon's white pixels leaves the letters whole that a person counted in B | At the end of step 3, on the 6 pictures of B | Fewer: written down, no harm. More, or another letter: back to the spec |
| 11 | Another player's window can be opened while a shop is in sight | Not checked | It is taken as true: the counts of the spec rest on it |
| 12 | Character Info that is open and covered in part shows its title, a corner, or its left or right edge | Step 3: made pictures with each part covered, and every picture of the recording from the click until the window is closed | A state in which it is open and shows none of them, other than wholly hidden: back to the spec, since condition 1 rests on it |

**Also counted there,** for a later decision on case B: how many pixels of letters that are not whole are known in each window, and in which columns.

**Done when** gates 1 and 3 are answered on Windows. Gates 2, 10 and 12 need the reader and are answered at the end of step 3. No answer is needed for 4 to 7 before the code, since the design holds either way. Until 3 is answered, steps 2 to 4 can be built, but nothing is merged.

## 2. What the shop shows of a name that does not read

- `types/src/player_shop.rs`: three fields of `PlayerShop`.
  - `seller_unread`: `"in_view"`, `"covered"`, or nothing where the name reads.
  - `seller_letters`: the letters that are whole, each with its column. A letter seen in part is not among them. Only where the name does not read.
  - `seller_info`: true where the button is seen and the window behind it can be read from this kind of picture. False where it is not seen.
- Create `reader/src/name_box.rs`: one line of a name as ink, ground and unknown, by the spec's rule for white pixels; its whole letters; a name drawn centred in a box of any width; and whether whole letters disagree with a name, with I and l taken as one.
- `reader/src/player_shop.rs`: `seller` gives the new fields through it. The button is compared at column 142, row 60, 80 x 18, with the cut.
- `leafpeek/builtin/templates/player-shop-seller-info.png`: the cut `button-seller-info.png`.
- `telling/src/now.rs`: "Reading now" says whether the name is covered or in plain view.
- `dev/src/newer.rs`: the fields are taken out before the comparison with Python's books.
- `dev/tests/repository/private.rs`, and the file that it names for withheld fields: `seller_letters` is another player's word, so it is in no log and no report.
- Tests in `reader/src/name_box.rs` and `reader/src/player_shop.rs`: criterion 5 for the letters; names cut and covered at each place, in both letter sets; the button in the own shop; criterion 8 for the marks.

**The hidden coin.** A reader sees one picture alone, so it has to be told where the shop was.

- `reader/src/panels.rs`: `Context` gets `shop_was`, the shop's corner in the picture before, or nothing.
- `engine/src/engine.rs`: hands it in with each picture. It stays while the answer is `coin_hidden`, and goes with any other answer that has no shop.
- `reader/src/player_shop.rs`, `locate`: where the coin is not found, SELLER INFO and the two arrows are compared at their places from that corner, and nowhere else, so no search is added. If one stands there, the reason is `coin_hidden` in place of `not_open`. The values stay without a shop, as today.
- `dev/src/newer.rs`, `NOT_FOUND`: `coin_hidden` counts as `not_open` where Python's books say that.

**Planted faults:** take white beside a covered pixel as ink; count a letter seen in part as whole; say `in_view` with one covered pixel; say `coin_hidden` for an arrow at another place.

**Done when** the tests pass and criterion 16 holds.

## 3. The window, and a name that is whole in it

- `leafpeek/builtin/templates/character-info.png`: the title, the four corners, and the left and right edge, one below the other. Not the top and the bottom edge, which other windows have too.
- Create `types/src/character_info.rs`: `CharacterInfo { seller, answer }`. The answer is `"same"`, `"other"`, `"not_enough"` or `"in_part"` (corrected while building: no `"no_shop"`, since the window is looked for beside a shop alone, so that other pictures take no longer), and `seller` is there only with the first. `types/src/lib.rs`, `types/src/readings.rs`.
- Create `reader/src/character_info.rs`:
  - The panel, `only_when_needed`. It is found by two of its corners at their distance (316 x 179), or by one corner with the title in its top 30 rows. (Corrected while building: where the title stands in the window was measured nowhere, so the title alone gives `"in_part"`.) Any other part of one, and more than one window, gives `"in_part"`: it is there, and nothing is read. Only a picture with no part at all is one without the window. (Corrected while building: of single corners only the lower right one counts. The pixels outside the round frame are what lies behind the window, so they are not compared, and without them the other three stand in 142, 106 and 33 of 600 pictures without it.)
  - The reader finds the shop in the same picture by its coin, reads the name's line (rows 130 to 140, columns 12 to 117), and compares by the spec's rule.
  - One constant says from which pictures it reads: Windows alone. Elsewhere the panel answers `not_open`, and `seller_info` is false.
- `reader/src/player_shop.rs`: `centred` and `may_be_cut` take the box's width, so that the window's line follows the same rules, and a name wider than 106 columns is not read there.
- `reader/src/analysis.rs`, `reader/src/lib.rs`, `host/src/plugins/mod.rs` (`PANELS`), `dev/src/on_and_off.rs`, `dev/src/newer.rs`, `dev/tests/repository/private.rs`, `dev/tests/repository/web.rs`: as `to_sell` has it in each.
- `reader/src/showable.rs`: the whole window with a margin is hidden, over all that is shown.
- Create `reader/tests/character_info.rs`: made windows with made names; criteria 2, 3, 4, 17 and 18; each part of the window alone in sight, two windows, and a window partly outside the picture, which all say that it is there. The test with the real recordings is ignored where they are absent.

**Planted faults:** compare the ink and not the ground; ask for 2 letters; take two windows for none; take the lone lower right corner for none; hide only the name's line in a report.

**Done when** the tests pass, A and C give their seller on Windows, B gives none, and the window or a part of it is found in no stored picture that lacks it. Gates 2, 10 and 12 are answered then. If one is false, nothing further is built.

## 4. The shop gets its name

- Create `market/src/analyzer/window_name.rs`: from each new picture, whether the window came while the shop was in sight, whether two pictures in a row gave the same name, the name that holds, whether it is in doubt, and when it is forgotten. All by the spec's rules, none of it stored.
- `market/src/analyzer.rs`, `rows` (line 603): before anything else, the name is put into the shop's value in a copy of the state. `Visits`, the remembered rows and the hovers do not change.
- **The refusal.** `window_name.rs` also says when the whole letters in sight disagree with a name. Everything that gives a shop's seller asks it:
  - `Analyzer::seller` (`market/src/analyzer/shop.rs:574`): it does not fall back on the open visit's seller then, also where that name was read in the shop itself.
  - `likely_world` (`market/src/analyzer.rs:471`): nor does the world come from that visit while its name is in doubt.
  - `shop` (`market/src/analyzer/shop.rs:198`): the page of the shop before is not kept.
  - `step` (`market/src/analyzer.rs:398`): it gets a value without a seller, so no row reaches the visit.
- `leafpeek/plugins/market_analyzer/plugin.yaml`: `character_info` in `reads`.
- Create `market/tests/character_info.rs`, through `proof::evening::Evening`: criteria 1, 6 to 12 and 15, the visits of 5, and that the records are as if the name had read in the shop.

**Planted faults:** keep the name over one picture without the shop; take it from a window that was open before; take it after one picture; end the visit at the first picture that disagrees; count a picture that was sent again; let the name come back with the letter still covered; give a visit the rows that were read in doubt; leave the fallback on the open visit as it is; forget the name when only the coin is hidden.

**Done when** the tests pass and the books are equal.

## 5. The advice

- `market/src/analyzer/window_name.rs` says which of the five cases it is, and `market/src/analyzer/shop.rs`, `unnamed` (line 298), draws its line under today's.
- `market/src/page/shop.rs` and `market/src/page.rs`: the sentence after "The seller's name is not read, so nothing is recorded."
- Tests in `market/tests/character_info.rs`: criteria 13 and 14, every line in its case and in no other, and the line of criterion 4.

**Planted faults:** say the advice at once; count the 2 seconds from when the shop came in sight; say it without SELLER INFO; say "did not help" while the names disagree.

**Done when** the tests pass.

## 6. The real pictures, and the Mac and the browser

- **Windows:** all pictures of A, B and C and of the new recording through the finished reader: criterion 19. Counts only.
- **The Mac:** switched on only when the captures there show that the title and the frame are equal to the cuts, and both sellers' names read or are refused rightly. They come from the task `seller-info-mac`.
- **A browser:** first a collection task for its pictures, which nobody is asked for before. It needs its own colours for the window's line, as the shop's line has. Switched on only when no picture of the recording gives a wrong name, 9 of 10 pictures that give one in the game's own colours give the same here, and criterion 2 holds with simulated browser pictures. Otherwise it stays off, and a new item is filed.
- **The time** of one look for the window, beside that of `to_sell`, on both computers. It may take no longer.

**Done when** the counts are in the implement round. One wrong name sends the item back to the spec.

## 7. Documentation Sync

| Document | Change |
|---|---|
| `docs/bundled-plugins.md` [Bundled-Plugins] | "Market Analyzer": what to do where a seller's name does not read, and when it does not help |
| `docs/plugins.md` [Public-Plugin-API] | The table of panels: `character_info`; the three fields of `player_shop` |
| `docs/design.md` [Design-Decision] | 6.5: the window, the limit of 3 letters with its counts, what counts as closed, when a name is in doubt, and why case B stays unread and a joined name was struck. 12.5: what is said |
| `docs/privacy.md` [Privacy] | What is read: the name in the window Character Info, kept only as the seller of the shop beside it |
| `docs/compatibility.md` [Compatibility] | The window on Windows, on the Mac and from a browser, as step 6 finds |
| `docs/release-notes/upcoming/2026-12-28-player-shops-a-seller-s-name-that-the-game-cuts-at-both-ends-is-taken-from-the-window-character-info.md` [User-Visible] | Under "New", and one for plugin authors |
| `docs/capabilities/`, `docs/taxonomy/` | As `capabilities.yaml` says |

The two tasks' files are deleted once their results are worked through. Looked at, and not touched: `README.md`, `docs/recordings.md`, `docs/screenshots/`, the official site's pages.

**Done when** `tcw validate` passes.

## Verification

What no test shows, for the owner's trial: whether the click is found from the words alone, whether the advice disturbs in shops that do not matter to the player, and how long the name takes to stand there after the click.
