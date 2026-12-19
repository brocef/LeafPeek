# Implement, round 1

Branch `player-shop-browser`, worktree `.claude/worktrees/player-shop-browser`. Merging is left to whoever moves the item on, after the Windows session's comparison.

## What was done

1. **The tests' pictures can be sent as Chrome on Windows sends them** (`tests/chrome_like.py`, `system="windows"`). The Mac's way stays the default.
2. **A picture that the share sends again confirms nothing in the Market Analyzer.** The engine's state has `new_picture_time`, the host passes it on, and plugins use `State.looked_at(name)`. `engine/state.py` is not
   changed, and `read_at` still moves for a repeated picture. The verdict on a hovered item follows the same rule.
3. **The reader** (`leafpeek/builtin/player_shop.py`, `colours.restored`), as the spec designs it.
4. **The command** `tools/measure_browser_player_shops.py`: reads a folder and, with `--against`, compares it with own captures. It never writes a seller, a title or a character's name.

## Results

| Check | Result |
|---|---|
| 495 real pictures from Chrome on Windows (criterion 1) | 1,700 rows, 468 titles, 470 sellers and 124 bars read; each row is the one checked by eye or against an exact capture; none wrong |
| Rows left unread there, 793 | said to be covered: 763; not known: 30 |
| The player's own shop there | 161 pictures own, 309 another's, 25 not known |
| Own capture, 838 different recorded windows with both sets of letters (criterion 8) | all 1,676 readings the same before and after |
| Own capture's time for one window, before and after | median 14.3 ms before, 14.2 after (1,050 readings each, taken twice) |
| A browser's picture at 2560 × 1440, status bar alone and with player shops | median 7.4 ms and 34.7 ms (40 pictures). LeafPeek and other programs were running (load about 5) |
| The related test files | 2,293 passed, 82 skipped. After origin/main was merged in, the shop, Market Analyzer and engine tests again: 1,229 passed, 79 skipped; own capture still the same. After a second merge, with the last own price: the Market Analyzer, plugin, look and browser shop tests, 817 passed, 33 skipped |

## Broken on purpose

Each limit and rule was broken by itself, 23 in all, and each time a test failed. At first seven breaks went unnoticed. Five were gaps in the tests, closed by four stricter tests: the NPC shop's real
coin, a name that is still an item when cut short (two breaks), the host's message, and a shop's first picture. One showed an argument to be needless, which was removed. One was a fault of the script that did the breaking: it let
Python reuse compiled files. So every break was done again without them.

## While the character's name is not known

A shop is marked neither as the player's own nor as another's (`own` is None). The overlay calls it by its seller's name and shows price labels. Its rows are kept and count toward the market price like any
shop's, as the player's own do anyway; no row is judged against its own shop's prices. Nothing in that rule was changed. Two things differ from a known own shop: its rows are kept from a single picture, and the last own price (new on main) does not
take its prices, since that uses only visits marked as the player's own.

## What the plan or spec got wrong

- **The tier's limits were too tight.** The spec said at most 30 pixels off and the next 15 more, from real pictures that were all lined up. A column off, the right tier is up to 54 off and the next at least 73
  more. They are 72 and 40 now.
- **The drawn coin needs its surroundings.** The template is the coin's left part, and a browser mixes neighbours' colours. `tests/fixtures/player-shop-coin.png` and `npc-shop-coin.png` are the two coins in
  their boxes, cut from the owner's recordings; nothing else is on them.
- Two recorded rows right beside the pointer's hand are left unread at starts that are off. The test names them.

## Not checked

- A real share that starts a row or a column off, and a real player's shop from Chrome on a Mac.
- The 428 pairs on the Windows computer:
  `python tools/measure_browser_player_shops.py SHARED --against EXACT --out readings.jsonl`, with `--names` and `--replace` where a capture has another name than its picture.
- The full test suite, which the orchestrator runs.

## Records changed

`docs/design.md`, `docs/plugins.md`, `docs/compatibility.md`, the release note, and the capabilities `reading/player-shops` and `plugins/market-analyzer`. `README.md` does not say what is read from a browser.
