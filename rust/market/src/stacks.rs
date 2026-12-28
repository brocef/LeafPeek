//! What is sold as a whole stack: throwing stars. A row can say "700 for 644,444", but nobody can buy one star of it, so its price is the price of the
//! stack, however many stars it holds. Everything that works out a price for one, or counts what is in stock or was sold, asks here. Follows
//! `leafpeek/plugins/market_analyzer/stacks.py`.

use std::ops::RangeInclusive;

/// The game's numbers for them, and for what is thrown like them: knives, snowballs, tops and icicles.
const WHOLE: RangeInclusive<i64> = 2_070_000..=2_079_999;

/// Whether an item is only sold as a whole stack. Not known of a row whose item has no number: it counts as any other.
pub fn whole_stack(item: Option<i64>) -> bool {
    item.is_some_and(|item| WHOLE.contains(&item))
}

/// How many a row's price is divided by, for the price of one: its bundle, or 1 where the whole stack is the one.
pub fn priced_as(item: Option<i64>, per_bundle: i64) -> i64 {
    if whole_stack(item) { 1 } else { per_bundle }
}
