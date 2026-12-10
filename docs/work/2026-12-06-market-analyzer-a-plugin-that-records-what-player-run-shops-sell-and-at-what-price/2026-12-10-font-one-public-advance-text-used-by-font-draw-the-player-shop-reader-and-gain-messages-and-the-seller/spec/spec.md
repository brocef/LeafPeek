# Spec: one public `Font.advance`, and the seller refusal log writes its last count

## Capability changes

- `reading/player-shops` (changed): the description says how often the count of refused seller names is logged. It gains
  one clause: a count still waiting is written at the next reading of a shop window a minute or more after the last line.
- `helpers/gain-messages`: no change (its readings stay the same).
- No taxonomy change. `Font.advance` is an internal engine function, not part of the plugin interface (`leafpeek/extend.py`
  does not change).

## Problem

1. **Three copies of one sum.** How far the pen moves for a text in a font (each character's empty columns on its left, its
   ink's width and its empty columns on its right, summed) is worked out in three places:
   - `leafpeek/builtin/player_shop.py:177-180`, `_advance(text)`, over `gain_messages.font()`;
   - `leafpeek/builtin/gain_messages.py:112-113`, `_advance(text)`, the same sum over the same font;
   - inside `Font.draw`, `leafpeek/engine/glyphs.py:52-57`: a space moves the pen by the font's own space glyph's `after`, or
     by `SPACE` (3) when the font has none (line 53); any other character by `before + width + after` (line 57).

   The tests import the readers' private copies: `tests/test_player_shop.py:12` (used at 407, 419, 443, 455) and
   `tests/test_gain_messages.py:6` (used at 29-30, 172-178, 196). If one copy changed and the others did not, the seller's
   centring check (`player_shop.py:206`) and the gain layouts (`gain_messages.py:138-139`, 146, 169, 181, 202) would measure
   text differently from how `draw` draws it.

   The copies agree today. The only font they measure is `gain_messages.font()` (`gain_messages.py:65-71`): the `names`
   font plus a space glyph with `before` 0, no ink columns and `after` `SPACE`. So the readers' sum for a space,
   `0 + 0 + 3`, equals `draw`'s `after` (checked: `font().glyphs[" "]` is `(0, (11, 0), 3)`).

2. **The last refusal count can be lost.** `_Refusals.add` (`player_shop.py:101-108`) counts a seller name refused only by the
   centring or space check, and writes the count to the `leafpeek` log when no line has been written yet or a minute
   (`LOG_EVERY`, line 88) has passed since the last one. It is the only place that writes. So refusals made within a minute
   of a line wait until another refusal comes a minute or more after that line; if none comes, they are never written.

   "When the reader stops" has no meaning in the code today: a `Reader` (`leafpeek/extend.py:78-86`) has only `read`, and
   `Engine.stop` (`leafpeek/engine/loop.py:84-89`) tells no reader or extension that it stops. A reader is only called when
   its panel is found (`leafpeek/engine/analysis.py:39-47`), so `PlayerShopReader.read` (`player_shop.py:274-275`, through
   `read_window`) runs only while a shop window is on screen.

## Goals

1. `Font.advance(text) -> int` in `leafpeek/engine/glyphs.py`: how far the pen moves for the text, defined exactly as `draw`
   moves it today (a space: the font's space glyph's `after`, or `SPACE` without one; any other character: `before + ink
   width + after`). `draw` moves its pen with it, one character at a time.
2. `player_shop._advance` and `gain_messages._advance` are removed; both readers and both test files call
   `font().advance(...)`.
3. No reading changes, checked by sha256 over every frame of the owner's recordings and captures, as the text-start item did.
4. A refusal count still waiting is written at the first reading of a shop window (`read_window`) a minute or more after the
   last line, whether or not that reading refuses a seller. Lines are still at most one a minute, still hold only a count.

## Non-goals

- **No stop hook for readers.** Writing the count "when the reader stops" would need a new `Reader.stop()` (or similar) in
  the plugin interface (`extend.py`), called by `Engine.stop`, plus design and capability text for it: a change to the
  extension API for one diagnostic line. The request offers "or at the next reading after a minute"; this item takes that.
  What it leaves: refusals made in the last minute before LeafPeek stops, or before the last shop window of a session
  closes, are not written. A letter split the rule does not expect refuses every such shop, again and again, so it still
  shows in the log within a minute of the next shop seen. (Open question 1.)
- Other places that look like the sum but are not a text's advance, left as they are:
  - `Font.texts` (`glyphs.py:78-83`) steps one candidate glyph at a time while searching, not over a known text;
  - `Font.read` (`glyphs.py:106`) checks the gap between two neighbours (`after + before`);
  - `shop.py:141` checks one gap (`after + SPACE + before`) between the price and "mesos";
  - `tests/test_minimap.py:59` sums widths of the minimap's own `TitleFont`, which has no `before`/`after`;
  - `draw(...).shape[1]` in `tests/test_minimap.py:147, 169`, which is the drawn width (`draw` trims to the last ink or the
    pen, whichever is further), not the advance.
- No change to `Font.texts`, `Font.read`, how `draw` places ink, or the start column it picks when `start` is None.
- Nothing in `leafpeek/plugins/progression_tracker/`, `leafpeek/plugins/market_analyzer/store.py` or `leafpeek/plugin.py`
  (another item is changing them), and nothing in `leafpeek/extend.py` or `leafpeek/engine/loop.py`.

## Design

### `Font.advance`

```python
def advance(self, text: str) -> int:
    """How far the pen moves for this text: for each character, its empty columns on the left, its ink and its empty
    columns on the right; a space moves it by the font's own space's right, or by 3 columns when the font has none."""
```

It raises `KeyError` for a character the font lacks, as `draw` and both readers' copies do today. In `draw`, both pen steps
(lines 53 and 57) become `pen += self.advance(c)`; where the ink goes (line 56) is unchanged.

For any font, `advance` equals `draw`'s pen movement by construction. For `gain_messages.font()` it equals the readers'
old sums, as shown under Problem 1. For a font whose space glyph had a non-zero `before` or ink, the readers' old sum and
`draw` would have differed; no such font exists (only `gain_messages.font()` adds a space glyph; no template file has one).

### The waiting count

`_Refusals` gets a method that writes the waiting count when it is due, under the lock: if the count is above 0 and either
no line has been written or `LOG_EVERY` has passed since the last, it writes the line with the count, sets the count to 0
and the time of the last line to now; otherwise it does nothing. `add` counts and then calls it (same behaviour as today).
`read_window` calls it once per reading, after reading the seller. A reading with no waiting count writes nothing and does
not move the time of the last line. The log line's wording does not change.

## Acceptance criteria

1. `grep -rn "g.before + g.ink.shape\[1\] + g.after" leafpeek tests` finds exactly one line, in `leafpeek/engine/glyphs.py`
   (inside `advance`); `grep -rn "_advance" leafpeek/builtin tests/test_player_shop.py tests/test_gain_messages.py` finds
   nothing.
2. A test in `tests/test_glyphs.py` checks, on the test fonts there: `advance` of single letters equals `before + width +
   after`; of a text, the sum of its letters; a space in a font without a space glyph is 3; a space in a font with one is
   that glyph's `after`; and for several texts `a`, `b`, `draw(a + b, width=W, start=s)` equals `draw(a, width=W, start=s) |
   draw(b, width=W, start=s + advance(a))`. It fails before the change (there is no `advance`).
3. For every frame of every recording and capture in `~/LeafPeekData/recordings` (6,741 frames at the text-start item's
   review; the count may have grown), the sha256 of `repr` of: `read_window` on each frame where the window is found; and
   `gain_lines` and `gain_unread` from `analyse(pixels, [gain_messages.EXTENSION])`, is the same before (the modules at the
   commit before the change) and after. The script prints counts only, never a title, seller or item name.
4. A test in `tests/test_player_shop.py`, using only generated windows (`_seller_window`) and a fake clock: a refused seller
   at time T writes one line; another refused at T+30 writes nothing; a reading of a window whose seller is read, at T+50,
   writes nothing; one at T+61 writes a second line with the count 1; a further reading at T+200 with nothing waiting writes
   nothing. No line holds the name. It fails before the change (no second line).
5. The existing refusal test (`test_player_shop.py:501-519`) passes unchanged.
6. `.venv/bin/pytest` passes, `.venv/bin/leafpeek check-rules leafpeek/` exits 0, `tcw validate` is clean.
7. `docs/capabilities/reading/player-shops/description.md` says when a waiting count is written.

## Risks

- **Changing `draw` could change every font-based reading.** `draw` is used by every reader that builds pictures of text.
  Criterion 2 ties `draw` to `advance` on the test fonts, criterion 3 compares every reading on every recording, and the
  whole test suite exercises `draw` for every font.
- **The comparison could leak names.** Only hashes and counts are printed; the old modules are taken with `git archive`
  into the scratchpad, never by `git stash` or checking out in the repository.
- **The flush runs on every reading of a shop window**: one lock and one comparison, a few microseconds, while a window is
  on screen.

## Open questions

1. *Add a reader stop hook so the last count is written when LeafPeek stops?* Recommended answer: no, not in this item
   (see Non-goals). If the owner wants it, it is a separate item that changes the extension API and the design.
