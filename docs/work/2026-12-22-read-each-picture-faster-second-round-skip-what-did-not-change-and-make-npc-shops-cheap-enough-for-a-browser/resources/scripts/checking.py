"""A memory that works every answer out again and compares it with the one it kept (the proof of criteria 1 to 3). Only for the proof."""
from __future__ import annotations
from leafpeek.engine import kept
import dataclasses
import numpy as np


def same(a, b):
    if type(a) is not type(b): return False
    if isinstance(a, np.ndarray): return a.shape == b.shape and a.dtype == b.dtype and bool((a == b).all())
    if isinstance(a, (tuple, list)): return len(a) == len(b) and all(map(same, a, b))
    if dataclasses.is_dataclass(a): return all(same(getattr(a, f.name), getattr(b, f.name)) for f in dataclasses.fields(a))
    return bool(a == b)


class Checking(kept.Kept):
    """Counts, per step, the answers given from the memory, those worked out, and those that differ (`wrong`); `most_size` is the most it held."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self.from_memory, self.worked, self.wrong, self.most_size = {}, {}, {}, 0

    def answer(self, step, most, arguments):
        name = f"{step.__module__.split('.')[-1]}.{step.__name__}"
        ran = []
        real, kept._worked_out = kept._worked_out, lambda s, its: (ran.append(1) if s is step else None, real(s, its))[1]
        try: found = super().answer(step, most, arguments)
        finally: kept._worked_out = real
        self.most_size = max(self.most_size, self.size); assert self.size <= self.limit
        if ran: self.worked[name] = self.worked.get(name, 0) + 1
        else:
            self.from_memory[name] = self.from_memory.get(name, 0) + 1
            token = kept._KEPT.set(None)  # the steps inside it too
            try: again = real(step, arguments)
            finally: kept._KEPT.reset(token)
            if not same(found, again): self.wrong[name] = self.wrong.get(name, 0) + 1
        return found
