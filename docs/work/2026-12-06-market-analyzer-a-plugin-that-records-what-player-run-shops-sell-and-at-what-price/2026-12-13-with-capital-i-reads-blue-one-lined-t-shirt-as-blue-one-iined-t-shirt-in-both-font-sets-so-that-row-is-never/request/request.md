# Player shop rows: names whose l's the capital-I rule gets wrong are never read

Filed from the shop-rows item's review (2026-12-13). Rewritten into the request stage's five sections in an autonomous run
(2026-12-14): no owner was asked, so what the filing does not say is marked as an assumption.

## What and why

A player shop row whose item is "Blue One-lined T-Shirt" is never read. The row reader (`leafpeek/builtin/player_shop.py`)
puts back capital I's with `gain_messages.with_capital_i`, which turns a lowercase l at the start of a word into I. The game
draws "lined" with a lowercase l, so the name becomes "Blue One-Iined T-Shirt", which the item table does not have, and the
row is None. This happens with both font sets ("crossover" and "windows").

It is a refusal, not a wrong value: the row is left unread, never read as another item. It is older than the shop-rows item
(2026-12-13-player-shop-rows-...), which did not change it; found in that item's review.

Gain messages already solve the same problem with `gain_messages.item_name`, which tries each l both ways against the item
table (item 2026-12-07-read-item-names-whose-words-start-with-a-lowercase-l-...). A likely fix is for shop rows to look the
name up the same way, taking care with shortened names ending in "...", which `items.shown_anywhere` matches as a beginning.

The orchestrator's brief (2026-12-14) adds: sweep every item name in the table through both font sets, as drawn rows, whole
and shortened at every length the game uses, report how many rows change from unread to read, and confirm that none reads as
another item.

## Product changes

The Market Analyzer, and any plugin reading player shops, gets rows whose item name has an l the capital-I rule turns into
an I wrongly ("Blue One-lined T-Shirt"), or a capital I the rule cannot decide ("Return Scroll to El Nath"), instead of
leaving them unread. Nothing that reads today should read differently.

## Out of scope

- The shop's title and the seller's name: they are not item names, so no table can decide their I's.
- NPC shops (`leafpeek/builtin/shop.py`), which use the same rule (assumption, checked in spec: a separate item).
- Refreshing the item table (`leafpeek/tables/items.json`): another builder is about to do it.

## Constraints

- Never a wrong name: a name the table could read two ways stays unread.
- Keep working what landed today in this area: the last-dot fix (`player_shop._row_line` / `_complete`) and the scroll-icon
  change (`items.shown_anywhere(shown, icon=None)` and the tier icons).
- Do not edit `leafpeek/tables/items.json`.

## References

- `leafpeek/builtin/gain_messages.py` `item_name`: the lookup that already solves this for gain messages.
- Item 2026-12-07-read-item-names-whose-words-start-with-a-lowercase-l-such-as-blue-one-lined-t-shirt-in-gain-messages: that fix.
- `leafpeek/tables/items.py` `shown_anywhere`, `known`: how shop rows and shortened names are looked up.
- Items 2026-12-14-player-shop-rows-a-shortened-name-whose-last-dot-touches-... and 2026-12-14-name-a-shop-row-whose-shortened-name-could-be-several-scrolls-by-its-icon-...: today's changes to keep working.
