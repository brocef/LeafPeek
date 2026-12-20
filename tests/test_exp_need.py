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


def test_a_percentage_that_falls_with_the_same_exp_is_no_level_up():
    """Review round 1, finding 1: a level-up takes the EXP back towards 0, so a rise in the need alone is not the next level."""
    assert relation(reading(100_000, 50.0), reading(100_000, 40.0)) == UNEXPLAINED
    assert relation(reading(100_000, 50.0), reading(100_100, 40.04)) == UNEXPLAINED


def test_an_old_percentage_below_half_a_percent_is_not_told():
    """Review round 1, finding 2: at 0.01% the last digit alone could double the need, so it tells nothing."""
    assert relation(reading(50, 0.01), reading(1_000, 10.0)) == NOT_TOLD
    assert relation(reading(50, 0.01, 50), reading(1_000, 10.0)) == NOT_TOLD


def test_readings_of_one_level_next_to_its_end_stay_the_same_level():
    """Criterion 6 of 2026-12-17-narrow-the-exp-need-check-…: two texts the game showed at level 43. It never shows more than
    99.99%, so 391,159 of 391,160 reads 99.99%, which rounding alone does not give. The flat 0.5% covers it."""
    assert relation(reading(390_945, 99.95), reading(391_159, 99.99)) == SAME


def test_a_misread_a_little_too_low_is_no_fall_of_the_need():
    """The flat 0.5% again: a need that fell would start an identity check when the name is not read."""
    assert relation(reading(327_600, 50.0), reading(326_600, 50.0)) == SAME


def test_the_last_digit_explains_no_more_than_the_rounding():
    """At 0.50% the true need is within 1% of the computed one, so with the flat 0.5% a need 2% larger is another level's."""
    assert relation(reading(2_500, 0.50), reading(101_000, 20.0)) == SAME
    assert relation(reading(2_500, 0.50), reading(102_000, 20.0)) == UNEXPLAINED
