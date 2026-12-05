# Plan: read NPC shops

1. **Digits and the coin.** `leafpeek/builtin/templates/mesos.json` (ten digits and the comma) and `shop.png` (the coin). Done when the recorded totals can be drawn and read back.
2. **The reader.** `leafpeek/builtin/shop.py`, with `tests/test_shop.py` on made pictures: a row, a selected row, a covered row, an empty row, the mesos, another size. The covered row is the riskiest part.
3. **The recording.** `tests/test_shop_recording.py`, skipped without `sweatbottom-shop`: criteria 1 to 4.
4. **Built in.** `leafpeek/engine/loop.py`. Done when the whole test suite passes and criterion 5 holds.
5. **Example, documents and records.** `examples/shop.py`, `README.md`, `docs/design.md` (6.5), and the capability `reading/shops`.

## Documentation Sync

The project declares no documentation entries. Step 5 is the documentation work.

## Verification

The tests cannot check other shops. The QA plan does, with the game open.
