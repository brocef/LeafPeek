"""What it costs, on average, to make a scrolled piece of equipment: buy a clean one and scroll it until it has at least the
wanted stats, starting again with a clean one whenever that can no longer happen. Exact up to floating point; pure (no store,
no pictures). The scrolled-item price item's spec, decision 5, says why each part is as it is.

The state is (slots left, what is still needed of each wanted stat). A state's value is the mesos still to spend, counting
the clean items bought after it, until an item is finished. At each state the choice is to start again (buy another clean
item, costing C, the whole cost from the start) or to use one of the scrolls: its price, then with chance p the state after
success (one slot fewer, the need lowered by what it adds), otherwise the item survives with chance 1 - d and is in the state
with one slot fewer and the same need, or is destroyed and costs C again. With no slots left and something needed, the value
is C. C itself is the clean price plus the start's value, so it is found as a fixed point by policy iteration, from a guess
above the answer: each state's value under a policy is a + (1 - q) * C, with a the mesos spent before it finishes or starts
again and q the chance that it finishes without starting again, worked out directly, never as 1 minus a chance (a q of 1e-13
keeps its digits that way). The next guess is (clean + a) / q at the start.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field

import numpy as np

LIMIT = 2_000_000  # states times scrolls, per round, above which the solver refuses
MOST_ROUNDS = 100  # a guard: the rounds always stop within a few (decision 5)
CLOSE = 1e-9  # the guesses stop when C changes by less than this part of itself


@dataclass(frozen=True)
class Choice:
    name: str
    price: float
    success: float  # 0 to 1
    destroy: float  # the chance that a failure destroys the item, 0 to 1
    adds: tuple[int, ...]  # what it adds to each wanted stat when it works, in the target's order


@dataclass(frozen=True)
class Cost:
    expected: float  # the clean item's price included
    first: str | None  # the scroll to use first; None when nothing is needed
    guesses: tuple[float, ...] = field(default=(), compare=False)  # each round's guess of C, for the tests


@dataclass(frozen=True)
class Unreachable:
    """The target cannot be made in the slots, even with every scroll working."""


@dataclass(frozen=True)
class TooMany:
    """Too many stats, slots or scrolls to work out (`LIMIT`)."""


def reachable(choices: list[Choice] | tuple[Choice, ...], target: tuple[int, ...], slots: int) -> bool:
    """Whether some sequence of at most `slots` of the choices, every one working, gives at least `target`; prices play no
    part. The verdict asks it with scrolls whose price has not been seen, to tell "a price is missing" from "can't be made"."""
    target = tuple(max(0, int(t)) for t in target)
    adds = [c.adds for c in choices if c.success > 0 and any(a > 0 and t > 0 for a, t in zip(c.adds, target))]
    needs = {target}
    for _ in range(slots):
        if tuple(0 for _ in target) in needs:
            break
        needs |= {tuple(max(0, n - a) for n, a in zip(need, add)) for need in needs for add in adds}
    return not any(target) or tuple(0 for _ in target) in needs


def _needs(target: tuple[int, ...]) -> list[tuple[int, ...]]:
    return list(itertools.product(*(range(n + 1) for n in target)))


def cost(clean: float, choices: list[Choice] | tuple[Choice, ...], target: tuple[int, ...], slots: int) -> Cost | Unreachable | TooMany:
    """The expected mesos to make an item with at least `target` of each stat in `slots` slots, from a clean one at `clean`."""
    target = tuple(max(0, int(t)) for t in target)
    choices = [c for c in choices if any(a > 0 and t > 0 for a, t in zip(c.adds, target))]
    if not any(target):
        return Cost(float(clean), None)
    if not choices:  # something is needed and no scroll adds it
        return Unreachable()
    needs = _needs(target)
    if (slots + 1) * len(needs) * len(choices) > LIMIT:
        return TooMany()
    index = {need: i for i, need in enumerate(needs)}
    start, done = index[target], index[tuple(0 for _ in target)]
    # where each choice's success leads from each need
    after = np.array([[index[tuple(max(0, n - a) for n, a in zip(need, c.adds))] for need in needs] for c in choices], dtype=np.intp).reshape(len(choices), len(needs))
    price = np.array([c.price for c in choices], float)[:, None]
    p = np.array([c.success for c in choices], float)[:, None]
    keep = np.array([1 - c.destroy for c in choices], float)[:, None]

    found = _reachable(clean, price[:, 0], p[:, 0], after, slots, start, done, len(needs))
    if found is None:
        return Unreachable()
    guess, policy, guesses = found, None, []
    for _ in range(MOST_ROUNDS):
        guesses.append(guess)
        a, q, chosen = _evaluate(guess, price, p, keep, after, slots, start, done, len(needs))
        if q == 0:
            raise RuntimeError("the policy chosen above the answer never finishes; this is a defect, not a figure")
        following = (clean + a) / q
        same = policy is not None and all(np.array_equal(x, y) for x, y in zip(policy, chosen))
        if same or abs(following - guess) < CLOSE * guess:
            first = choices[int(chosen[-1][start])].name
            return Cost(following, first, tuple(guesses))
        guess, policy = following, chosen
    raise RuntimeError(f"the solver did not settle in {MOST_ROUNDS} rounds")


def _reachable(clean: float, price: np.ndarray, p: np.ndarray, after: np.ndarray, slots: int, start: int, done: int,
               count: int) -> float | None:
    """None when no sequence of at most `slots` scrolls, every one working, reaches the target. Otherwise a guess of the cost
    at least as high as the answer: (clean + the prices of such a sequence) / (the product of their chances), the cost of
    "buy a clean one, use that sequence, start again at any failure", which can be carried out. The sequence is chosen state
    by state by that figure; any sequence that reaches the target gives a guess above the answer, and a lower one only saves
    rounds."""
    spent = np.full(count, math.inf)  # the prices of the sequence kept for each need, with one slot fewer each layer
    chance = np.zeros(count)
    spent[done], chance[done] = 0.0, 1.0
    for _ in range(slots):
        total = price[:, None] + spent[after]  # choices x needs
        both = chance[after] * p[:, None]
        with np.errstate(divide="ignore", invalid="ignore"):
            figure = np.where(both > 0, (clean + total) / both, math.inf)
        best = np.argmin(figure, axis=0)
        columns = np.arange(count)
        reached = np.isfinite(figure[best, columns])
        spent = np.where(reached, total[best, columns], math.inf)
        chance = np.where(reached, both[best, columns], 0.0)
        spent[done], chance[done] = 0.0, 1.0
    if not np.isfinite(spent[start]):
        return None
    return float((clean + spent[start]) / chance[start])


def _evaluate(guess: float, price: np.ndarray, p: np.ndarray, keep: np.ndarray, after: np.ndarray, slots: int, start: int,
              done: int, count: int) -> tuple[float, float, list[np.ndarray]]:
    """For a guess of C: the start's a and q under the policy that is best at that guess, and the policy (for each layer of
    slots left, from 1 up, the choice at each need: a scroll's number, or -1 to start again)."""
    a = np.zeros(count)  # with no slots left: nothing more is spent, and only a finished item finishes
    q = np.zeros(count)
    q[done] = 1.0
    policy = []
    for left in range(1, slots + 1):
        value = a + (1 - q) * guess
        scroll = price + p * value[after] + (1 - p) * (keep * value[None, :] + (1 - keep) * guess)  # choices x needs
        best = np.argmin(scroll, axis=0)
        columns = np.arange(count)
        best_value = scroll[best, columns]
        spent = (price + p * a[after] + (1 - p) * keep * a[None, :])[best, columns]
        finish = (p * q[after] + (1 - p) * keep * q[None, :])[best, columns]
        again = best_value > guess  # starting again costs C and finishes nothing
        if left == slots:
            again[start] = False  # at the start, starting again would only begin the same state again
        choice = np.where(again, -1, best)
        a, q = np.where(again, 0.0, spent), np.where(again, 0.0, finish)
        a[done], q[done], choice[done] = 0.0, 1.0, -1
        policy.append(choice)
    return float(a[start]), float(q[start]), policy
