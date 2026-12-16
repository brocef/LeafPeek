"""The one rule that tells how two readings of the level and EXP stand to each other (design section 7.2)."""

from __future__ import annotations

from leafpeek.builtin.exp_need import JUMP, LOWER, NEED_FELL, NEXT, NOT_TOLD, SAME, UNEXPLAINED, need, relation


def reading(exp, percent, level=None):
    return {"level": level, "exp": exp, "exp_percent": percent, "exp_format": "number_percent"}


def test_the_need_is_the_exp_over_its_percentage():
    assert need(reading(100_000, 20.0)) == 500_000
    assert need(reading(0, 20.0)) is None
    assert need(reading(100, 0.0)) is None
    assert need(reading(None, 20.0)) is None


def test_with_both_levels_read_the_levels_decide():
    assert relation(reading(100_000, 20.0, 41), reading(100_000, 20.0, 41)) == SAME
    assert relation(reading(100_000, 20.0, 41), reading(100_000, 20.0, 42)) == NEXT
    assert relation(reading(100_000, 20.0, 41), reading(100_000, 20.0, 40)) == LOWER
    assert relation(reading(100_000, 20.0, 41), reading(100_000, 20.0, 43)) == JUMP


def test_readings_that_cannot_tell_the_need_are_not_told():
    assert relation(reading(100_000, 20.0), reading(1_000, 0.2)) == NOT_TOLD  # below half a percent
    assert relation(reading(0, 0.0), reading(100_000, 20.0)) == NOT_TOLD  # the old EXP is 0
    assert relation(reading(100, 0.0), reading(100_000, 20.0)) == NOT_TOLD  # the old percentage is 0
    assert relation(reading(100_000, 20.0), reading(None, 20.0)) == NOT_TOLD  # the new EXP is not read
    assert relation(reading(100_000, 20.0), reading(0, 1.0)) == NOT_TOLD  # an EXP of 0 at 1% is a misread


def test_the_same_need_is_the_same_level():
    assert relation(reading(100_000, 20.0), reading(100_500, 20.1)) == SAME


def test_a_need_a_little_larger_is_the_next_level():
    assert relation(reading(499_500, 99.9), reading(2_860, 0.52)) == NEXT


def test_a_need_that_falls_is_told():
    assert relation(reading(100_000, 20.0), reading(50_000, 20.0)) == NEED_FELL


def test_a_need_much_larger_is_unexplained():
    assert relation(reading(100_000, 20.0), reading(300_000, 20.0)) == UNEXPLAINED


def test_with_one_level_read_the_need_decides():
    assert relation(reading(100_000, 20.0, 49), reading(100_500, 20.1)) == SAME
    assert relation(reading(100_000, 20.0), reading(100_500, 20.1, 49)) == SAME
