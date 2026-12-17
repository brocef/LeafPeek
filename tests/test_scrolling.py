"""The exact solver for the cost of making a scrolled item (the scrolled-item price item: spec decision 5, criterion 4)."""

from __future__ import annotations

import functools
import random
import time

import pytest

from leafpeek.plugins.market_analyzer.scrolling import LIMIT, Choice, Cost, TooMany, Unreachable, cost, reachable

CLEAN = 12_000
LUK = [Choice("Overall Armor LUK Scroll: Greater", 49_000, 0.1, 0, (3, 0)), Choice("Overall Armor LUK Scroll: Intermediate", 675_700, 0.6, 0, (2, 0)),
       Choice("Overall Armor LUK Scroll: Lesser", 70_000, 1.0, 0, (1, 0))]
DEX = [Choice("Overall Armor DEX Scroll: Greater", 27_000, 0.1, 0, (0, 3)), Choice("Overall Armor DEX Scroll: Intermediate", 420_000, 0.6, 0, (0, 2)),
       Choice("Overall Armor DEX Scroll: Lesser", 65_000, 1.0, 0, (0, 1))]
AVENGER = LUK + DEX


def owner_method(clean, choices, target, slots, start, most=20_000):
    """The request's method, written apart from the solver: fixed-point iteration on C, starting again allowed at every state,
    from `start`, until C changes by less than 1e-12 of itself (the request's script, run to a tight tolerance: with a
    chance q of finishing, a round gains about q of what is left, so a looser stop leaves the figure off by its step over q). None when it does not settle within `most` rounds."""
    c = start
    for _ in range(most):
        @functools.cache
        def value(left, need):
            if not any(need):
                return 0.0
            if left == 0:
                return c
            best = c
            for choice in choices:
                won = tuple(max(0, n - a) for n, a in zip(need, choice.adds))
                v = choice.price + choice.success * value(left - 1, won) + (1 - choice.success) * ((1 - choice.destroy) * value(left - 1, need) + choice.destroy * c)
                best = min(best, v)
            return best

        following = clean + value(slots, tuple(target))
        if abs(following - c) < 1e-12 * c:
            return following
        c = following
    return None


def test_the_blue_avenger_costs_what_the_owner_worked_out():
    found = cost(CLEAN, AVENGER, (10, 3), 10)
    assert isinstance(found, Cost) and abs(found.expected - 2_162_633) <= 1
    assert found.first == "Overall Armor LUK Scroll: Greater"
    assert abs(cost(CLEAN, AVENGER, (10, 2), 10).expected - 1_230_000) <= 1
    assert abs(cost(CLEAN, AVENGER, (10, 4), 10).expected - 3_572_119) <= 1


def test_the_guesses_come_down_from_above_the_answer():
    for target in ((10, 3), (10, 2), (10, 4), (4, 0)):
        found = cost(CLEAN, AVENGER, target, 10)
        assert all(guess >= found.expected * (1 - 1e-12) for guess in found.guesses), target
        assert len(found.guesses) < 10


def _random_case(rng):
    stats = rng.choice((1, 2))
    choices = []
    for k in range(rng.randint(2, 5)):
        adds = [0] * stats
        adds[rng.randrange(stats)] = rng.randint(1, 4)
        choices.append(Choice(f"scroll {k}", rng.randint(1_000, 500_000), rng.choice((0.1, 0.6, 1.0)), rng.choice((0, 0.5)), tuple(adds)))
    return rng.randint(1_000, 50_000), choices, tuple(rng.randint(0, 6) for _ in range(stats)), rng.randint(1, 7)


def test_the_solver_agrees_with_the_owner_s_method_on_random_cases():
    """Twenty cases from a fixed seed on which the owner's method settles (it is slow on an item that is very unlikely to be
    made, since each of its rounds gains only that chance); each agrees within 1 meso, or both say it can't be made."""
    rng, compared, unreachable = random.Random(20261214), 0, 0
    while compared < 20:
        clean, choices, target, slots = _random_case(rng)
        found = cost(clean, choices, target, slots)
        if isinstance(found, Unreachable):
            # the owner's method has no answer then: its iteration grows without end, so the reachability check answers for it
            unreachable += 1
            assert owner_method(clean, choices, target, slots, 1e9, most=50) is None
            continue
        start = found.guesses[0] if found.guesses else float(clean)
        expected = owner_method(clean, choices, target, slots, start)
        if expected is None:
            continue
        assert abs(found.expected - expected) <= 1, (clean, choices, target, slots)
        compared += 1
    assert unreachable > 0


def test_nothing_needed_costs_only_the_clean_item():
    assert cost(CLEAN, AVENGER, (0, 0), 10) == Cost(CLEAN, None)


def test_lesser_alone_costs_the_clean_item_and_one_scroll_for_each_point():
    found = cost(CLEAN, [LUK[2]], (4, 0), 7)
    assert abs(found.expected - (CLEAN + 4 * 70_000)) < 1e-6 and found.first == LUK[2].name


def test_what_cannot_be_made_in_the_slots_is_unreachable():
    assert not isinstance(cost(CLEAN, AVENGER, (10, 3), 10), Unreachable)  # reachable, although no way to it is certain
    assert isinstance(cost(CLEAN, [LUK[2]], (4, 0), 3), Unreachable)
    greater, chaos = Choice("Greater", 1_000, 0.1, 0, (3,)), Choice("Chaos", 1_000, 0.1, 0.5, (4,))
    assert not isinstance(cost(CLEAN, [greater, chaos], (7,), 2), Unreachable)
    assert not isinstance(cost(CLEAN, [greater, chaos], (8,), 2), Unreachable)
    assert isinstance(cost(CLEAN, [greater, chaos], (9,), 2), Unreachable)


