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
