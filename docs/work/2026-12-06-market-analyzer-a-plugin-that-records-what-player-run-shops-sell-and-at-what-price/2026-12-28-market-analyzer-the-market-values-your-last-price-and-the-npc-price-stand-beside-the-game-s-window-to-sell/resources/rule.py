"""The rule of the spec, played on facts.jsonl. Needs Python alone: python3 rule.py prints the counts of the spec, and fails if a sequence goes wrong."""

from __future__ import annotations

import copy
import json
import random
from pathlib import Path

OWNERS = ("to-sell-items", "to-sell-bundle", "to-sell-equipment")
APART = 0.6  # seconds: nobody puts one item down and brings another in this time


def play(pictures, apart=APART):
    """For each picture with the window: the picture, and the item as (name, improved) or None."""
    note = item = before = view = None
    sight = stood = void = None  # these outlive a gap: they only ever make the rule stricter
    was_open, said = False, []
    for one in pictures:
        if before is not None and one["time"] - before > apart:
            note = item = view = None
            was_open = False
        before = one["time"]
        slots, description = one["slots"] and {int(slot): look for slot, look in one["slots"].items()}, one["description"]
        if not description or void and other(void, description):
            void = None
        now = None if None in (one["tab"], one["part"]) or one["window"] else (one["tab"], one["part"])
        if description and now and (now != sight if sight else stood):
            void = description  # it can have been drawn before the tab was scrolled or changed: nobody knows whether it is of the item that is there now
        view, sight, stood = now or view, now or sight, bool(description)
        if one["window"]:
            if not was_open:
                item = known(note, one)
            elif one["hand"] == "closed" and any(look != "covered" for look in (slots or {}).values()):
                item = None  # something is dragged, so this can be another window by the next picture
            note = None
            said.append((one, item))
        elif description:
            last, note = note, None
            if description["name"] and description["slot"] is not None and not void:
                # At the picture's edge the box can be of another moment than the hand, unless two pictures in a row say the same
                same = last and last["first"] and all(last[key] == description[key] for key in ("name", "improved", "numbers", "slot"))
                note = {**description, "view": view, "first": True, "sure": same or not description["edge"], "seen": False, "confirmed": False, "others": set(range(30))}
        elif note and one["hand"] == "closed" and one["slots"] is not None:
            slot = note["slot"]
            look = slots.get(slot)
            moved = (one["tab"], one["part"]) != note["view"]
            if look is None or moved or look != "covered" and look not in note["shows"]:
                note = None
            else:
                note["seen"] |= note["first"] and note["sure"] and look == "covered" and one["mouse"] == slot
                note["confirmed"] |= look != "covered"
                note["others"] = slots.keys() - {slot}
                note["first"] = False
        else:
            note = None
        was_open = bool(one["window"])
    return said


def other(before, now):
    """Whether a description surely has another item than the one before. What did not read says nothing."""
    return any(before[key] and now[key] and before[key] != now[key] for key in ("name", "numbers")) or bool(before["name"] and now["name"]) and before["improved"] != now["improved"]


def known(note, one):
    """The item, when the window opens."""
    if not note or not note["confirmed"] or not (note["seen"] or not note["others"]):
        return None
    if one["bundle"] is not None and one["bundle"] != note["boxed"]:
        return None  # the game ticks the box for equipment and throwing stars, and for nothing else
    return note["name"], note["improved"]


def right(one):
    """What was dragged in the owner's recordings."""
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


