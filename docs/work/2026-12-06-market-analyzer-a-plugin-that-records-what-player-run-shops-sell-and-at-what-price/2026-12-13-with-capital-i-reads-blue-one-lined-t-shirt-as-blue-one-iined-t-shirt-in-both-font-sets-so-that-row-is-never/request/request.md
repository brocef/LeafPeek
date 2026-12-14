A player shop row whose item is "Blue One-lined T-Shirt" is never read. The row reader (`leafpeek/builtin/player_shop.py`)
puts back capital I's with `gain_messages.with_capital_i`, which turns a lowercase l at the start of a word into I. The game
draws "lined" with a lowercase l, so the name becomes "Blue One-Iined T-Shirt", which the item table does not have, and the
row is None. This happens with both font sets ("crossover" and "windows").

It is a refusal, not a wrong value: the row is left unread, never read as another item. It is older than the shop-rows item
(2026-12-13-player-shop-rows-...), which did not change it; found in that item's review.

Gain messages already solve the same problem with `gain_messages.item_name`, which tries each l both ways against the item
table (item 2026-12-07-read-item-names-whose-words-start-with-a-lowercase-l-...). A likely fix is for shop rows to look the
name up the same way, taking care with shortened names ending in "...", which `items.shown_anywhere` matches as a beginning.
