# Plan: read the items, counts and prices in the inventory and in shops

1. **Finding windows anywhere.** `leafpeek/engine/find.py`: every place where a small picture appears exactly. The shop uses it in place of its fixed place.
2. **Pictures and counts.** `leafpeek/builtin/slots.py`: a slot's fingerprint and its count, with the digits in `templates/counts.json`. Done when every count in the recorded tabs is read right. This is the riskiest part.
3. **The table.** `leafpeek/tables/pictures.json`, filled from recordings by `tools/learn_pictures.py`, which reads the names in NPC shops. Items that no shop showed are added by eye from their descriptions.
4. **The inventory.** `leafpeek/builtin/inventory.py`. The shop's rows gain `count` and `id`.
5. **Tests.** Made pictures for the slots and the search; the recordings for criteria 1 to 4.
6. **Examples, documents and records.** `examples/inventory.py`, `examples/shop.py`, README, `docs/design.md` (6.5), `docs/items.md`, and the capabilities.

## Documentation Sync

The project declares no documentation entries. Step 6 is the documentation work.

## Verification

The tests cannot check items that were never recorded. The QA plan does, with the game open.
