"""Plays the rule of the spec on facts.jsonl and prints the counts of the spec. Needs Python alone: python3 rule.py"""
import json
import random
from pathlib import Path

FACTS = [json.loads(line) for line in Path(__file__).with_name("facts.jsonl").read_text().splitlines()]
SCROLLED = ("Bazlud", "Scimitar", "Forked Dagger")  # equipment of the recordings that can be scrolled
NEAR = 8  # pixels
SOON = 1.0  # seconds


def play(pictures):
    """For each picture with the window: the picture, and the item as (name, improved) or None."""
    pointed = hand = last = item = None
    still, first, was_open, others, said = False, True, False, set(), []
    for one in pictures:
        if one["window"]:
            if one["fits"]:
                item = None  # a new drag
            elif not was_open:
                item = None
                if pointed and last is not None and one["time"] - last <= SOON and (not others or pointed["name"] not in SCROLLED or still):
                    item = (pointed["name"], pointed["improved"])
                pointed = None
            said.append((one, item))
        elif one["description"]:
            pointed = one["description"] if one["description"]["slot"] is not None else None
            hand, last, still, first, others = one["hand"], None, False, True, set()
        elif pointed and one["hand"]:
            if one["hand"][0] == "closed":
                if pointed["slot"] in (one["fits"] or []):
                    last = one["time"]
                    others |= set(one["fits"]) - {pointed["slot"]}
                elif pointed["slot"] in one["covered"]:
                    still |= first and max(abs(one["hand"][1] - hand[1]), abs(one["hand"][2] - hand[2])) <= NEAR
                else:
                    pointed = None  # the clues disagree
                first = False
            elif last is None or one["time"] - last > SOON:
                pointed = None
        was_open = bool(one["window"])
    return said


def right(one):
    name, number = one["recording"], one["picture"]
    if name == "to-sell-equipment":
        return ("Bazlud", 7 if number < 100 else 0)
    return ("Scimitar", 0) if name == "to-sell-items" and not 30 < number < 100 else ("Lupin Doll", 0)


def opening(one):
    """Which of the six openings the picture belongs to."""
    starts = {"to-sell-items": (13, 47, 132), "to-sell-bundle": (16,), "to-sell-equipment": (45, 141)}[one["recording"]]
    return one["recording"], sum(one["picture"] >= start for start in starts)


def counts(said):
    """Right, none and wrong: of the openings, by all their pictures, and of the pictures."""
    kind = [(opening(one), 0 if item == right(one) else 1 if item is None else 2) for one, item in said]
    openings = {}
    for which, what in kind:
        openings.setdefault(which, set()).add(what)
    of = [2 if 2 in found else 0 if 0 in found else 1 for found in openings.values()]
    return [of.count(k) for k in range(3)], [[what for _, what in kind].count(k) for k in range(3)]


def added(all_counts):
    return [[sum(column) for column in zip(*part)] for part in zip(*all_counts)]


if __name__ == "__main__":
    recordings = [[one for one in FACTS if one["recording"] == name] for name in dict.fromkeys(one["recording"] for one in FACTS)]
    print("pictures", len(FACTS), "with the window", sum(bool(one["window"]) for one in FACTS), "box off", sum(one["bundle"] is False for one in FACTS))
    print("right, none, wrong")
    for step in (1, 2, 3, 4):
        openings, pictures = added([counts(play(one[start::step])) for one in recordings for start in range(step)])
        print(f"every {step}: openings {openings}, pictures {pictures}")
    whole = [counts(play(one))[0] for one in recordings]
    less = [counts(play(one[:k] + one[k + 1:]))[0] == full for one, full in zip(recordings, whole) for k in range(len(one))]
    print("one picture missed:", less.count(True), "of", len(less), "as before")
    chance, wrong, runs = random.Random(1), 0, 0
    for one in recordings:
        for missed in (0.25, 0.5, 0.75):
            for _ in range(3000):
                wrong += counts(play([picture for picture in one if chance.random() > missed]))[1][2]
                runs += 1
    print("missed at random:", runs, "runs, wrong pictures", wrong)
    pieces = recordings[2]
    print("the clean Bazlud pointed at, (+7) dragged:", {item for start in (24, 25, 26, 27) for _, item in play(pieces[:14] + pieces[start:60])})
