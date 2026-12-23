"""Slow steps that keep their answers (design section 6.4).

Every reader runs on every picture, but much of what it looks at is the same as before: a shop's rows, the inventory's slots. A step
marked with `@kept` is worked out once for the pixels and other arguments it is given, and answered from the memory when it is given
exactly the same again.

- The key is everything the step is given, with all the bytes of its pixels, whether the picture is a browser's, and the font set.
  Python compares the whole key, so two different pictures can never be taken for one.
- An answer depends on nothing else, not on which picture came before. While a marked step runs, `leafpeek.extend._frame` raises an
  error, so that it cannot use anything of the picture that is not in its key. It must not count, log or change anything either.
- The memory belongs to one engine, which gives it to `analyse`. Without one, every step is worked out each time.
- It takes at most MOST_BYTES, over all steps together, keys and answers. Past that, the answers asked for longest ago leave it.

A step without the mark is never skipped. Not part of the extension interface."""

from __future__ import annotations

import sys
from collections import OrderedDict
from collections.abc import Callable, Hashable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from typing import Any

import numpy as np

from leafpeek import extend


MOST_BYTES = 10_000_000  # what one engine's memory may take
# What the memory itself takes for one answer besides its key and the answer: its place in a dictionary, which can be half empty, and what it is held with.
ENTRY = 600


class Kept:
    """The answers of one engine's marked steps: for each step its latest ones, up to the number its mark gives, and of all steps together
    no more than `limit` bytes."""

    def __init__(self, limit: int = MOST_BYTES) -> None:
        self.limit = limit
        self.size = 0  # in bytes, never less than what the answers and their keys take
        self._asked = 0  # how many times it was asked
        # Per step its answers, the one asked for last at the end: each with when that was, and its bytes
        self._answers: dict[Callable, OrderedDict[Hashable, tuple[Any, int, int]]] = {}

    def __len__(self) -> int:
        return sum(map(len, self._answers.values()))

    def answer(self, step: Callable, most: int, arguments: tuple) -> Any:
        """The step's answer, from the memory when it was given exactly this before."""
        self._asked += 1
        answers = self._answers.setdefault(step, OrderedDict())
        key = extend.from_browser(), extend.font_set(), *map(_key, arguments)
        held = answers.get(key)
        if held is not None:
            answers[key] = held[0], self._asked, held[2]
            answers.move_to_end(key)
            return held[0]
        found = _worked_out(step, arguments)  # an error is not kept
        size = ENTRY + _bytes_of((key, found), set())
        if size > self.limit:
            return found
        if len(answers) >= most:
            self._forget_oldest(answers)
        while self.size + size > self.limit:
            self._forget_oldest(min(filter(None, self._answers.values()), key=lambda its: next(iter(its.values()))[1]))
        answers[key] = found, self._asked, size
        self.size += size
        return found

    def _forget_oldest(self, answers: OrderedDict[Hashable, tuple[Any, int, int]]) -> None:
        self.size -= answers.popitem(last=False)[1][2]


def _bytes_of(thing: Any, counted: set[int]) -> int:
    """How many bytes this takes, with everything it holds; each object once (`counted`). What it shares with others, such as a name in
    the item table, counts in full, so the count is never too low."""
    if thing is None or isinstance(thing, (bool, type)) or id(thing) in counted:
        return 0
    counted.add(id(thing))
    size = sys.getsizeof(thing)
    if isinstance(thing, (bytes, str, int, float)):
        return size
    if isinstance(thing, (memoryview, bytearray)):  # a view keeps what it looks at; an array's own bytes are in its size
        return size + (_bytes_of(thing.obj, counted) if isinstance(thing, memoryview) else 0)
    if isinstance(thing, np.ndarray):  # a view keeps the whole array it looks at
        return size + (_bytes_of(thing.base, counted) if thing.base is not None else 0 if thing.flags.owndata else thing.nbytes)
    if isinstance(thing, (tuple, list, frozenset, set)):
        return size + sum(_bytes_of(one, counted) for one in thing)
    if isinstance(thing, dict):
        return size + sum(_bytes_of(one, counted) for pair in thing.items() for one in pair)
    return size + _bytes_of(getattr(thing, "__dict__", None), counted) \
        + sum(_bytes_of(getattr(thing, name, None), counted) for name in getattr(type(thing), "__slots__", ()))


_KEPT: ContextVar[Kept | None] = ContextVar("leafpeek_kept", default=None)


@contextmanager
def remembering(kept: Kept | None) -> Iterator[None]:
    """Inside the `with`, marked steps use this memory; none with None."""
    token = _KEPT.set(kept)
    try:
        yield
    finally:
        _KEPT.reset(token)


def kept(*, most: int) -> Callable:
    """Marks a step whose answer depends only on its arguments, which are arrays and values that cannot change (given by their place, not
    by name). `most`: how many answers are kept at most, each with its key's pixels; fewer when the memory is full (MOST_BYTES)."""

    def mark(step: Callable) -> Callable:
        @wraps(step)
        def asked(*arguments: Any) -> Any:
            memory = _KEPT.get()
            return _worked_out(step, arguments) if memory is None else memory.answer(step, most, arguments)

        return asked

    return mark


def _key(argument: Any) -> Hashable:
    if isinstance(argument, np.ndarray):
        return argument.shape, argument.dtype.str, argument.tobytes()
    return type(argument), argument  # 1, 1.0 and True are equal, but not the same


def _worked_out(step: Callable, arguments: tuple) -> Any:
    token = extend._FRAME.set(extend._HIDDEN)
    try:
        found = step(*arguments)
    finally:
        extend._FRAME.reset(token)
    if isinstance(found, np.ndarray):  # it is given out again
        found.flags.writeable = False
    return found
