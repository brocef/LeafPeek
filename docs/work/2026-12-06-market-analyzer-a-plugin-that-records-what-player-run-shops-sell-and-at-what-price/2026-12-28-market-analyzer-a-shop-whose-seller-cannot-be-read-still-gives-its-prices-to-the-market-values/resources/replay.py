"""Plays the owner's records again with some sellers hidden, and compares each item's two market values with those of all sellers known.

Usage: python3 replay.py scans.sqlite3 [another.sqlite3 ...]. It only reads, and prints counts alone: no name of a player or an item, and no title.

What it leaves out: worlds (nearly no record has one), equipment (its prices go by its stats; it is over half of all rows) and sales noticed between two visits
(one in all records). Joining by title is tested by the records of the Mac alone: those from a browser have only 3 visits to a shop seen before.
"""
import random
import sqlite3
import statistics
import sys
from collections import Counter, defaultdict

WEEK, DRAWS, PAGE = 7 * 86400, 200, 6


def read(path):
    db = sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)
    visits = {}
    for number, seller, title, map_, started, seen, own in db.execute("select id, seller, title, map, started, seen, own from visits"):
        visits[number] = dict(seller=seller, title=title or "", map=map_ or None, seen=seen, own=own == 1, whose=own, rows=[], priced=set())
    for visit, name, price, bundle, sold, category in db.execute("select visit, name, price, per_bundle, sold, category from listings where rows > 0 order by rowid"):
        visits[visit]["priced"].add((name, price / bundle))
        if category != "Equip":
            visits[visit]["rows"].append((name, price / bundle, bool(sold)))
    return list(visits.values())


def entries(visit, rows, seller, time=0.0):
    """What a record says of each item: (time, seller or None, title, map, own, prices for sale, prices sold)."""
    items = defaultdict(lambda: (set(), set()))
    for name, each, sold in rows:
        items[name][sold].add(each)
    return [(name, (visit["seen"] - time, seller, visit["title"], visit["map"], visit["own"], *both)) for name, both in items.items()]


def records(visits, hidden):
    """By item. A hidden shop gives a look, and none without a title."""
    found = defaultdict(list)
    for number, visit in enumerate(visits):
        if visit["title"] or number not in hidden:
            for name, one in entries(visit, visit["rows"], None if number in hidden else visit["seller"]):
                found[name].append(one)
    return found


def by_title(one, other, prices):
    return bool(one[2]) and one[2] == other[2]


def by_title_or_price(one, other, prices):
    return by_title(one, other, prices) or bool(prices(one) & prices(other))


def by_title_or_price_and_map(one, other, prices):
    return by_title(one, other, prices) or (one[3] is not None and one[3] == other[3] and bool(prices(one) & prices(other)))


def by_title_or_price_and_map_or_none(one, other, prices):
    return by_title(one, other, prices) or ((one[3] == other[3] or None in (one[3], other[3])) and bool(prices(one) & prices(other)))


def shops(them, same, prices, in_groups, named=None):
    """The records of each shop. Looks that are the same shop are one, and none is left where a seller has the item too; `in_groups`: grouped before that.
    `named`: the sellers' records that take looks away, where those are not the ones among `them`."""
    sellers, looks = defaultdict(list), []
    for one in them:
        sellers[one[1]].append(one) if one[1] is not None else looks.append(one)
    # The player's own shop takes no look away; by the old rule it did
    named = [one for one in ([one for one in them if one[1] is not None] if named is None else named) if not (one[4] and in_groups)]
    if same is None:
        return list(sellers.values()) + [[one] for one in looks]
    known = [any(same(one, other, prices) for other in named) for one in looks]
    if not in_groups:
        looks, known = [one for one, there in zip(looks, known) if not there], [False] * known.count(False)
    left, groups = set(range(len(looks))), []
    while left:
        group, reach = [], [left.pop()]
        while reach:
            one = reach.pop()
            group.append(one)
            near = {other for other in left if same(looks[one], looks[other], prices)}
            left -= near
            reach.extend(near)
        if not any(known[one] for one in group):
            groups.append([looks[one] for one in group])
    return list(sellers.values()) + groups


def middle(prices):
    if len(prices) < 3:
        return None
    first = statistics.median(prices)
    return statistics.median(price for price in prices if first / 10 <= price <= first * 10)


