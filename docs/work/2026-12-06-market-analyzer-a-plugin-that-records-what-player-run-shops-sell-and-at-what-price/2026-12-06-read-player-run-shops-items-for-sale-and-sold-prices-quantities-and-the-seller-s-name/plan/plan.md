# Plan

One agent; one change.

1. `items.shown_anywhere` in `leafpeek/tables/items.py`.
2. `leafpeek/builtin/player_shop.py` and `templates/player-shop.png`, registered in `engine/loop.py`'s built-ins.
3. `tests/test_player_shop.py` reading the owner's captures where they are.
4. The capability records above.
