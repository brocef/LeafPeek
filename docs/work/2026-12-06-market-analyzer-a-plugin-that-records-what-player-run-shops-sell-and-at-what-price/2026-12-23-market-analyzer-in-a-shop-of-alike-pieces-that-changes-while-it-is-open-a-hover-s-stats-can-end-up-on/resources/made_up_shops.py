"""Made-up shops that change while they are open, played through ShopSlots, Checks and follow. Every piece has a number that nobody sees; its stats are
that number. After each picture each row in sight with a check is right (the check is this very piece's) or wrong.

    python made_up_shops.py TREE SHOPS KINDS [--first SEED] [--misread P] [--show N] [--cause WORDS] [--out FILE]

TREE: the folder that holds `leafpeek`. KINDS: how many different items a shop draws its rows from (1: all alike; 0: no two alike). `--show`: the wrong ones with the
fewest pictures, only those whose cause has these WORDS. `--out` keeps, for every shop, what each row said."""
import argparse
import json
import random
import sys
from collections import Counter

parser = argparse.ArgumentParser()
parser.add_argument("tree"), parser.add_argument("shops", type=int), parser.add_argument("kinds", type=int)
parser.add_argument("--misread", type=float, default=0.0), parser.add_argument("--show", type=int, default=0), parser.add_argument("--out"), parser.add_argument("--first", type=int, default=0)
parser.add_argument("--cause", default="")
options = parser.parse_args()
sys.path.insert(0, options.tree)

import leafpeek  # noqa: E402

assert leafpeek.__file__.startswith(options.tree), leafpeek.__file__
from leafpeek.builtin.player_shop import SCROLL_END  # noqa: E402
from leafpeek.helpers.shop_slots import ShopSlots  # noqa: E402
from leafpeek.plugins.market_analyzer.checks import Check, Checks  # noqa: E402
from leafpeek.plugins.market_analyzer.later import follow  # noqa: E402
from leafpeek.plugins.market_analyzer.visits import Row  # noqa: E402

PAGE = 6