def sequences(items, pieces):
    """Made from the recordings: what is played, and the item that the last window must have, or None."""
    at = {(one["recording"], one["picture"]): one for one in items + pieces}

    def of(name, first, last):
        return [copy.deepcopy(at["to-sell-" + name, number]) for number in range(first, last + 1)]

    def joined(*parts):
        """One after the other, a quarter of a second apart."""
        together = [one for part in parts for one in part]
        for number, one in enumerate(together):
            one["time"] = number / 4
        return together

    def changed(part, change):
        for one in part:
            change(one)
        return part

    def look_changed(one):
        one["slots"] = one["slots"] and {slot: look if look == "covered" else 99 for slot, look in one["slots"].items()}

    def also_fits(one):
        one["slots"] = one["slots"] and {**one["slots"], "11": next((look for look in one["slots"].values() if look != "covered"), "covered")}

    def scrolled_at(first):
        def change(one):
            if one["picture"] >= first and one["part"] is not None:
                one["part"] = 40
        return change

    def tab_from(first):
        def change(one):
            if one["picture"] >= first and one["tab"]:
                one["tab"] = "deco"
        return change

    def let_go(one):
        one.update(hand="open", slots=None, part=40)

    def on_the_other(one):
        one["mouse"] = 9
        if one["description"]:
            one["description"]["slot"] = 9

    def twin_covered(one):
        assert one["mouse"] != 9
        one["slots"] = {**one["slots"], "8": "covered"}

    scimitar, plus, clean = ("Scimitar", 0), ("Bazlud", 7), ("Bazlud", 0)
    unread = {"name": None, "improved": 0, "boxed": None, "slot": None, "shows": []}
    return {
        "a drag as it was": (joined(of("items", 126, 135)), scimitar),
        "a cancelled one and the next": (joined(of("items", 6, 24), of("items", 126, 135)), scimitar),
        "the tab changed before the drag": (joined(of("items", 126, 127), changed(of("items", 128, 135), lambda one: one.update(tab="use"))), None),
        "scrolled before the drag, a piece": (joined(of("items", 126, 127), changed(of("items", 128, 135), lambda one: one.update(part=40))), None),
        "scrolled before the drag, in another tab": (joined(of("items", 37, 38), changed(of("items", 39, 48), lambda one: one.update(part=one["part"] and 40))), None),
        "another tab as it was": (joined(of("items", 37, 48)), ("Lupin Doll", 0)),
        "scrolled, and the box still drawn: at the edge, in two pictures": (joined(changed(of("equipment", 21, 24), scrolled_at(23)), changed(of("equipment", 25, 50), scrolled_at(0))), None),
        "scrolled, and the box still drawn: no other slot fits": (joined(changed(of("items", 125, 127), scrolled_at(127)), changed(of("items", 129, 135), scrolled_at(0))), None),
        "the tab changed, and the box still drawn": (joined(changed(of("equipment", 21, 24), tab_from(23)), changed(of("equipment", 25, 50), tab_from(0))), None),
        "scrolled, the box gone in one picture, and drawn anew": (joined(changed(of("equipment", 21, 22), scrolled_at(22)), changed(of("equipment", 28, 28), let_go), changed(of("equipment", 23, 50), scrolled_at(0))), plus),
        "scrolled, and later another item's box": (joined(of("equipment", 12, 13), changed(of("equipment", 14, 16), scrolled_at(0)), changed(of("equipment", 25, 50), scrolled_at(0))), plus),
        "the box comes first in the picture with the scroll: at the edge, in two pictures": (joined(of("equipment", 10, 11), changed(of("equipment", 23, 50), scrolled_at(0))), None),
        "the box comes first in the picture with the scroll: no other slot fits": (joined(of("items", 124, 125), changed(of("items", 126, 127), scrolled_at(0)), changed(of("items", 129, 135), scrolled_at(0))), None),
        "sorted: another item in the slot": (joined(of("items", 126, 127), changed(of("items", 128, 135), look_changed)), None),
        "the slot is empty": (joined(of("items", 126, 127), changed(of("items", 128, 135), lambda one: one.update(slots=one["slots"] and {}))), None),
        "a description that does not read": (joined(of("items", 126, 127), changed(of("items", 127, 127), lambda one: one.update(description=unread)), of("items", 128, 135)), None),
        "let go, and the window opens later": (joined(of("items", 126, 131), changed(of("items", 132, 132), lambda one: one.update(window=None, bundle=None)), of("items", 133, 135)), None),
        "another item fits, the hand was seen on the slot": (joined(changed(of("items", 126, 135), also_fits)), scimitar),
        "another item fits, the hand was not seen on the slot": (joined(of("items", 126, 127), changed(of("items", 129, 135), also_fits)), None),
        "twins, the clean one pointed at, the other dragged": (joined(of("equipment", 12, 14), of("equipment", 25, 50)), None),
        "twins, one drag picture, and the hand's item covers the other": (joined(of("equipment", 12, 14), changed(of("equipment", 27, 27), twin_covered), of("equipment", 45, 50)), None),
        "twins, dragged as it was": (joined(of("equipment", 23, 50)), plus),
        "twins, the box at the picture's edge in one picture alone": (joined(of("equipment", 24, 50)), None),
        "twins, the box of the one is still drawn with the hand on the other": (joined(changed(of("equipment", 24, 26), on_the_other), of("equipment", 27, 50)), None),
        "another item fits again in the drag's last picture": (joined(of("items", 126, 127), of("items", 129, 130), changed(of("items", 131, 131), also_fits), of("items", 132, 135)), None),
        "the last piece": (joined(of("equipment", 133, 145)), clean),
        "the box is off for a piece": (joined(changed(of("items", 126, 135), lambda one: one.update(bundle=one["window"] and False))), None),
        "the window closes and opens without a drag": (joined(of("items", 126, 135), of("items", 24, 25), of("items", 132, 135)), None),
        "the inventory was closed": (joined(of("items", 126, 129), changed(of("items", 130, 130), lambda one: one.update(tab=None, part=None, slots=None)), of("items", 131, 135)), None),
    }


