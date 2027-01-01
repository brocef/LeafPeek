//! What the Progression Tracker plays.

pub mod chance;
mod counting;
pub mod earlier;
mod evenings;
mod restless;

use types::Object;

use super::Run;

/// The settings that plugin.yaml declares, as the host sends them: always both.
fn settings(pause_when_away: bool, away_after_minutes: i64) -> Object {
    Object::new().with("pause_when_away", pause_when_away).with("away_after_minutes", away_after_minutes)
}

pub fn runs() -> Result<Vec<Run>, String> {
    let mut runs = earlier::runs()?;
    runs.extend(counting::runs()?);
    runs.extend(chance::KEPT.iter().filter_map(|&number| chance::of(number)));
    runs.extend(evenings::runs());
    Ok(runs)
}
