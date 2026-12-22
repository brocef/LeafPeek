"""Slow steps that keep their answers (design section 6.4).

Every reader runs on every picture, but much of what it looks at is the same as before: a shop's rows, the inventory's slots. A step
marked with `@kept` is worked out once for the pixels and other arguments it is given, and answered from the memory when it is given
exactly the same again.

- The key is everything the step is given, with all the bytes of its pixels, whether the picture is a browser's, and the font set.
  Python compares the whole key, so two different pictures can never be taken for one.
- An answer depends on nothing else, not on which picture came before. While a marked step runs, `leafpeek.extend._frame` raises an
  error, so that it cannot use anything of the picture that is not in its key. It must not count, log or change anything either.
- The memory belongs to one engine, which gives it to `analyse`. Without one, every step is worked out each time.

A step without the mark is never skipped. Not part of the extension interface."""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable, Hashable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from typing import Any

import numpy as np

from leafpeek import extend


class Kept:
    """The answers of one engine's marked steps: for each step its latest ones, up to the number its mark gives."""

    def __init__(self) -> None:
        self._answers: dict[Callable, OrderedDict[Hashable, Any]] = {}

    def answer(self, step: Callable, most: int, arguments: tuple) -> Any:
        """The step's answer, from the memory when it was given exactly this before."""
        answers = self._answers.setdefault(step, OrderedDict())
        key = extend.from_browser(), extend.font_set(), *map(_key, arguments)
        if key in answers:
            answers.move_to_end(key)
            return answers[key]
        found = _worked_out(step, arguments)  # an error is not kept
        answers[key] = found
        if len(answers) > most:
            answers.popitem(last=False)
        return found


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
    by name). `most`: how many answers are kept, each with its key's pixels."""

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
