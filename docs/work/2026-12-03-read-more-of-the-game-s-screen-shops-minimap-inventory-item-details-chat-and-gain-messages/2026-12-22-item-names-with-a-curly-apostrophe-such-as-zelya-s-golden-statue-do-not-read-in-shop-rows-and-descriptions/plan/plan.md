# Plan

Written on 23 December 2026, after the change was built and merged. It describes what was done (63ad4645), not what was planned before.

## Steps

1. **The letters with the wider apostrophe** (criterion 2). `leafpeek/builtin/gain_messages.py`: `with_curly` and `shop_texts`. The gain messages' own reading does not use them.
2. **Shop rows** (criteria 1 and 3). `leafpeek/builtin/player_shop.py` and `leafpeek/builtin/shop.py` read with `shop_texts`.
3. **Descriptions** (criterion 1). `leafpeek/builtin/descriptions.py`: for the letters of a name only.
4. **Tests.** `tests/test_curly_apostrophe.py`, and the real row `row-zelya-s-golden-statue.png` in `tests/test_windows_fonts.py`.

## Documentation Sync

- `docs/design.md`: where the wider apostrophe is tried, and that gain messages were not measured.
- `docs/release-notes/upcoming/2026-12-22-item-names-with-a-curly-apostrophe-such-as-zelya-s-golden-statue-do-not-read-in-shop-rows-and-descriptions.md`, under "Fixed".

## Verification

- The tests above, and the full tests.
- Still to be had: a picture of a gain of one of the five items.
