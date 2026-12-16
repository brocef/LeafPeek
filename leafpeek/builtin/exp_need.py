"""How two readings of the level and EXP stand to each other, told from the levels or, when either is not read, from each
level's need (design section 7.2).

A level's need is the EXP it needs, worked out from one reading as EXP × 100 ÷ percentage. Each level needs more than the
one before, so the need tells whether two readings are of the same level, of the next one, or of neither.

This is the one place that compares two needs: the status bar's group check and the EXP progress helper both ask it, so they
never disagree. It imports nothing, so a program that only wants EXP events does not load the picture code.
"""

from __future__ import annotations

from typing import Any

EXACT = 0.5  # percent from which the EXP and its percentage tell well enough how much EXP the level needs

SAME = "same"  # the same level
NEXT = "next"  # the next level
LOWER = "lower"  # a lower level, both read
JUMP = "jump"  # two or more levels up, both read
NOT_TOLD = "not_told"  # the readings cannot tell yet
NEED_FELL = "need_fell"  # the new level needs less than the old one, which levels never do
UNEXPLAINED = "unexplained"  # anything else


def need(values: dict[str, Any]) -> float | None:
    """The EXP the reading's level needs, or None when its EXP or percentage is missing or 0."""
    exp, percent = values.get("exp"), values.get("exp_percent")
    if not exp or not percent:
        return None
    return exp * 100 / percent


def relation(old: dict[str, Any], new: dict[str, Any]) -> str:
    """How a new reading stands to an old one: by the levels when both are read, otherwise by the needs. Both percentages must
    be at least EXACT: below it, the last digit alone can move the need too far to tell anything."""
    if old.get("level") is not None and new.get("level") is not None:
        if new["level"] == old["level"]:
            return SAME
        if new["level"] == old["level"] + 1:
            return NEXT
        return LOWER if new["level"] < old["level"] else JUMP
    values = (old.get("exp"), old.get("exp_percent"), new.get("exp"), new.get("exp_percent"))
    if None in values or new["exp_percent"] < EXACT or old["exp_percent"] < EXACT or not old["exp"] or not new["exp"]:
        return NOT_TOLD
    return compare_needs(old, new)


def compare_needs(old: dict[str, Any], new: dict[str, Any]) -> str:
    """SAME, NEXT, NEED_FELL or UNEXPLAINED from the two needs alone, whatever the percentages. Callers other than relation
    use it only where the old percentage is known to be inexact and they want the comparison as it was before the item."""
    more = need(new) / need(old)
    rounded = 0.01 / old["exp_percent"] + 0.01 / new["exp_percent"]  # how far the percentages' last digit can move it
    if abs(more - 1) < 0.005 + rounded:
        return SAME
    if 1.03 < more < 1.35 and new["exp"] < old["exp"]:  # a level-up takes the EXP back towards 0
        return NEXT
    return NEED_FELL if more < 1 else UNEXPLAINED
