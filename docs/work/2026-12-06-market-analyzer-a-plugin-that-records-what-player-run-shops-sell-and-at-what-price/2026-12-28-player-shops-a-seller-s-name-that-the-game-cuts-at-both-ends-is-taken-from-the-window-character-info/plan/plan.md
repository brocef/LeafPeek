# Plan: a seller's name is taken from the window Character Info

Paths are in `rust/` unless they begin with `docs/`, `tasks/`, `tests/` or `leafpeek/`. No Python file changes. The near tests run after each step, and `cargo dev test` once before the merge, on the Mac and on Windows.

**The order:** the smallest useful change first. Steps 1 to 5 help with cut names, and with names that are covered in the shop alone. Step 6 adds the joined name, and can be left out without harm to the rest.

Every new test is seen to fail first. The **planted faults** of a step are made by hand in the finished code, for a moment, to see that a test fails.

## 1. The gates

`resources/measures-windows.md` has the first measures. The rest comes from the collection tasks `seller-info-windows` and `seller-info-mac`, and from the Windows session. Names and pictures stay on their computer; the answers are numbers and words.

| | Assumed | Checked by | When it is false |
|---|---|---|---|
| 1 | The title, the frame and the letters are the same for every seller | The new shops against the cuts in `tests/fixtures/character-info/` | Other letters: back to the spec. Another title or frame: find it by what is equal in all; if nothing is, back to the spec |
| 2 | The Rust reader's `FONT` reads the name in Character Info on Windows | Step 3, with A and C | Back to the spec |
| 3 | The shop stays in sight while the window opens | The pictures round the click, in the new recording | Condition 1 of the spec can never hold: back to the spec, and no advice goes out |
| 4 | The window may stay when the shop is closed, or close with it | The task's third step | Nothing changes. If it always closes, the line "Close Character Info ..." never comes |
| 5 | A click on SELLER INFO while the window is open may change it, open a second one, or do nothing | The task's third step | Nothing changes: LeafPeek asks to close it first. Two titles in one picture give no name |
| 6 | SELLER INFO stands in every other player's shop | Seen in 9 pictures on the Mac and all on Windows. One with nothing left was never seen | No button, no advice. Only today's line stands there |
| 7 | Under the mouse the button may look different | The task's second step | One look without the mouse is enough. If it stays different after a click, a cut of that look is added |
| 8 | The window looks the same on the Mac | `seller-info-mac` | The Mac stays off (step 7) |
| 9 | A browser's pictures can be read | The browser's pictures of the Windows task | The browser stays off (step 7) |
| 10 | The rule for the weapon's white pixels leaves the letters whole that a person counted in B | Step 2 and 3, on the 6 pictures of B | Fewer: written down, no harm. More, or another letter: back to the spec |
| 11 | Another player's window can be opened while a shop is in sight | Not checked | It is taken as true: the counts of the spec rest on it |

**Also counted there,** for a later decision on case B: how many pixels of letters that are not whole are known in each window, and in which columns.

**Done when** gates 1, 3 and 10 are answered on Windows. No answer is needed for 4 to 7 before the code, since the design holds either way. Until 3 is answered, steps 2 to 4 can be built, but nothing is merged.

## 2. What the shop shows of a name that does not read

- `types/src/player_shop.rs`: three fields of `PlayerShop`.
  - `seller_unread`: `"in_view"`, `"covered"`, or nothing where the name reads.
  - `seller_letters`: the letters that are whole, each with its column. Only where the name does not read.
  - `seller_info`: true where the button is seen and the window behind it can be read from this kind of picture. False where it is not seen.
- Create `reader/src/name_box.rs`: one line of a name as ink, ground and unknown, by the spec's rule for white pixels; its whole letters; and a name drawn centred in a box of any width.
- `reader/src/player_shop.rs`: `seller` gives the new fields through it. The button is compared at column 145, row 63, 80 x 18, with the cut.
- `leafpeek/builtin/templates/player-shop-seller-info.png`: the cut `button-seller-info.png`.
- `telling/src/now.rs`: "Reading now" says whether the name is covered or in plain view.
- `dev/src/newer.rs`: the fields are taken out before the comparison with Python's books.
- `dev/tests/repository/private.rs`, and the file that it names for withheld fields: `seller_letters` is another player's word, so it is in no log and no report.
- Tests in `reader/src/name_box.rs` and `reader/src/player_shop.rs`: criterion 6 for the letters; names cut and covered at each place, in both letter sets; the button in the own shop.

**Planted faults:** take white beside a covered pixel as ink; say `in_view` with one covered pixel.

**Done when** the tests pass and criterion 12 holds.

## 3. The window, and a name that is whole in it

- `leafpeek/builtin/templates/character-info.png`: the title and the four corners, one below the other.
- Create `types/src/character_info.rs`: `CharacterInfo { seller, answer }`. The answer is `"same"`, `"other"`, `"not_enough"` or `"no_shop"`, and `seller` is there only with the first. `types/src/lib.rs`, `types/src/readings.rs`.
- Create `reader/src/character_info.rs`:
  - The panel, `only_when_needed`. It is found by its title, or by two of its corners at their distance (316 x 179) where the title is covered. More than one window: none.
  - The reader finds the shop in the same picture by its coin, reads the name's line (rows 130 to 140, columns 12 to 117), and compares by way 1.
  - One constant says from which pictures it reads: Windows alone. Elsewhere the panel answers `not_open`, and `seller_info` is false.
