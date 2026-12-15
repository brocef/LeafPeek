NPC shop rows (`leafpeek/builtin/shop.py`, `_text`) put back capital I's with `gain_messages.with_capital_i`, which turns a
lowercase l at a word's start into I and gives None for a word of one capital followed only by l's. The NPC shop keeps a
row's name even when the item table lacks it (`_rows`, `items.named`, no ID then), so "Blue One-lined T-Shirt" would be shown
as "Blue One-Iined T-Shirt" with no ID (a wrong name, not a refusal), and "Return Scroll to El Nath", which NPCs sell, would
be left unread. Found while fixing the same defect for player shop rows (item
2026-12-13-with-capital-i-reads-blue-one-lined-t-shirt-...), which left NPC shops out: their fallback when the table has no
reading differs (the name is kept), and the categories come from the chosen tab (`items.in_tab`). Not yet swept: draw every
table name as an NPC shop row in both font sets to count the rows affected. `descriptions._row_text` reads unread NPC rows
through `shop._line`, so it would change with it. A likely fix is `gain_messages.item_name` over the tab's categories.
