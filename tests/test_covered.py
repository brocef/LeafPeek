"""The rule for remembering the covered places of a list (leafpeek.helpers.covered), on small made-up lists."""

from __future__ import annotations

import pytest

from leafpeek.helpers import covered
from leafpeek.helpers.covered import Memory, remember, unmoved

SIX = ["a", "b", "c", "d", "e", "f"]  # all different, so no other shift matches
KEY = (True, False, 0)


def _eq(a, b):
    return a == b


def picture(entries):
    return [(e, f"place {n}" if e is not None else None) for n, e in enumerate(entries)]


def memory(entries, key=KEY, at=1.0):
    return Memory(key, [(e, f"place {n}", at) for n, e in enumerate(entries)])


def kept_entries(entries, key=KEY, before=SIX, **given):
    _, kept = remember(memory(before), key, picture(entries), 4.0, _eq, **given)
    return [(entry, remembered) for entry, _, _, remembered in kept]


def test_everything_met_keeps_the_covered_place():
    assert kept_entries(["a", "b", None, "d", "e", "f"])[2] == ("c", True)


@pytest.mark.parametrize("case", ["a known key field differs", "one place fewer", "nothing read both times", "a read entry differs",
                                  "another shift comparing read places matches"])
def test_each_condition_alone_refuses(case):
    before, now, key = SIX, ["a", "b", None, "d", "e", "f"], KEY
    if case == "a known key field differs":
        key = (True, False, 93)
    elif case == "one place fewer":
        now = now[:5]
    elif case == "nothing read both times":
        before, now = ["a", "b", "c", None, None, None], [None, None, None, "d", "e", "f"]
    elif case == "a read entry differs":
        now = ["a", "b", None, "d", "x", "f"]
    else:
        before, now = ["x", "x", "x", "y", "y", "y"], ["x", "x", None, "y", "y", "y"]
    assert not unmoved(memory(before), key, picture(now), _eq)


@pytest.mark.parametrize("now", [[None, "b", "c", "d", "e", "f"], ["a", "b", "c", "d", "e", None], ["a", None, None, None, None, None]],
                         ids=["first covered", "last covered", "all but the first covered"])
def test_a_shift_that_compares_nothing_neither_keeps_nor_refuses(now):
    """The old rule took a shift comparing nothing as a match, so covering the first or last place always refused (the owner's
    Windows pictures: report 184541's row 6, task captures 7, 9 and 10; that row 6 was unread because the item table lacked
    its name, Iron Truncheon, until the tables' refresh of 2026-12-14)."""
    assert unmoved(memory(SIX), KEY, picture(now), _eq)


def test_a_two_place_list_with_one_covered_is_kept():
    assert kept_entries(["a", None], before=["a", "b"]) == [("a", False), ("b", True)]


def test_a_one_place_list_covered_keeps_nothing():
    assert kept_entries([None], before=["a"]) == [(None, False)]


@pytest.mark.parametrize("then, now", [(KEY, (None, None, None)), ((None, None, None), KEY), ((None, None, None), (None, None, None))],
                         ids=["unknown now", "unknown before", "unknown both times (the weak case)"])
def test_an_unknown_key_field_is_no_difference(then, now):
    """The scroll bar is unread in almost every covered Windows picture: the description box and the hand cover it."""
    assert unmoved(memory(SIX, key=then), now, picture(["a", "b", None, "d", "e", "f"]), _eq)


def test_two_known_key_fields_that_differ_refuse():
    assert not unmoved(memory(SIX), (True, False, 93), picture(["a", "b", None, "d", "e", "f"]), _eq)


def _same(a, b):
    return all(x is None or y is None or x == y for x, y in zip(a, b))


def _complete(now, then):
    filled = tuple(then[i] if x is None else x for i, x in enumerate(now))
    return filled, filled != now


def test_an_entry_read_in_part_is_no_difference_and_is_completed():
    """A count the pointer's hand hides (Windows task captures 6 and 8): the name is read, the count is None."""
    before = Memory((), [(("Potion", 14), "p0", 1.0), (("Leaf", 3), "p1", 1.0), (("Opal", 2), "p2", 1.0)])
    _, kept = remember(before, (), [(("Potion", None), "p0"), (None, None), (("Opal", 2), "p2")], 4.0, _same, _complete)
    assert kept == [(("Potion", 14), "p0", 1.0, True), (("Leaf", 3), "p1", 1.0, True), (("Opal", 2), "p2", 4.0, False)]


def test_only_the_shifts_given_are_ruled_out():
    """The inventory scrolls by whole rows of 5: a one-row inventory of the same item everywhere matches at a shift of one
    slot, which every-shift refuses, but a shift by whole rows compares nothing here and so does not refuse."""
    before, now = ["x"] * 5, ["x", "x", None, "x", "x"]
    assert not unmoved(memory(before), KEY, picture(now), _eq)
    assert unmoved(memory(before), KEY, picture(now), _eq, shifts=range(-5, 10, 5))


def test_after_a_refusal_the_covered_place_is_forgotten():
    """What `remember` stores at a place not read when the rule refuses: None, so that an entry never comes back across a
    picture that showed the list may have moved."""
    first, _ = remember(memory(["a", "b", "c"]), KEY, picture(["a", None, "x"]), 4.0, _eq)  # refused: c became x
    assert [e for e, _, _ in first.places] == ["a", None, "x"]
    _, kept = remember(first, KEY, picture(["a", None, "x"]), 5.0, _eq)
    assert kept[1][0] is None and not kept[1][3]


def test_a_covered_place_keeps_the_time_it_was_read():
    now = ["a", "b", None, "d", "e", "f"]
    held, kept = remember(memory(SIX, at=1.0), KEY, picture(now), 4.0, _eq)
    _, kept = remember(held, KEY, picture(now), 9.0, _eq)
    assert kept[2] == ("c", "place 2", 1.0, True) and kept[0] == ("a", "place 0", 9.0, False)


def test_without_a_memory_everything_is_as_read_now():
    taken, kept = remember(None, KEY, picture(["a", None]), 2.0, _eq)
    assert kept == [("a", "place 0", 2.0, False), (None, None, 2.0, False)] and taken.key == KEY


def test_every_plugin_can_reach_it():
    import leafpeek.helpers
    assert leafpeek.helpers.covered is covered and "covered" in leafpeek.helpers.__all__


def test_a_caller_can_take_an_unknown_key_field_as_a_change():
    """The Market Analyzer's labels are unmarked, so it asks for an unread scroll bar to count as a move (implement round 2)."""
    now = picture(["a", "b", None, "d", "e", "f"])
    assert unmoved(memory(SIX), (True, False, None), now, _eq)
    assert not unmoved(memory(SIX), (True, False, None), now, _eq, unknown_differs=True)
    assert not unmoved(memory(SIX, key=(True, False, None)), (True, False, None), now, _eq, unknown_differs=True)  # unread twice says no more
    assert unmoved(memory(SIX), memory(SIX).key, now, _eq, unknown_differs=True)


def test_the_weak_case_scrolled_by_one_is_kept_by_the_relaxed_rule():
    """Written down, not wanted: with nothing of the key known, S, S, S, S, S, T scrolled down one to S, S, S, S, T, T with rows 1
    to 5 covered is kept, row 5 as S. Whoever uses the relaxed rule must show what it keeps as remembered."""
    before, now = ["S"] * 5 + ["T"], [None] * 5 + ["T"]
    _, kept = remember(memory(before, key=(None, None, None)), (None, None, None), picture(now), 4.0, _eq)
    assert kept[4][0] == "S" and kept[4][3]
