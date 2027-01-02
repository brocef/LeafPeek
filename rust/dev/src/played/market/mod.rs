//! What the Market Analyzer plays.

mod chance;
mod earlier;
mod evening;
mod refused;
mod situations;
mod started_again;

use types::Object;

use super::Run;

/// The settings that plugin.yaml declares, as the host sends them: always all.
fn settings(good_deal_percent: i64, bad_deal_percent: i64, lookback_days: i64) -> Object {
    Object::new().with("good_deal_percent", good_deal_percent).with("bad_deal_percent", bad_deal_percent).with("lookback_days", lookback_days)
}

pub fn runs() -> Result<Vec<Run>, String> {
    let mut runs = earlier::runs()?;
    runs.extend(situations::runs());
    runs.extend(started_again::runs());
    runs.extend(chance::KEPT.iter().map(|&number| chance::evening(number)));
    Ok(runs)
}

pub use chance::evening as by_chance;
pub use refused::{by_chance as refused_by_chance, runs as refused};
