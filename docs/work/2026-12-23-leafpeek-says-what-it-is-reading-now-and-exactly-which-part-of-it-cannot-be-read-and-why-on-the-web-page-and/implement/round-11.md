# Implement round 11: the last findings on step 4

Branch `now-mends`, after 7877b6ba. Not merged. Each point is a commit of its own.

## What changed

- **The card no longer goes back and forth where pictures come in parts.** An item box of which nothing reads has no area, so parts do not look for it. The engine now says which panels were left open that
  way (`Looked.perhaps`), and the entry stays until a picture looks again.
- **A mark is of a part, and not of a code.** `Explains` sends the facts by which LeafPeek's sentences tell parts apart: the item, the stat, the need and the row. A row about STR no longer silences the
  sentence about STR and DEX, nor one of two rows of a shop that about both.
- **The documents** say what a code alone stands for, and which parts LeafPeek names on the web page but not on the overlay.
- **A stat whose numbers do not add up** is no longer said not to read, on the Market Analyzer's page and in its line.
- **One picture that could not be taken** takes nothing back: the sentences return with the second picture after it.
- **Tests** for the Debugger's marks, row by row, and for the overlay's line over the item details. A condition in `under_mouse.py` that changed nothing is gone.

## Autonomous decisions

1. **The entry from the first picture stays** (dd3322a6), and is kept steady through the parts. To wait for the sentence instead would say "not in the picture" of every such box in a browser, since the
   sentence never holds between two whole pictures.
2. **The facts are sent for LeafPeek's own two readers alone.** The words for other readers name no facts, and hundreds of their parts could make a drawing too large.
3. **While a picture is missing, nothing is said, as before,** and also not with the first picture after it. The plugins draw without parts for that moment, so the overlay's line would show what they
   usually say themselves.

## Open

- **Where pictures come in parts, nobody says why such a box does not read.** Its entry stands without a sentence.
- **Lines of the stats without a name, and covered rows,** are still told by their code: LeafPeek's sentence does not say which they are.

## Checked

- Each new test failed on the code before, or with its rule broken once.
- **Not run:** the full suites, anything on Windows, and a real browser.