- `reader/src/player_shop.rs`: `centred` and `may_be_cut` take the box's width, so that the window's line follows the same rules, and a name wider than 106 columns is not read there.
- `reader/src/analysis.rs`, `reader/src/lib.rs`, `host/src/plugins/mod.rs` (`PANELS`), `dev/src/on_and_off.rs`, `dev/src/newer.rs`, `dev/tests/repository/private.rs`, `dev/tests/repository/web.rs`: as `to_sell` has it in each.
- `reader/src/showable.rs`: the whole window with a margin is hidden, over all that is shown.
- Create `reader/tests/character_info.rs`: made windows with made names; criteria 2, 4 (way 1), 13 and 14; the title covered; two windows; the window partly outside the picture. The test with the real recordings is ignored where they are absent.

**Planted faults:** compare the ink and not the ground; count a letter that is partly unknown; ask for 2 letters; hide only the name's line in a report.

**Done when** the tests pass, A and C give their seller on Windows, B gives none, and the window is found in no stored picture that lacks it.

## 4. The shop gets its name

- Create `market/src/analyzer/window_name.rs`: from each new picture, whether the window came while the shop was in sight, whether two pictures in a row gave the same name, the name that holds, and when it is forgotten. All by the spec's rules, none of it stored.
- `market/src/analyzer.rs`, `rows` (line 603): before anything else, the name is put into the shop's value in a copy of the state. `Visits`, the remembered rows and the hovers do not change.
- `leafpeek/plugins/market_analyzer/plugin.yaml`: `character_info` in `reads`.
- Create `market/tests/character_info.rs`, through `proof::evening::Evening`: criteria 1, 7, 8, 9, 10, the visits of 6, and that the records are as if the name had read in the shop.

**Planted faults:** keep the name over one picture without the shop; take it from a window that was open before; take it after one picture; end the visit at the first picture that disagrees; count a picture that was sent again.

**Done when** the tests pass and the books are equal.

## 5. The advice

- `market/src/analyzer/window_name.rs` says which of the five cases it is, and `market/src/analyzer/shop.rs`, `unnamed` (line 298), draws its line under today's.
- `market/src/page/shop.rs` and `market/src/page.rs`: the sentence after "The seller's name is not read, so nothing is recorded."
- Tests in `market/tests/character_info.rs`: criterion 11, every line in its case and in no other, and the line of criterion 5.

**Planted faults:** say the advice at once; say it without SELLER INFO; say "did not help" while the names disagree.

**Done when** the tests pass.

## 6. The joined name

- `reader/src/name_box.rs`: the letters from the end that is in sight up to the last whole one, with their columns.
- `reader/src/character_info.rs`: way 2, after way 1 gave nothing. The joined name is drawn in both boxes.
- Tests in `reader/tests/character_info.rs`: criteria 3, 4 (way 2) and 5; both covers on the same side; a letter whole in neither; two names that fit; the weapon on either side.

**Planted faults:** leave out the check of the width in one of the boxes; ask for 2 letters; take the first of two names that fit.

**Done when** the tests pass, and the 6 pictures of B still give no name.

## 7. The real pictures, and the Mac and the browser

- **Windows:** all pictures of A, B and C and of the new recording through the finished reader: criterion 15. Counts only.
- **The Mac:** switched on only when the captures there show that the title and the frame are equal to the cuts, and both sellers' names read or are refused rightly.
- **A browser:** it needs its own colours for the window's line, as the shop's line has. Switched on only when no picture of the recording gives a wrong name, 9 of 10 pictures that give one in the game's own colours give the same here, and criteria 2 and 3 hold with simulated browser pictures. Otherwise it stays off, and a new item is filed.
- **The time** of one look for the window, beside that of `to_sell`, on both computers. It may take no longer.

**Done when** the counts are in the implement round. One wrong name sends the item back to the spec.

## 8. Documentation Sync

| Document | Change |
|---|---|
| `docs/bundled-plugins.md` [Bundled-Plugins] | "Market Analyzer": what to do where a seller's name does not read, and when it does not help |
| `docs/plugins.md` [Public-Plugin-API] | The table of panels: `character_info`; the three fields of `player_shop` |
| `docs/design.md` [Design-Decision] | 6.5: the window, the two ways, the limit of 3 letters with its counts, and why case B stays unread. 12.5: what is said |
| `docs/privacy.md` [Privacy] | What is read: the name in the window Character Info, kept only as the seller of the shop beside it |
| `docs/compatibility.md` [Compatibility] | The window on Windows, on the Mac and from a browser, as step 7 finds |
| `docs/release-notes/upcoming/2026-12-28-player-shops-a-seller-s-name-that-the-game-cuts-at-both-ends-is-taken-from-the-window-character-info.md` [User-Visible] | Under "New", and one for plugin authors |
| `docs/capabilities/`, `docs/taxonomy/` | As `capabilities.yaml` says |

The two tasks' files are deleted once their results are worked through. Looked at, and not touched: `README.md`, `docs/recordings.md`, `docs/screenshots/`, the official site's pages.

**Done when** `tcw validate` passes.

## Verification

What no test shows, for the owner's trial: whether the click is found from the words alone, whether the advice disturbs in shops that do not matter to the player, and how long the name takes to stand there after the click.
