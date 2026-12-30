//! What the Market Analyzer plays.

mod chance;
mod evening;
mod situations;

use types::Object;

use super::Run;

/// The settings that plugin.yaml declares, as the host sends them: always all.
fn settings(good_deal_percent: i64, bad_deal_percent: i64, lookback_days: i64) -> Object {
    Object::new().with("good_deal_percent", good_deal_percent).with("bad_deal_percent", bad_deal_percent).with("lookback_days", lookback_days)
}

pub fn runs() -> Vec<Run> {
    let mut runs = situations::runs();
    runs.extend(chance::KEPT.iter().map(|&number| chance::evening(number)));
    runs
}

pub use chance::evening as by_chance;
