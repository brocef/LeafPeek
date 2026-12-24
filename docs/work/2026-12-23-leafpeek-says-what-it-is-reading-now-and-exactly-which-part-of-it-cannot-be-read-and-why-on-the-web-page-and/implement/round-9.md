# Implement round 9: one line of the host for each panel (step 4)

Branch `host-now`, from `main` d7f7f3b8. Not merged.

## What there is now

- **The view's `now`** (`leafpeek/host/now.py`): for each panel in the picture what is read, or which parts do not read, why, and what the player can do. The words are in `leafpeek/reasons.yaml`.
- **The page:** "What is read" on the Overview shows it (`web/library/src/pages/Now.tsx`), beside the status bar's values.
- **The overlay:** one quiet line under the dock, with the most important part that does not read.
- **`explains` in `plugin.yaml`:** what a plugin says itself, so that nothing is said twice.

## Autonomous decisions

1. **Each sentence stands by itself in `now`,** and not one text for each panel as planned. Else a display could not leave out the one that a plugin says.
2. **A sentence comes after a second** over at least two pictures, and goes with the first picture in which it is not true. Until then the panel is only "in the picture".
3. **"Is read" is said only where it is checked:** item details, player shops and the map's name. The other readers do not say which parts fail.
4. **What gives way.** On the overlay the host's line gives way to a plugin's open card. On the page the host's sentences are on the Overview alone, and the plugins' cards there leave theirs out. A plugin's own page keeps its own words.
5. **The host names no plugin.** The Market Analyzer explains the seller, and the item details only in a shop whose seller reads. The Debugger explains item details and the rows of a player's shop. Nobody explains the worn item.
6. **The Overview's cards leave out the whole group,** also while all reads, so that nothing comes and goes there. The Debugger's card there thus has no item details and no player shop; its own page has them.
7. **A covered row and an unknown map** are said on the page without the mark of a fault, and not on the overlay.
8. **The status bar has no sentences.** Its card says already of each value how old it is.
9. **The card stands beside the status bar** and not under the state of the connection, as the plan had it, and not last, as before. It keeps room for a few more lines, so that the cards below stand still.
10. **`examples/web_page.py` did not change.** It uses LeafPeek's own page, which shows `now`.

## Looked at

Five moments, drawn from made-up pictures by a real host with its plugins, on the page and on the overlay. Mended after looking:

- The cards below moved when a sentence took a second line.
- Long text was set to the right, which is hard to read over several lines.
- A row under the item details had the mark of a fault.
- Found on reading the code again: the overlay's line gave way to a plugin whose group the player had hidden, so nobody said it.

## Checked

- **Rules broken one after another** in a copy, 55 of them. Three went unnoticed at first, and got tests. Now a test fails for each.
- **The tests came after the code** in most cases, so for those the broken rules are the proof that they can fail.
- **Time:** at most 0.01 ms for a picture and 0.005 ms for a view; a drawing of the overlay takes 0.01 to 0.03 ms more while the line stands.
- **The browser's own reader** ran with the new files (`tests/test_reader_in_browser.py`, not skipped).
- **Not run:** the full suites, `npm run test:full`, and anything on Windows.

## Open

- **In a narrow browser window** (about 1,000 pixels) a long sentence takes five lines, more than the room kept, and the cards below move once.
- **A text facing the player on Windows:** the overlay's line was drawn with the Mac's letters only.