def test_reachable_ignores_prices_and_agrees_with_the_solver():
    greater, chaos = Choice("Greater", 0, 0.1, 0, (3,)), Choice("Chaos", 0, 0.1, 0.5, (4,))
    assert reachable([greater], (3,), 1) and not reachable([greater], (4,), 1) and reachable([greater, chaos], (4,), 1)
    assert reachable([greater, chaos], (8,), 2) and not reachable([greater, chaos], (9,), 2)
    assert reachable([], (0,), 0) and not reachable([], (1,), 5) and not reachable([Choice("Never", 0, 0, 0, (5,))], (1,), 5)
    for target in ((4,), (7,), (8,), (9,)):
        assert reachable([greater, chaos], target, 2) == (not isinstance(cost(10_000, [greater, chaos], target, 2), Unreachable)), target


def test_no_scroll_left_for_a_needed_stat_is_unreachable():
    """With slots left and something needed, a list of scrolls that is empty, or empty once the scrolls adding none of the
    wanted stats are left out, cannot make the item (review: this raised NumPy's error for an empty argmin)."""
    assert isinstance(cost(CLEAN, [], (3,), 5), Unreachable)
    assert isinstance(cost(CLEAN, DEX, (3, 0), 5), Unreachable)
    assert isinstance(cost(CLEAN, [], (3,), 0), Unreachable)


CHAOS = Choice("Chaos", 100_000, 0.1, 0.5, (4,))


def test_chaos_in_one_slot():
    assert abs(cost(10_000, [CHAOS], (4,), 1).expected - 1_100_000) < 1e-6


def test_chaos_in_two_slots_counts_the_item_destroyed():
    """After a failure the item survives half the time and can be tried once more; a solver that ignored destruction would
    give the second figure for the first case."""
    assert abs(cost(10_000, [CHAOS], (4,), 2).expected - 1_068_965.52) < 0.01
    kept = Choice("Chaos", 100_000, 0.1, 0.0, (4,))
    assert abs(cost(10_000, [kept], (4,), 2).expected - 1_052_631.58) < 0.01


def test_too_many_states_are_refused():
    many = [Choice(f"s{i}", 1_000, 0.6, 0, tuple(1 if j == i % 4 else 0 for j in range(4))) for i in range(12)]
    assert (15 + 1) * 31 ** 4 * 12 > LIMIT
    assert isinstance(cost(CLEAN, many, (30, 30, 30, 30), 15), TooMany)


def test_a_very_unlikely_item_is_priced_exactly():
    """Only 13 successes in a row make it, and a failure leaves it unable to: C = (clean + price x (1 - 0.1^13) / 0.9) / 0.1^13."""
    one = Choice("Greater", 1_000, 0.1, 0, (3,))
    found = cost(10_000, [one], (39,), 13)
    exact = (10_000 + 1_000 * (1 - 0.1 ** 13) / 0.9) / 0.1 ** 13
    assert isinstance(found, Cost) and abs(found.expected - exact) <= 1e-9 * exact and found.first == "Greater"


def test_taking_q_as_one_less_a_chance_of_starting_again_would_lose_its_digits():
    """Why q is worked out directly: for that policy, 1 - (1 - q) in floating point is more than 1e-5 of q away from q."""
    q = 0.1 ** 13
    assert abs((1 - (1 - q)) - q) > 1e-5 * q


@pytest.mark.timing
def test_three_stats_are_worked_out_quickly():
    """16 x 693 states x 9 scrolls, about 100,000 pairs a round. The best of five runs after one unmeasured run, so a busy
    machine does not fail it."""
    choices = []
    for stat, prices in enumerate(((49_000, 675_700, 70_000), (27_000, 420_000, 65_000), (30_000, 500_000, 80_000))):
        for (chance, amount), price in zip(((0.1, 3), (0.6, 2), (1.0, 1)), prices):
            choices.append(Choice(f"{stat} {amount}", price, chance, 0, tuple(amount if s == stat else 0 for s in range(3))))
    cost(CLEAN, choices, (10, 6, 8), 15)  # the warm-up; `cost` keeps nothing between calls
    times = []
    for _ in range(5):
        began = time.perf_counter()
        found = cost(CLEAN, choices, (10, 6, 8), 15)
        times.append(time.perf_counter() - began)
    assert isinstance(found, Cost) and min(times) < 2


def test_scrolls_that_add_none_of_the_wanted_stats_are_left_out():
    found = cost(CLEAN, AVENGER + [Choice("Overall Armor INT Scroll: Lesser", 1, 1.0, 0, (0, 0))], (10, 3), 10)
    assert abs(found.expected - 2_162_633) <= 1


@pytest.mark.parametrize("bad", [0.0])
def test_a_policy_that_never_finishes_is_a_defect_not_a_figure(monkeypatch, bad):
    from leafpeek.plugins.market_analyzer import scrolling

    real = scrolling._evaluate
    monkeypatch.setattr(scrolling, "_evaluate", lambda *args: (*real(*args)[:1], bad, real(*args)[2]))
    with pytest.raises(RuntimeError):
        cost(CLEAN, AVENGER, (10, 3), 10)