class World:
    def __init__(self, rng, kinds):
        self.rng, self.kinds, self.next = rng, kinds, 1
        self.list = [self.piece() for _ in range(rng.choice([2, 3, 5, 6, 7, 9, 12, 13, 16, 20]))]
        self.page, self.log = 0, []

    def piece(self):
        number, self.next = self.next, self.next + 1
        return [number, self.rng.randrange(self.kinds) if self.kinds else number, False]  # its number, its kind, whether it sold

    @property
    def pages(self):
        return max(1, -(-len(self.list) // PAGE))

    def change(self):
        """One thing a seller or a buyer does."""
        what = self.rng.choice(["sell", "sell", "take out", "take out sold", "put up", "take out and put up"])
        if what == "sell" and (left := [p for p in self.list if not p[2]]):
            one = self.rng.choice(left)
            one[2] = True
            self.log.append(f"slot {self.list.index(one) + 1} sells")
        if what.startswith("take out") and len(self.list) > 1:
            pool = [p for p in self.list if p[2]] if what == "take out sold" else self.list
            if pool:
                one = self.rng.choice(pool)
                self.log.append(f"slot {self.list.index(one) + 1} taken out")
                self.list.remove(one)
        if what.endswith("put up") and len(self.list) < 24:
            self.list.append(self.piece())
            self.log.append(f"slot {len(self.list)} put up")
        self.page = min(self.page, self.pages - 1)

    def value(self, hidden, unread, misread):
        rows = []
        for k, (number, what, sold) in enumerate(self.list[PAGE * self.page:PAGE * (self.page + 1)]):
            sold = sold or k in misread
            rows.append(None if k in unread else {"name": f"Hat {what}", "id": None, "category": "Equip", "count": int(not sold), "per_bundle": 1, "price": 5, "sold": sold})
        first, last = self.page == 0, self.page == self.pages - 1
        bar = (None, None, None) if hidden else (first, last, 0 if self.pages == 1 else round(SCROLL_END * self.page / (self.pages - 1)))
        return {"seller": "S", "title": "T", "rows": rows, "first_row_visible": bar[0], "last_row_visible": bar[1], "scroll_position": bar[2]}


def as_row(raw):
    return None if raw is None else Row(raw["name"], None, "Equip", raw["price"], 1, raw["count"], raw["sold"])


def play(seed):
    rng = random.Random(seed)
    world, slots, checks, now = World(rng, options.kinds), ShopSlots(), Checks(), 0.0
    said, story, hovers = [], [], []
    hovered, changes = set(), rng.choice([0.05, 0.15, 0.3])

    def picture(hidden=False, unread=(), misread=()):
        nonlocal now
        now += 1.0
        value = world.value(hidden, unread, misread)
        slots.take(value)
        rows = [as_row(raw) for raw in value["rows"]]
        checks.see(rows, slots.pages == 1, [slots.spot(k) for k in range(len(rows))], now, slots.page if slots.read else None, slots.pages, slots.number)
        follow(checks, now)
        return rows

    def judge(rows, what):
        story.append((world.log[:], what, world.page, "".join("." if r is None else (chr(65 + int(r.name[4:]) % 26).lower() if r.sold else chr(65 + int(r.name[4:]) % 26)) for r in rows)))
        world.log.clear()
        for k, row in enumerate(rows):
            if row is None:
                continue
            held = checks.held(row, slots.spot(k))
            true = world.list[PAGE * world.page + k][0]
            said.append((len(story) - 1, k, true, None if held is None else held.stats[0][1], true in hovered))

    for _ in range(rng.randint(8, 24)):
        if rng.random() < changes:
            world.change()
        act = rng.random()
        if act < 0.3 and world.pages > 1:
            world.page = rng.choice([p for p in range(world.pages) if p != world.page]) if rng.random() < 0.3 else max(0, min(world.pages - 1, world.page + rng.choice([-1, 1])))
        if act > 0.6 and (hoverable := list(range(len(world.list[PAGE * world.page:PAGE * (world.page + 1)])))):
            k = rng.choice(hoverable)
            rows = picture(hidden=rng.random() < 0.5, unread={(k + 1)} if rng.random() < 0.5 else ())
            if rows[k] is not None:
                number = world.list[PAGE * world.page + k][0]
                checks.add(Check(rows[k].name, None, rows[k].price, 1, (("DEX", number, 0),), 0, None, None, None, now, rows[k].sold, spot=slots.spot(k)))
                follow(checks, now)
                hovered.add(number)
                hovers.append((len(story), number))
            judge(rows, f"hover {k + 1}")
        else:
            count = len(world.list[PAGE * world.page:PAGE * (world.page + 1)])
            misread = {k for k in range(count) if rng.random() < options.misread}
            judge(picture(hidden=rng.random() < 0.1, unread={k for k in range(count) if rng.random() < 0.05}, misread=misread), "look" + (f" misread {sorted(misread)}" if misread else ""))
    return said, story, hovers


def differs(old, new):
    """Whether two pictures of one page show that a row went, came to another place or was replaced. A sale and rows put up at the end do not."""
    if len(new) < len(old):
        return True
    return any(a != "." and b != "." and a != b and not (a.isupper() and b == a.lower()) for a, b in zip(old, new))


def cause(story, at, k, held, hovers):
    """What the pictures showed since the check was read last."""
    since = max(n for n, number in hovers if number == held and n <= at)
    page, mine = story[at][2], [(story[n][2], story[n][3]) for n in range(since, at + 1)]
    last, found = {}, set()
    for where, rows in mine:
        if where in last and differs(last[where], rows):
            found.add("this page" if where == page else "another page")
        last[where] = rows if where not in last or len(rows) != len(last[where]) else "".join(b if b != "." else a for a, b in zip(last[where], rows))
    if story[since][2] != page:
        found.add("hovered on another page")
    return "a difference on this page" if "this page" in found else "hovered on another page" if "hovered on another page" in found else "a difference on another page only" if found else "nothing"


total, bad, kept, causes = Counter(), [], [], Counter()
for seed in range(options.first, options.first + options.shops):
    said, story, hovers = play(seed)
    kept.append(said)
    pairs = set()
    for at, k, true, held, was in said:
        total["rows"] += 1
        total["rows whose piece was hovered"] += was
        total["right"] += held == true
        total["wrong"] += held not in (None, true)
        if held not in (None, true) and (held, true) not in pairs:
            pairs.add((held, true))
            total["wrong pairs"] += 1
            why = cause(story, at, k, held, hovers)
            causes[why] += 1
            if options.cause in why:
                bad.append((seed, at, k, true, held, story))
    total["shops with a wrong one"] += bool(pairs)
print("wrong pairs since the hover showed:", dict(causes))
print(dict(total))
if options.out:
    json.dump(kept, open(options.out, "w"))
bad.sort(key=lambda one: one[1])
for seed, at, k, true, held, story in bad[:options.show]:
    print(f"shop {seed}: picture {at}, row {k + 1} is piece {true} and has the check of piece {held}")
    for n, (changes, what, page, rows) in enumerate(story[:at + 1]):
        print(f"   {n:2} page {page + 1} {rows:6} {what:12} {'; '.join(changes)}")
