"""How well a title and a row tell the shops of other players apart. Prints counts only, never a name."""
import sqlite3
import sys
from collections import defaultdict
from itertools import combinations

WEEK = 7 * 86400


def measure(path):
    db = sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)
    visits = {}
    for number, seller, title, server, channel, map_, started, seen, own in db.execute(
        "select id, seller, title, server, channel, map, started, seen, own from visits"
    ):
        if own != 1:
            visits[number] = dict(seller=seller, title=title or "", map=map_, channel=channel, started=started, seen=seen, rows=set(), votes=defaultdict(set))
    for visit, name, price, bundle, sold in db.execute("select visit, name, price, per_bundle, sold from listings where rows > 0"):
        if visit in visits:
            visits[visit]["rows"].add((name, price, bundle))
            visits[visit]["votes"][(name, sold)].add(price / bundle)
    visits = {number: one for number, one in visits.items() if one["rows"]}
    print("visits with rows", len(visits), "sellers", len({v["seller"] for v in visits.values()}), "without title", sum(not v["title"] for v in visits.values()))
    if visits:
        print("days covered", round((max(v["seen"] for v in visits.values()) - min(v["started"] for v in visits.values())) / 86400, 1))

    counts = {True: defaultdict(int), False: defaultdict(int)}
    for one, other in combinations(visits.values(), 2):
        if abs(one["started"] - other["started"]) > WEEK:
            continue
        of = counts[one["seller"] == other["seller"]]
        title = bool(one["title"]) and one["title"] == other["title"]
        both = bool(one["title"]) and bool(other["title"])
        common = len(one["rows"] & other["rows"])
        of["pairs"] += 1
        of["both titles read"] += both
        of["same title"] += title
        of["a row in common"] += common >= 1
        of["two rows in common"] += common >= 2
        of["title or a row"] += title or common >= 1
        of["neither"] += not title and common == 0
        of["same map and channel"] += one["map"] is not None and (one["map"], one["channel"]) == (other["map"], other["channel"])
    for same in (True, False):
        print("same seller" if same else "different sellers", dict(counts[same]))

    # Each price of a visit (an item, for sale or sold) against the other visits that have the item within a week
    lost = kept = caught = twice = 0
    for one in visits.values():
        for (name, sold), prices in one["votes"].items():
            strangers = own = strangers_say = own_say = False
            for other in visits.values():
                if other is one or abs(one["started"] - other["started"]) > WEEK:
                    continue
                theirs = other["votes"].get((name, 1), set()) | (set() if sold else other["votes"].get((name, 0), set()))
                if not theirs:
                    continue
                says = (bool(one["title"]) and one["title"] == other["title"]) or bool(prices & theirs)
                if other["seller"] == one["seller"]:
                    own, own_say = True, own_say or says
                else:
                    strangers, strangers_say = True, strangers_say or says
            if own:
                caught, twice = caught + own_say, twice + (not own_say)
            else:
                lost, kept = lost + strangers_say, kept + (not strangers_say)
    print("prices whose seller has the item in another visit: found to be the same", caught, "taken for another shop", twice)
    print("prices whose seller has it in no other visit: left out all the same", lost, "counted", kept)


for path in sys.argv[1:]:
    measure(path)
    print()
for path in sys.argv[1:]:
    db = sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)
    v = {n: (s, t or "", set()) for n, s, t in db.execute("select id, seller, title from visits where own is not 1")}
    for n, *row in db.execute("select visit, name, price, per_bundle from listings where rows > 0"):
        if n in v: v[n][2].add(tuple(row))
    pairs = [(a, b) for a, b in combinations(v.values(), 2) if a[0] != b[0] and a[2] and b[2]]
    print("pairs of different sellers", len(pairs), "with the same title and a row in common", sum(bool(a[1]) and a[1] == b[1] and bool(a[2] & b[2]) for a, b in pairs))
