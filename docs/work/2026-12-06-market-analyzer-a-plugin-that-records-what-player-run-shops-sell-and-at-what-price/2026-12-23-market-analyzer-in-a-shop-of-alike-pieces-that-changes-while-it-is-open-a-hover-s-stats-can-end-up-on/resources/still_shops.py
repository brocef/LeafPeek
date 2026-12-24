"""Made-up shops in which nothing changes, looked at and hovered, a row only while the scroll bar is hidden, played through ShopSlots, Checks and follow. No check should
end in them. The reviewer of round 1 made them up; the same numbers give the same shops.

    python still_shops.py TREE SHOPS KINDS

TREE: the folder that holds `leafpeek`. KINDS: how many different items a shop draws its rows from (1: all alike; 0: no two alike)."""
import random
import sys
from collections import Counter

tree, shops, kinds = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
sys.path.insert(0, tree)

import leafpeek  # noqa: E402

assert leafpeek.__file__.startswith(tree), leafpeek.__file__
from leafpeek.helpers.shop_slots import ShopSlots  # noqa: E402
from leafpeek.plugins.market_analyzer.checks import Check, Checks  # noqa: E402
from leafpeek.plugins.market_analyzer.later import follow  # noqa: E402
from leafpeek.plugins.market_analyzer.visits import row_of  # noqa: E402

total = Counter()
for seed in range(shops):
    rng, slots, checks, page = random.Random(seed), ShopSlots(), Checks(), 0
    pieces = []
    for number in range(1, rng.choice([2, 3, 5, 6, 7, 9, 12, 13, 16, 20]) + 1):
        pieces.append([number, rng.randrange(kinds) if kinds else number, False])
    for piece in pieces:
        piece[2] = rng.random() < 0.2
    pages = -(-len(pieces) // 6)
    for now in range(rng.randint(4, 12)):
        if pages > 1 and rng.random() < 0.25:
            page = max(0, min(pages - 1, page + rng.choice([-1, 1])))
        view, hidden = pieces[6 * page:6 * page + 6], rng.random() < 0.35
        dark = {k for k in range(len(view)) if rng.random() < 0.12}
        rows = [None if k in dark else {"name": f"Hat {what}", "id": None, "category": "Equip", "count": int(not sold), "per_bundle": 1, "price": 5, "sold": sold}
                for k, (_, what, sold) in enumerate(view)]
        bar = (None, None, None) if hidden else (page == 0, page == pages - 1, 0 if pages == 1 else round(186 * page / (pages - 1)))
        slots.take({"seller": "S", "title": "T", "rows": rows, "first_row_visible": bar[0], "last_row_visible": bar[1], "scroll_position": bar[2]})
        read = [row_of(row) for row in rows]
        checks.see(read, slots.pages == 1, [slots.spot(k) for k in range(len(read))], float(now), slots.page if slots.read else None, slots.pages, slots.number)
        follow(checks, float(now))
        if (seen := [k for k, row in enumerate(read) if row]) and rng.random() < 0.4 and hidden:
            k = rng.choice(seen)
            checks.add(Check(read[k].name, None, 5, 1, (("DEX", view[k][0], 0),), 0, None, None, None, now + 0.1, read[k].sold, spot=slots.spot(k)))
            follow(checks, float(now))
        for k, row in enumerate(read):
            if row:
                held = checks.held(row, slots.spot(k))
                total["rows with their own check"] += held is not None and held.stats[0][1] == view[k][0]
                total["rows with another's"] += held is not None and held.stats[0][1] != view[k][0]
    ended = sum(check.ended is not None for check in checks)
    total["checks"] += len(list(checks))
    total["checks ended"] += ended
    total["shops with one that ended"] += ended > 0
print(dict(total))
