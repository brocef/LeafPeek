# Implement round 1

## What was done

1. Tests first (`tests/test_player_shop_capital_i.py`): criterion 1 (three drawn rows read through `_row` with name, ID,
   category, count and price, both font sets), criterion 2 (the table patched to hold "Blue lnky Hat" and "Blue Inky Hat": the
   line reads None) and criterion 3 (every table name with l or I the names font can draw, shown as the game shortens it:
   never another item, never a loss against the old rule, the three names read). Watched red with `origin/main`'s
   `player_shop.py` and `gain_messages.py` restored: 8 failed, 2 passed (criterion 2's two, which guard behaviour that must not
   change). Criterion 2 then checked against a deliberately broken `item_name` (falling back to the rule's guess when the
   table has both spellings): both font sets fail, so it guards what it should.
2. Code: `gain_messages.item_name(text, category: str | None)` (None = any category). In `player_shop.py`: `_only(...,
   as_read=False)` returns the font's text with `as_read`; `_complete` returns the font's text; `_row_line` reads through
   `_row_text` (the old body, font's text) then `_decided` (a name through `item_name(text, None)`, a price as read). Module
   docstring updated.
3. The one-time sweep (scratch script, not committed), all drawable names (5,100 of 5,139 per font set), uncovered row name
   lines, before = `with_capital_i` then `shown_anywhere`, after = `_row_line` then `shown_anywhere`, truth =
   `shown_anywhere` of the drawn text:
   - The game's shortening only (one line per name): crossover 5,002 read before, 5,005 after; windows 4,988 before, 4,991
     after. Gained 3 in each: "Blue One-lined T-Shirt", "Return Scroll to El Nath", "Orange Hard-Rimmed Gl..." (Orange
     Hard-Rimmed Glasses). Lost 0. Read as another item: 0 before, 0 after.
   - Whole and shortened at every length that fits (82,850 lines crossover, 82,587 windows): read 37,802 -> 38,153 and
     37,548 -> 37,899; gained 351 in each (shortenings ending in a word like "Gl", "Bl", "Cl", "El"); lost 0; read as another
     item 0 before and after.
   The spec reviewer's separate text-level simulation (every name and cut, with and without the four tier icons) also found
   0 wrong and 0 lost.
4. Records: `docs/capabilities/reading/player-shops/description.md` and `tcw-capability.yaml` (gaps: the title and seller
   keep the word-start rule; a game item the table lacks could be read as a table name spelled the other way), and
   `docs/design.md` (Player shop line). `tests/test_player_shop.py`'s docstring of
   `test_a_title_or_row_name_with_capital_i_cannot_decide_stays_unread` reworded (only the title stays unread now).
5. Follow-up filed: `2026-12-14-npc-shop-rows-decide-a-name-s-capital-i-s-by-the-item-table-as-gain-messages-and-player-shop-rows-do`
   (under the "read more of the game's screen" item): NPC shops use the same rule, and there "Blue One-lined T-Shirt" would
   be kept with the wrong name.

## Test results (run just now, on the branch rebased onto origin/main ad4327b)

- Item tests and neighbours (`test_player_shop_capital_i`, `test_player_shop`, `test_shop_covers`, `test_tier_icons`,
  `test_gain_messages`, `test_descriptions*`): 401 passed.
- Full suite: 3204 passed, 46 skipped (18 min 38 s, with other builders running).
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.

## What the plan or spec got wrong

- The first draft of criterion 2 used "Vl Hat", which the old rule refuses anyway, so it could not catch the fault it was
  for (the spec reviewer's finding); changed to "Blue Inky Hat".
- The first draft of the tests drew rows outside the font set being tested, so the windows cases were drawn with the Mac's
  letters; criterion 2's windows case then passed against the broken `item_name`. Drawing now happens inside the font set.
- The plan said to watch red with a WIP commit; it was done by restoring the two files from `origin/main` with copies set
  aside (the plan was corrected).

## Records changed

`leafpeek.capabilities/reading/player-shops` (description and gaps), as `capabilities.yaml` declares. No taxonomy change.

## Rejections answered

None (first round).

## Autonomous decisions

- The request was rewritten into the five request sections from the filed text; no owner was asked.
- NPC shops left to a separate item (different fallback: their rows keep names the table lacks), rather than fixed here.
- A row name counts a spelling as present when `items.known` has it, as gain messages do, not only when `shown_anywhere`
  resolves it (spec review, rejected finding 4): a shared beginning could be the true text.
- The committed sweep covers names holding l or I with the game's one shortening (about 10 s a font set); the every-length
  sweep was run once and its figures recorded here rather than added to the suite.
- The title and seller keep the word-start rule (no table can decide them).
