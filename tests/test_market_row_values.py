"""Each shop row's recorded value and market value beside its deal percent, on the game and on the Market Analyzer's page (work item
2026-12-21-market-analyzer-shows-each-shop-row-s-recorded-value-and-market-value-beside-its-deal-percent-on-its-web).
Every seller and title here is invented, never a real player's."""

from __future__ import annotations

import pytest

from leafpeek.plugins.market_analyzer import prices


# How prices are written (criterion 6)

@pytest.mark.parametrize("each, expected", [
    (0.45, "0.45"), (0.001, "<0.01"), (1_050, "1,050"), (99_999, "99,999"), (99_999.4, "99,999"), (99_999.5, "100K"), (100_000, "100K"),
    (1_234_000, "1.23M"), (999_500, "1.00M")])
def test_a_price_beside_a_row_is_whole_below_100_000_and_three_figures_above(each, expected):
    assert prices.brief(each) == expected


# The words beside a row (criteria 1, 4 and 5)

@pytest.mark.parametrize("each, market, bundled, expected", [
    (1_050, 1_190, False, ("1,050, market 1,190", "market 1,190")),
    (1_050_000, 1_200_000, False, ("1.05M, market 1.20M", "market 1.20M")),
    (299_999 / 700, 435, True, ("429 each, market 435", "market 435 each")),
    (1_050, None, False, ("1,050, market ?",)),
    (299_999 / 700, None, True, ("429 each, market ?",))])
def test_the_words_of_the_two_values_the_fullest_first(each, market, bundled, expected):
    assert prices.value_words(each, market, bundled) == expected