def check(facts):
    """Every made sequence names its item, or none."""
    recordings = [[one for one in facts if one["recording"] == name] for name in OWNERS]
    for name, (pictures, must) in sequences(recordings[0], recordings[2]).items():
        last = play(pictures)[-1][1]
        print(f"  {'as it must be' if last == must else 'WRONG: ' + str(last)}: {name}")
        assert last == must, name


def counts_only(facts):
    """For recordings of which nobody wrote down what was dragged: counts alone. An item is compared with the row that the shop has more once the window is
    gone, if exactly one was added at the list's end."""
    count = dict.fromkeys(("pictures", "with the window", "its box on", "its box off", "openings", "item known", "row added", "of these known, the same name",
                           "of these known, ANOTHER NAME", "of these not known", "pictures of a drag", "a slot fits", "the noted slot does not", "descriptions", "with their slot"), 0)
    for name in dict.fromkeys(one["recording"] for one in facts):
        pictures = [one for one in facts if one["recording"] == name]
        said = {one["picture"]: item for one, item in play(pictures)}
        noted = None
        for number, one in enumerate(pictures):
            count["pictures"] += 1
            count["with the window"] += bool(one["window"])
            count["its box on"] += one["bundle"] is True
            count["its box off"] += one["bundle"] is False
            if one["description"]:
                count["descriptions"] += 1
                count["with their slot"] += one["description"]["slot"] is not None
                noted = one["description"]
            elif one["hand"] != "closed":
                noted = None
            elif noted and one["slots"] is not None and not one["window"]:
                count["pictures of a drag"] += 1
                count["a slot fits"] += any(look != "covered" for look in one["slots"].values())
                count["the noted slot does not"] += str(noted["slot"]) not in one["slots"]
            if one["window"] and not (number and pictures[number - 1]["window"]):
                count["openings"] += 1
                end = next((k for k in range(number, len(pictures)) if not pictures[k]["window"]), len(pictures))
                item = said[one["picture"]]
                count["item known"] += item is not None
                old = next((before["rows"] for before in reversed(pictures[:number]) if before["rows"] is not None), None)
                new = next((after["rows"] for after in pictures[end:end + 8] if after["rows"] and old is not None and len(after["rows"]) == len(old) + 1), None)
                if new and new[:-1] == old and new[-1]:
                    count["row added"] += 1
                    count["of these not known" if item is None else "of these known, the same name" if item[0] == new[-1] else "of these known, ANOTHER NAME"] += 1
    for what, number in count.items():
        print(f"{what}: {number}")


if __name__ == "__main__":
    FACTS = [json.loads(line) for line in Path(__file__).with_name("facts.jsonl").read_text(encoding="utf-8").splitlines()]
    recordings = [[one for one in FACTS if one["recording"] == name] for name in OWNERS]
    print("made sequences")
    check(FACTS)
    for apart in (APART, 1.0):
        print(f"pictures at most {apart} s apart: right, none, wrong")
        for step in (1, 2, 3, 4):
            openings, pictures = added([counts(play(one[start::step], apart)) for one in recordings for start in range(step)])
            print(f"  every {step}: openings {openings}, pictures {pictures}")
            assert not openings[2] and (step > 2 or openings[0] >= (6, 11)[step - 1]), "too few are known, or one is wrong"
        whole = [counts(play(one, apart))[0] for one in recordings]
        less = [counts(play(one[:k] + one[k + 1:], apart))[0] == full for one, full in zip(recordings, whole) for k in range(len(one))]
        stretches = [counts(play(one[:first] + one[last:], apart))[1][2] > 0 for one in recordings for first in range(1, len(one)) for last in range(first + 1, len(one))]
        print(f"  one picture missed: {less.count(True)} of {len(less)} as before; a stretch missed: {len(stretches)}, wrong {stretches.count(True)}")
        chance, wrong, runs = random.Random(1), 0, 0
        for one in recordings:
            for missed in (0.25, 0.5, 0.75):
                for _ in range(3000):
                    wrong += counts(play([picture for picture in one if chance.random() > missed], apart))[1][2] > 0
                    runs += 1
        print(f"  missed at random: {runs} runs, wrong {wrong}")
        assert not wrong and not any(stretches)