def values(them, same, in_groups=True):
    asked = []
    for shop in shops(them, same, lambda one: one[5] | one[6], in_groups):
        newest = max(shop, key=lambda one: one[0])
        if newest[5]:
            asked.append(min(newest[5]))
    # As the program (`prices::Recorded`): a seller of whom something was seen sold takes looks away by the title of every record of the item, also of those that
    # only offer it
    sold = [one for one in them if one[6]]
    sellers = {one[1] for one in sold if one[1] is not None}
    named = [one for one in them if one[1] in sellers]
    paid = [statistics.median(set().union(*(one[6] for one in shop))) for shop in shops(sold, same, lambda one: one[6], in_groups, named)]
    return middle(asked), middle(paid)


RULES = {
    "nothing is kept": "nothing",
    "kept, none joined": (None, True),
    "the old rule: title or price": (by_title_or_price, False),
    "title alone": (by_title, True),
    "title, or price and map": (by_title_or_price_and_map, True),
    "the same, an unknown map fits all": (by_title_or_price_and_map_or_none, True),
}


def of_rule(them, rule):
    return values([one for one in them if one[1] is not None], None) if rule == "nothing" else values(them, *rule)


def replay(visits, hide):
    chance = random.Random(1)
    days = sorted({int(visit["seen"] // 86400) for visit in visits})
    ends = [max(visit["seen"] for visit in visits if visit["seen"] // 86400 == day) + 1 for day in days]
    whole, there = records(visits, set()), 0
    within = lambda them, end: [one for one in them if end - WEEK <= one[0] <= end]
    truth = {(name, end): values(within(them, end), None) for name, them in whole.items() for end in ends}
    print(f"  {len({(name, what) for (name, end), both in truth.items() for what, value in enumerate(both) if value is not None})} values of items, on {len(ends)} days")
    counts, off = {rule: Counter() for rule in RULES}, {rule: defaultdict(list) for rule in RULES}
    for _ in range(DRAWS):
        hidden = hide(visits, chance)
        some = records(visits, hidden)
        touched = {name for number in hidden for name, *_ in visits[number]["rows"]}
        for (name, end), right in truth.items():
            there += sum(value is not None for value in right)
            if name not in touched:
                continue
            them = within(some[name], end)
            for rule, how in RULES.items():
                for what, old, new in zip(("asked", "sold"), right, of_rule(them, how)):
                    if old is None and new is None:
                        continue
                    kind = "lost" if new is None else "made" if old is None else "other" if new != old else "same"
                    counts[rule][kind] += 1
                    far = 1.0 if kind in ("lost", "made") else abs(new / old - 1)
                    counts[rule]["far"] += kind == "other" and far > 0.1
                    off[rule][name, what].append(far)
    print(f"  {'of each 1000 values':36}{'lost':>7}{'made up':>9}{'changed':>9}{'over 10%':>10}   items ever: lost or made, changed over 10%")
    for rule, its in counts.items():
        ill = sum(any(far == 1.0 for far in one) for one in off[rule].values())
        moved = sum(any(0.1 < far != 1.0 for far in one) for one in off[rule].values())
        print(f"  {rule:36}" + "".join(f"{1000 * its[kind] / there:{width}.1f}" for kind, width in (("lost", 7), ("made", 9), ("other", 9), ("far", 10))) + f"{ill:16}{moved:20}")


def name_comes_late(visits, chance):
    """The name reads only on a later page of the list, with one row of that page covered. Are the values other ones when that page's rows go to the seller?"""
    every, other, wrong = 0, Counter(), Counter()
    ends = sorted({visit["seen"] for visit in visits})[-1] + 1
    for _ in range(DRAWS):
        ways = {"the page goes to the seller": defaultdict(list), "nothing goes to the seller": defaultdict(list)}
        whole = records(visits, set())
        for visit in visits:
            rows, late = visit["rows"], not visit["own"] and visit["title"] and visit["rows"] and chance.random() < 1 / 4
            page = PAGE * chance.randrange((len(rows) + PAGE - 1) // PAGE) if late else 0
            covered = chance.randrange(page, min(page + PAGE, len(rows))) if late else None
            named = [row for number, row in enumerate(rows) if number >= page and number != covered]
            for way, found in ways.items():
                goes = way == "the page goes to the seller"
                if late:
                    for name, one in entries(visit, rows[:page if goes else page + PAGE], None, 0.001):
                        found[name].append(one)
                for name, one in entries(visit, rows[page:] if goes else named, visit["seller"]):
                    found[name].append(one)
        for name, them in whole.items():
            one, two = (values([it for it in found[name] if it[0] >= ends - WEEK], by_title) for found in ways.values())
            right = values([it for it in them if it[0] >= ends - WEEK], None)
            every += sum(value is not None for value in right)
            other["between the two ways"] += sum(a != b for a, b in zip(one, two))
            for way, its in zip(ways, (one, two)):
                wrong[way] += sum(a != b for a, b in zip(its, right))
    print(f" the name comes late in 1 visit of 4: {every} values, other ones {other['between the two ways']} between the two ways;", "; ".join(f"{way}: {wrong[way]} not as with all names" for way in ("the page goes to the seller", "nothing goes to the seller")))


def some_visits(share):
    return lambda visits, chance: {number for number, visit in enumerate(visits) if not visit["own"] and chance.random() < share}


def some_sellers(share):
    def hide(visits, chance):
        sellers = sorted({visit["seller"] for visit in visits if not visit["own"]})
        gone = {seller for seller in sellers if chance.random() < share}
        return {number for number, visit in enumerate(visits) if visit["seller"] in gone}
    return hide


def made_up():
    """Cases of the two reviews: how many shops the listed value is made from."""
    def look(price, title, map_=None, seller=None, own=False, time=0):
        return (time, seller, title, map_, own, {price}, set())
    cases = {
        "three honest shops at 100, no map (3)": [look(100, "a"), look(100, "b"), look(100, "c")],
        "three honest shops at 100, three maps (3)": [look(100, "a", 1), look(100, "b", 2), look(100, "c", 3)],
        "three honest shops at 100, one map (3)": [look(100, "a", 1), look(100, "b", 1), look(100, "c", 1)],
        "looks at 100, 110, 120, and the own shop at 100 (4)": [look(100, "a", 1), look(110, "b", 1), look(120, "c", 1), look(100, "d", 1, "me", True)],
        "one seller: new title, then new price (1)": [look(100, "a", 1, "s"), look(100, "b", 1, time=1), look(120, "b", 1, time=2)],
        "one shop looked at three times (1)": [look(100, "a", time=1), look(100, "a", time=2), look(120, "a", time=3)],
    }
    print("made-up shops: how many count, the true number in brackets")
    for case, them in cases.items():
        print(f"  {case:54}", *(count(them, how) for how in RULES.values()))


def count(them, how):
    if how == "nothing":
        return len({one[1] for one in them if one[1] is not None})
    same, in_groups = how
    return len(shops(them, same, lambda one: one[5], in_groups))


def pairs(visits):
    """How often two visits of a week agree, of one seller and of two. Equipment counts here too."""
    found = {True: Counter(), False: Counter()}
    for number, one in enumerate(visits):
        for other in visits[number + 1:]:
            if abs(one["seen"] - other["seen"]) > WEEK or one["own"] or other["own"]:
                continue
            of = found[one["seller"] == other["seller"]]
            title, common = bool(one["title"]) and one["title"] == other["title"], bool(one["priced"] & other["priced"])
            where = "map unknown" if None in (one["map"], other["map"]) else "one map" if one["map"] == other["map"] else "two maps"
            of["pairs"] += 1
            of["same title"] += title
            of["same title, a price in common"] += title and common
            of[f"another title, a price in common, {where}"] += not title and common
            renamed = bool(one["title"] and other["title"]) and not title
            of["another title, and perhaps the player's own shop"] += renamed and one["seller"] == other["seller"] and None in (one["whose"], other["whose"])
            of["another title, surely another player's shop"] += renamed and one["seller"] == other["seller"] and None not in (one["whose"], other["whose"])
    for same, of in found.items():
        print("  one seller:" if same else "  two sellers:", "; ".join(f"{what} {many}" for what, many in sorted(of.items()) if many))


def main(paths):
    for number, path in enumerate(paths, 1):
        visits = read(path)
        print(f"records {number}: {len(visits)} visits, {len({visit['seller'] for visit in visits})} sellers, map known in {sum(visit['map'] is not None for visit in visits)}, no title in {sum(not visit['title'] for visit in visits)}")
        print(f"  {sum(bool(visit['rows']) for visit in visits)} of them have something else than equipment")
        two = sum(len({each for name, each, sold in visit["rows"] if name == item and not sold}) > 1 for visit in visits for item in {row[0] for row in visit["rows"]})
        print(f"  items that one visit has for sale at two prices or more: {two} of {sum(len({row[0] for row in visit['rows']}) for visit in visits)}")
        pairs(visits)
        for words, hide in (("1 visit in 16 hidden", some_visits(1 / 16)), ("1 visit in 4 hidden", some_visits(1 / 4)), ("1 seller in 8 hidden, always", some_sellers(1 / 8))):
            print(f" {words}")
            replay(visits, hide)
        name_comes_late(visits, random.Random(1))
    made_up()


main(sys.argv[1:])
